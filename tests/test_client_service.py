import uuid

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.exceptions import ClientNotFoundError, GladosUnavailableError
from app.models.client import MasterClient
from app.repositories.client import ClientRepository
from app.services.client import ClientService


def account_handler(client_id: uuid.UUID, status: str = "ACTIVE"):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == f"/api/v1/users/{client_id}"
        return httpx.Response(
            200,
            json={"external_id": str(client_id), "status": status},
        )

    return handler


def build_service(db: Session, glados) -> ClientService:
    return ClientService(ClientRepository(db), glados)


def count_links(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(MasterClient)) or 0


def test_add_client_links_existing_account(
    db_session: Session, master_id: uuid.UUID, glados_api
) -> None:
    client_id = uuid.uuid4()

    link, created = build_service(
        db_session, glados_api(account_handler(client_id))
    ).add_client(master_id, client_id)

    assert created is True
    assert link.master_id == master_id
    assert link.client_id == client_id


def test_add_client_rejects_unknown_account(
    db_session: Session, master_id: uuid.UUID, glados_api
) -> None:
    api = glados_api(lambda request: httpx.Response(404))

    with pytest.raises(ClientNotFoundError):
        build_service(db_session, api).add_client(master_id, uuid.uuid4())

    assert count_links(db_session) == 0


def test_add_client_rejects_inactive_account(
    db_session: Session, master_id: uuid.UUID, glados_api
) -> None:
    client_id = uuid.uuid4()

    with pytest.raises(ClientNotFoundError):
        build_service(
            db_session, glados_api(account_handler(client_id, "BLOCKED"))
        ).add_client(master_id, client_id)

    assert count_links(db_session) == 0


def test_add_client_does_not_save_when_glados_is_unavailable(
    db_session: Session, master_id: uuid.UUID, glados_api
) -> None:
    api = glados_api(lambda request: httpx.Response(500))

    with pytest.raises(GladosUnavailableError):
        build_service(db_session, api).add_client(master_id, uuid.uuid4())

    assert count_links(db_session) == 0


def test_add_client_is_idempotent(
    db_session: Session,
    fresh_session: Session,
    master_id: uuid.UUID,
    glados_api,
) -> None:
    client_id = uuid.uuid4()
    service = build_service(db_session, glados_api(account_handler(client_id)))

    first, first_created = service.add_client(master_id, client_id)
    second, second_created = service.add_client(master_id, client_id)

    stored = fresh_session.scalar(
        select(MasterClient).where(
            MasterClient.master_id == master_id,
            MasterClient.client_id == client_id,
        )
    )
    assert first_created is True
    assert second_created is False
    assert stored is not None
    assert stored.created_at == first.created_at
    assert second.client_id == first.client_id
    assert count_links(db_session) == 1


def test_list_clients_is_scoped_to_master(
    db_session: Session, master_id: uuid.UUID, glados_api
) -> None:
    other_master_id = uuid.uuid4()
    own_client = uuid.uuid4()
    other_client = uuid.uuid4()
    known = {str(own_client), str(other_client)}

    def handler(request: httpx.Request) -> httpx.Response:
        user_id = request.url.path.rsplit("/", 1)[-1]
        assert user_id in known
        return httpx.Response(
            200,
            json={"external_id": user_id, "status": "ACTIVE"},
        )

    service = build_service(db_session, glados_api(handler))
    service.add_client(master_id, own_client)
    service.add_client(other_master_id, other_client)

    links = service.list_clients(master_id)

    assert [link.client_id for link in links] == [own_client]
