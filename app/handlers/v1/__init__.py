from fastapi import APIRouter

from app.handlers.v1.client import router as client_router
from app.handlers.v1.product import router as product_router

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(client_router)
v1_router.include_router(product_router)

__all__ = ["v1_router"]
