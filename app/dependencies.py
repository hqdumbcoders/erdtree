from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.exceptions import GLADOS_UNAVAILABLE_DETAIL
from app.glados import GladosApi
from app.repositories.client import ClientRepository
from app.repositories.product import ProductRepository
from app.security import InvalidTokenError, decode_access_token
from app.services.client import ClientService
from app.services.product import ProductService

bearer_scheme = HTTPBearer(auto_error=False)

UNAUTHORIZED_HEADERS = {"WWW-Authenticate": "Bearer"}

DbSession = Annotated[Session, Depends(get_db)]


def get_current_master_id(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
) -> UUID:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers=UNAUTHORIZED_HEADERS,
        )

    try:
        return decode_access_token(credentials.credentials)
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers=UNAUTHORIZED_HEADERS,
        ) from exc


def get_product_repository(db: DbSession) -> ProductRepository:
    return ProductRepository(db)


def get_product_service(
    repository: Annotated[ProductRepository, Depends(get_product_repository)],
) -> ProductService:
    return ProductService(repository)


def get_glados_api(request: Request) -> GladosApi:
    glados = getattr(request.app.state, "glados", None)
    if glados is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=GLADOS_UNAVAILABLE_DETAIL,
        )
    return glados


def get_client_repository(db: DbSession) -> ClientRepository:
    return ClientRepository(db)


def get_client_service(
    repository: Annotated[ClientRepository, Depends(get_client_repository)],
    glados: Annotated[GladosApi, Depends(get_glados_api)],
) -> ClientService:
    return ClientService(repository, glados)
