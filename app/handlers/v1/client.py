import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.dependencies import get_client_service, get_current_master_id
from app.exceptions import (
    GLADOS_UNAVAILABLE_DETAIL,
    ClientNotFoundError,
    GladosUnavailableError,
)
from app.models.client import MasterClient
from app.schemas.client import ClientCreate, ClientResponse
from app.services.client import ClientService

router = APIRouter(prefix="/clients", tags=["clients"])
logger = logging.getLogger(__name__)

MasterId = Annotated[uuid.UUID, Depends(get_current_master_id)]
Service = Annotated[ClientService, Depends(get_client_service)]


def _client_not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Client not found",
    )


def _glados_unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=GLADOS_UNAVAILABLE_DETAIL,
    )


@router.post(
    "",
    response_model=ClientResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_200_OK: {
            "model": ClientResponse,
            "description": "Client is already linked",
        },
        status.HTTP_404_NOT_FOUND: {"description": "Client not found"},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": GLADOS_UNAVAILABLE_DETAIL},
    },
)
def add_client(
    payload: ClientCreate,
    response: Response,
    master_id: MasterId,
    service: Service,
) -> MasterClient:
    try:
        link, created = service.add_client(master_id, payload.client_id)
    except ClientNotFoundError:
        raise _client_not_found() from None
    except GladosUnavailableError:
        logger.warning(
            "Glados account check failed for %s",
            payload.client_id,
            exc_info=True,
        )
        raise _glados_unavailable() from None

    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return link


@router.get("", response_model=list[ClientResponse])
def list_clients(
    master_id: MasterId,
    service: Service,
) -> list[MasterClient]:
    return service.list_clients(master_id)
