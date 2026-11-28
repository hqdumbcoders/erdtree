from fastapi import APIRouter

from app.handlers.root import router as root_router
from app.handlers.v1 import v1_router

api_router = APIRouter()

api_router.include_router(root_router)
api_router.include_router(v1_router)

__all__ = ["api_router"]
