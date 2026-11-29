import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import get_current_master_id, get_product_service
from app.exceptions import ProductNotFoundError
from app.models.product import Product
from app.schemas.product import ProductCreate, ProductResponse, ProductUpdate
from app.services.product import ProductService

router = APIRouter(prefix="/products", tags=["products"])

MasterId = Annotated[uuid.UUID, Depends(get_current_master_id)]
Service = Annotated[ProductService, Depends(get_product_service)]


def _product_not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Product not found",
    )


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    master_id: MasterId,
    service: Service,
) -> Product:
    return service.create_product(master_id, payload)


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: uuid.UUID,
    master_id: MasterId,
    service: Service,
) -> Product:
    try:
        return service.get_product(master_id, product_id)
    except ProductNotFoundError:
        raise _product_not_found() from None


@router.put("/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: uuid.UUID,
    payload: ProductUpdate,
    master_id: MasterId,
    service: Service,
) -> Product:
    try:
        return service.update_product(master_id, product_id, payload)
    except ProductNotFoundError:
        raise _product_not_found() from None


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: uuid.UUID,
    master_id: MasterId,
    service: Service,
) -> None:
    try:
        service.delete_product(master_id, product_id)
    except ProductNotFoundError:
        raise _product_not_found() from None
