import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.product import Product


class ProductRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        *,
        master_id: uuid.UUID,
        label: str,
        description: str | None,
        duration: int,
        price: int,
    ) -> Product:
        product = Product(
            master_id=master_id,
            label=label,
            description=description,
            duration=duration,
            price=price,
        )
        self.db.add(product)
        self._commit()
        return product

    def get_active_by_external_id(
        self, external_id: uuid.UUID, master_id: uuid.UUID
    ) -> Product | None:
        stmt = select(Product).where(
            Product.external_id == external_id,
            Product.master_id == master_id,
            Product.is_active.is_(True),
        )
        return self.db.scalar(stmt)

    def update(self, product: Product, changes: dict[str, Any]) -> Product:
        for field, value in changes.items():
            setattr(product, field, value)
        self._commit()
        return product

    def deactivate(self, product: Product) -> None:
        product.is_active = False
        self._commit()

    def _commit(self) -> None:
        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
