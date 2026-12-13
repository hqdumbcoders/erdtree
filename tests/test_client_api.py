import uuid
from collections.abc import Callable

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.client import MasterClient

Handler = Callable[[httpx.Request], httpx.Response]


def account_handler(client_id: uuid.UUID, status: str = "ACTIVE") -> Handler:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == f"/api/v1/users/{client_id}"
        return httpx.Response(
            200,
            json={"external_id": str(client_id), "status": status},
        )

    return handler


def unexpected_request(request: httpx.Request) -> httpx.Response:
    raise AssertionError(f"Unrequested Glados call to {request.url}")


def count_links(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(MasterClient)) or 0


def add_client(
    client: TestClient,
    headers: dict[str, str],
    client_id: uuid.UUID,
) -> httpx.Response:
    return client.post(
        "/api/v1/clients",
        json={"client_id": str(client_id)},
        headers=headers,
    )


def test_add_client_creates_link(
    client: TestClient,
    db_session: Session,
    master_id: uuid.UUID,
    auth_headers,
    glados,
) -> None:
    client_id = uuid.uuid4()
    glados(account_handler(client_id))

    response = add_client(client, auth_headers(master_id), client_id)

    assert response.status_code == 201
    body = response.json()
    assert body["client_id"] == str(client_id)
    assert body["created_at"] is not None
    assert count_links(db_session) == 1


def test_repeated_add_does_not_duplicate(
    client: TestClient,
    db_session: Session,
    master_id: uuid.UUID,
    auth_headers,
    glados,
) -> None:
    client_id = uuid.uuid4()
    glados(account_handler(client_id))

    first = add_client(client, auth_headers(master_id), client_id)
    second = add_client(client, auth_headers(master_id), client_id)

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json()["client_id"] == str(client_id)
    assert count_links(db_session) == 1


def test_repeated_add_returns_503_when_glados_is_unavailable(
    client: TestClient,
    db_session: Session,
    master_id: uuid.UUID,
    auth_headers,
    glados,
) -> None:
    client_id = uuid.uuid4()
    glados(account_handler(client_id))
    first = add_client(client, auth_headers(master_id), client_id)
    assert first.status_code == 201

    glados(lambda request: httpx.Response(500))
    second = add_client(client, auth_headers(master_id), client_id)

    assert second.status_code == 503
    assert count_links(db_session) == 1


def test_list_clients_starts_empty(
    client: TestClient,
    master_id: uuid.UUID,
    auth_headers,
    glados,
) -> None:
    glados(unexpected_request)

    response = client.get("/api/v1/clients", headers=auth_headers(master_id))

    assert response.status_code == 200
    assert response.json() == []


def test_one_client_can_be_linked_to_two_masters(
    client: TestClient,
    db_session: Session,
    master_id: uuid.UUID,
    other_master_id: uuid.UUID,
    auth_headers,
    glados,
) -> None:
    client_id = uuid.uuid4()
    glados(account_handler(client_id))

    first = add_client(client, auth_headers(master_id), client_id)
    second = add_client(client, auth_headers(other_master_id), client_id)

    assert first.status_code == 201
    assert second.status_code == 201
    assert count_links(db_session) == 2


def test_each_master_sees_only_own_clients(
    client: TestClient,
    master_id: uuid.UUID,
    other_master_id: uuid.UUID,
    auth_headers,
    glados,
) -> None:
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

    glados(handler)
    add_client(client, auth_headers(master_id), own_client)
    add_client(client, auth_headers(other_master_id), other_client)

    own_list = client.get("/api/v1/clients", headers=auth_headers(master_id))
    other_list = client.get("/api/v1/clients", headers=auth_headers(other_master_id))

    assert own_list.status_code == 200
    assert [item["client_id"] for item in own_list.json()] == [str(own_client)]
    assert [item["client_id"] for item in other_list.json()] == [str(other_client)]


def test_unknown_client_returns_404_without_link(
    client: TestClient,
    db_session: Session,
    master_id: uuid.UUID,
    auth_headers,
    glados,
) -> None:
    glados(lambda request: httpx.Response(404))

    response = add_client(client, auth_headers(master_id), uuid.uuid4())

    assert response.status_code == 404
    assert response.json()["detail"] == "Client not found"
    assert count_links(db_session) == 0


def test_inactive_client_returns_404_without_link(
    client: TestClient,
    db_session: Session,
    master_id: uuid.UUID,
    auth_headers,
    glados,
) -> None:
    client_id = uuid.uuid4()
    glados(account_handler(client_id, "DELETED"))

    response = add_client(client, auth_headers(master_id), client_id)

    assert response.status_code == 404
    assert count_links(db_session) == 0


@pytest.mark.parametrize(
    "handler",
    [
        lambda request: httpx.Response(500),
        lambda request: httpx.Response(
            200,
            json={"external_id": str(uuid.uuid4()), "status": "ACTIVE"},
        ),
        lambda request: (_ for _ in ()).throw(
            httpx.ConnectError("connection refused", request=request)
        ),
    ],
    ids=["server_error", "mismatched_id", "connection_error"],
)
def test_unavailable_glados_returns_503_without_link(
    client: TestClient,
    db_session: Session,
    master_id: uuid.UUID,
    auth_headers,
    glados,
    handler,
) -> None:
    glados(handler)

    response = add_client(client, auth_headers(master_id), uuid.uuid4())

    assert response.status_code == 503
    assert response.json()["detail"] == "Glados is unavailable"
    assert count_links(db_session) == 0


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"client_id": "not-a-uuid"},
        {"client_id": None},
        {"client_id": str(uuid.uuid4()), "master_id": str(uuid.uuid4())},
    ],
    ids=["missing", "non_uuid", "null", "forbidden_master_id"],
)
def test_add_client_rejects_invalid_payload(
    client: TestClient,
    master_id: uuid.UUID,
    auth_headers,
    glados,
    payload: dict,
) -> None:
    glados(unexpected_request)

    response = client.post(
        "/api/v1/clients",
        json=payload,
        headers=auth_headers(master_id),
    )

    assert response.status_code == 422


def test_authentication_is_required(client: TestClient) -> None:
    post_response = client.post(
        "/api/v1/clients",
        json={"client_id": str(uuid.uuid4())},
    )
    get_response = client.get("/api/v1/clients")

    assert post_response.status_code == 401
    assert get_response.status_code == 401
    assert post_response.headers["www-authenticate"] == "Bearer"


def test_invalid_token_is_rejected(client: TestClient) -> None:
    response = client.get(
        "/api/v1/clients",
        headers={"Authorization": "Bearer not-a-token"},
    )

    assert response.status_code == 401
