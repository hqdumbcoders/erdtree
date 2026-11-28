import uuid

from app.exceptions import ProductNotFoundError
from app.models.product import Product
from app.repositories.product import ProductRepository
from app.schemas.product import ProductCreate, ProductUpdate


class ProductService:
    def __init__(self, repository: ProductRepository):
        self.repository = repository

    def create_product(self, master_id: uuid.UUID, data: ProductCreate) -> Product:
        return self.repository.create(
            master_id=master_id,
            label=data.label,
            description=data.description,
            duration=data.duration,
            price=data.price,
        )

    def get_product(self, master_id: uuid.UUID, product_id: uuid.UUID) -> Product:
        return self._get_owned_product(master_id, product_id)

    def update_product(
        self, master_id: uuid.UUID, product_id: uuid.UUID, data: ProductUpdate
    ) -> Product:
        product = self._get_owned_product(master_id, product_id)
        return self.repository.update(product, data.model_dump(exclude_unset=True))

    def delete_product(self, master_id: uuid.UUID, product_id: uuid.UUID) -> None:
        product = self._get_owned_product(master_id, product_id)
        self.repository.deactivate(product)

    def _get_owned_product(
        self, master_id: uuid.UUID, product_id: uuid.UUID
    ) -> Product:
        product = self.repository.get_active_by_external_id(product_id, master_id)
        if product is None:
            raise ProductNotFoundError
        return product
