import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.product import Product
from app.repositories.product import ProductRepository


def create_product(
    db: Session,
    master_id: uuid.UUID,
    *,
    label: str = "Математика",
    description: str | None = "Подготовка к экзамену",
    duration: int = 60,
    price: int = 1500,
) -> Product:
    return ProductRepository(db).create(
        master_id=master_id,
        label=label,
        description=description,
        duration=duration,
        price=price,
    )


def test_create_persists_product_and_generates_defaults(
    db_session: Session, fresh_session: Session, master_id: uuid.UUID
) -> None:
    product = create_product(db_session, master_id)

    stored = fresh_session.scalar(
        select(Product).where(Product.external_id == product.external_id)
    )

    assert stored is not None
    assert stored.master_id == master_id
    assert stored.label == "Математика"
    assert stored.duration == 60
    assert stored.price == 1500
    assert stored.currency == "RUB"
    assert stored.is_active is True
    assert stored.created_at is not None
    assert stored.updated_at is not None


def test_get_active_by_external_id_is_scoped_to_master(
    db_session: Session, master_id: uuid.UUID, other_master_id: uuid.UUID
) -> None:
    product = create_product(db_session, master_id)
    repository = ProductRepository(db_session)

    assert (
        repository.get_active_by_external_id(product.external_id, master_id) is not None
    )
    assert (
        repository.get_active_by_external_id(product.external_id, other_master_id)
        is None
    )


def test_deactivated_product_is_not_returned(
    db_session: Session, fresh_session: Session, master_id: uuid.UUID
) -> None:
    product = create_product(db_session, master_id)
    repository = ProductRepository(db_session)

    repository.deactivate(product)

    assert (
        ProductRepository(fresh_session).get_active_by_external_id(
            product.external_id, master_id
        )
        is None
    )


def test_update_persists_changes(
    db_session: Session, fresh_session: Session, master_id: uuid.UUID
) -> None:
    product = create_product(db_session, master_id)

    ProductRepository(db_session).update(product, {"label": "Физика", "duration": 90})

    stored = fresh_session.scalar(
        select(Product).where(Product.external_id == product.external_id)
    )
    assert stored is not None
    assert stored.label == "Физика"
    assert stored.duration == 90
    assert stored.price == 1500


def test_external_id_is_unique(db_session: Session, master_id: uuid.UUID) -> None:
    product = create_product(db_session, master_id)

    duplicate = Product(
        external_id=product.external_id,
        master_id=master_id,
        label="Дубликат",
        duration=30,
        price=100,
        currency="RUB",
        is_active=True,
    )
    db_session.add(duplicate)

    with pytest.raises(IntegrityError):
        db_session.flush()
