import uuid

import pytest
from sqlalchemy.orm import Session

from app.exceptions import ProductNotFoundError
from app.repositories.product import ProductRepository
from app.schemas.product import ProductCreate, ProductUpdate
from app.services.product import ProductService


def build_service(db: Session) -> ProductService:
    return ProductService(ProductRepository(db))


def create_payload() -> ProductCreate:
    return ProductCreate(
        label="Математика",
        description="Подготовка к экзамену",
        duration=60,
        price=1500,
    )


def test_get_product_is_scoped_to_owner(
    db_session: Session, master_id: uuid.UUID, other_master_id: uuid.UUID
) -> None:
    service = build_service(db_session)
    product = service.create_product(master_id, create_payload())

    assert (
        service.get_product(master_id, product.external_id).external_id
        == product.external_id
    )

    with pytest.raises(ProductNotFoundError):
        service.get_product(other_master_id, product.external_id)


def test_update_changes_only_provided_fields(
    db_session: Session, master_id: uuid.UUID
) -> None:
    service = build_service(db_session)
    product = service.create_product(master_id, create_payload())

    updated = service.update_product(
        master_id,
        product.external_id,
        ProductUpdate(duration=90),
    )

    assert updated.duration == 90
    assert updated.label == "Математика"
    assert updated.price == 1500


def test_update_rejects_foreign_product(
    db_session: Session, master_id: uuid.UUID, other_master_id: uuid.UUID
) -> None:
    service = build_service(db_session)
    product = service.create_product(master_id, create_payload())

    with pytest.raises(ProductNotFoundError):
        service.update_product(
            other_master_id,
            product.external_id,
            ProductUpdate(price=99),
        )


def test_delete_soft_deletes_product(db_session: Session, master_id: uuid.UUID) -> None:
    service = build_service(db_session)
    product = service.create_product(master_id, create_payload())

    service.delete_product(master_id, product.external_id)

    with pytest.raises(ProductNotFoundError):
        service.get_product(master_id, product.external_id)


def test_delete_rejects_foreign_product(
    db_session: Session, master_id: uuid.UUID, other_master_id: uuid.UUID
) -> None:
    service = build_service(db_session)
    product = service.create_product(master_id, create_payload())

    with pytest.raises(ProductNotFoundError):
        service.delete_product(other_master_id, product.external_id)
