import uuid

import httpx
import pytest

from app.exceptions import GladosUnavailableError
from app.glados import GladosApi


def build_api(handler) -> GladosApi:
    return GladosApi(
        "http://glados.test",
        transport=httpx.MockTransport(handler),
    )


def account(user_id: uuid.UUID, status: str = "ACTIVE") -> dict[str, str]:
    return {"external_id": str(user_id), "status": status}


def test_existing_client_is_confirmed(client_id: uuid.UUID) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == f"/api/v1/users/{client_id}"
        return httpx.Response(200, json=account(client_id))

    api = build_api(handler)
    try:
        assert api.user_exists(client_id) is True
    finally:
        api.close()


def test_unknown_client_returns_false(client_id: uuid.UUID) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404)

    api = build_api(handler)
    try:
        assert api.user_exists(client_id) is False
    finally:
        api.close()


@pytest.mark.parametrize("status", ["BLOCKED", "DELETED"])
def test_inactive_client_is_rejected(client_id: uuid.UUID, status: str) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=account(client_id, status))

    api = build_api(handler)
    try:
        assert api.user_exists(client_id) is False
    finally:
        api.close()


def test_external_id_is_compared_as_uuid(client_id: uuid.UUID) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"external_id": str(client_id).upper(), "status": "ACTIVE"},
        )

    api = build_api(handler)
    try:
        assert api.user_exists(client_id) is True
    finally:
        api.close()


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500),
        httpx.Response(403),
        httpx.Response(200, json={}),
        httpx.Response(200, json={"external_id": str(uuid.uuid4())}),
        httpx.Response(
            200,
            json={"external_id": str(uuid.uuid4()), "status": "ACTIVE"},
        ),
        httpx.Response(
            200,
            json={"external_id": str(uuid.uuid4()), "status": None},
        ),
        httpx.Response(200, content=b"not-json"),
    ],
    ids=[
        "server_error",
        "forbidden",
        "missing_fields",
        "missing_status",
        "mismatched_id",
        "null_status",
        "invalid_json",
    ],
)
def test_invalid_glados_response_raises(
    client_id: uuid.UUID, response: httpx.Response
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return response

    api = build_api(handler)
    try:
        with pytest.raises(GladosUnavailableError):
            api.user_exists(client_id)
    finally:
        api.close()


def test_connection_error_raises(client_id: uuid.UUID) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    api = build_api(handler)
    try:
        with pytest.raises(GladosUnavailableError):
            api.user_exists(client_id)
    finally:
        api.close()
