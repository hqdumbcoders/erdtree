import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.product import Product

PRODUCT_PAYLOAD = {
    "label": "Математика",
    "description": "Подготовка к экзамену",
    "duration": 60,
    "price": 1500,
}


def create_product(
    client: TestClient,
    headers: dict[str, str],
    **overrides,
) -> dict:
    response = client.post(
        "/api/v1/products",
        json={**PRODUCT_PAYLOAD, **overrides},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def test_create_product_returns_created_product(
    client: TestClient,
    master_id: uuid.UUID,
    auth_headers,
) -> None:
    response = client.post(
        "/api/v1/products",
        json=PRODUCT_PAYLOAD,
        headers=auth_headers(master_id),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["master_id"] == str(master_id)
    assert body["label"] == "Математика"
    assert body["duration"] == 60
    assert body["price"] == 1500
    assert body["currency"] == "RUB"
    assert body["is_active"] is True
    assert "id" not in body


@pytest.mark.parametrize(
    "forbidden_field",
    ["master_id", "owner", "external_id", "id", "is_active", "currency"],
)
def test_create_rejects_owner_and_internal_fields(
    client: TestClient,
    master_id: uuid.UUID,
    auth_headers,
    forbidden_field: str,
) -> None:
    response = client.post(
        "/api/v1/products",
        json={**PRODUCT_PAYLOAD, forbidden_field: str(uuid.uuid4())},
        headers=auth_headers(master_id),
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {**PRODUCT_PAYLOAD, "label": ""},
        {**PRODUCT_PAYLOAD, "label": "   "},
        {**PRODUCT_PAYLOAD, "duration": 0},
        {**PRODUCT_PAYLOAD, "duration": -1},
        {**PRODUCT_PAYLOAD, "duration": 2_147_483_648},
        {**PRODUCT_PAYLOAD, "price": -1},
        {**PRODUCT_PAYLOAD, "price": 2_147_483_648},
        {k: v for k, v in PRODUCT_PAYLOAD.items() if k != "label"},
    ],
)
def test_create_rejects_invalid_payload(
    client: TestClient,
    master_id: uuid.UUID,
    auth_headers,
    payload: dict,
) -> None:
    response = client.post(
        "/api/v1/products",
        json=payload,
        headers=auth_headers(master_id),
    )

    assert response.status_code == 422


def test_create_accepts_boundary_values(
    client: TestClient,
    master_id: uuid.UUID,
    auth_headers,
) -> None:
    response = client.post(
        "/api/v1/products",
        json={**PRODUCT_PAYLOAD, "duration": 1, "price": 0},
        headers=auth_headers(master_id),
    )

    assert response.status_code == 201


def test_get_own_product(
    client: TestClient,
    master_id: uuid.UUID,
    auth_headers,
) -> None:
    product = create_product(client, auth_headers(master_id))

    response = client.get(
        f"/api/v1/products/{product['external_id']}",
        headers=auth_headers(master_id),
    )

    assert response.status_code == 200
    assert response.json()["external_id"] == product["external_id"]


def test_other_master_cannot_read_product(
    client: TestClient,
    master_id: uuid.UUID,
    other_master_id: uuid.UUID,
    auth_headers,
) -> None:
    product = create_product(client, auth_headers(master_id))

    response = client.get(
        f"/api/v1/products/{product['external_id']}",
        headers=auth_headers(other_master_id),
    )

    assert response.status_code == 404


def test_update_product_partially(
    client: TestClient,
    master_id: uuid.UUID,
    auth_headers,
) -> None:
    product = create_product(client, auth_headers(master_id))

    response = client.put(
        f"/api/v1/products/{product['external_id']}",
        json={"label": "Физика", "duration": 90},
        headers=auth_headers(master_id),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["label"] == "Физика"
    assert body["duration"] == 90
    assert body["price"] == 1500
    assert body["description"] == "Подготовка к экзамену"


def test_update_rejects_empty_body(
    client: TestClient,
    master_id: uuid.UUID,
    auth_headers,
) -> None:
    product = create_product(client, auth_headers(master_id))

    response = client.put(
        f"/api/v1/products/{product['external_id']}",
        json={},
        headers=auth_headers(master_id),
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {"label": ""},
        {"label": "   "},
        {"duration": 0},
        {"duration": -1},
        {"duration": 2_147_483_648},
        {"price": -1},
        {"price": 2_147_483_648},
    ],
)
def test_update_rejects_invalid_payload(
    client: TestClient,
    master_id: uuid.UUID,
    auth_headers,
    payload: dict,
) -> None:
    product = create_product(client, auth_headers(master_id))

    response = client.put(
        f"/api/v1/products/{product['external_id']}",
        json=payload,
        headers=auth_headers(master_id),
    )

    assert response.status_code == 422


def test_update_accepts_boundary_values(
    client: TestClient,
    master_id: uuid.UUID,
    auth_headers,
) -> None:
    product = create_product(client, auth_headers(master_id))

    response = client.put(
        f"/api/v1/products/{product['external_id']}",
        json={"duration": 1, "price": 0},
        headers=auth_headers(master_id),
    )

    assert response.status_code == 200
    assert response.json()["duration"] == 1
    assert response.json()["price"] == 0


@pytest.mark.parametrize("field", ["label", "duration", "price"])
def test_update_rejects_explicit_null(
    client: TestClient,
    master_id: uuid.UUID,
    auth_headers,
    field: str,
) -> None:
    product = create_product(client, auth_headers(master_id))

    response = client.put(
        f"/api/v1/products/{product['external_id']}",
        json={field: None},
        headers=auth_headers(master_id),
    )

    assert response.status_code == 422


def test_update_can_clear_description(
    client: TestClient,
    master_id: uuid.UUID,
    auth_headers,
) -> None:
    product = create_product(client, auth_headers(master_id))

    response = client.put(
        f"/api/v1/products/{product['external_id']}",
        json={"description": None},
        headers=auth_headers(master_id),
    )

    assert response.status_code == 200
    assert response.json()["description"] is None


@pytest.mark.parametrize(
    "forbidden_field",
    ["master_id", "owner", "external_id", "id", "is_active", "currency"],
)
def test_update_rejects_owner_and_internal_fields(
    client: TestClient,
    master_id: uuid.UUID,
    auth_headers,
    forbidden_field: str,
) -> None:
    product = create_product(client, auth_headers(master_id))

    response = client.put(
        f"/api/v1/products/{product['external_id']}",
        json={forbidden_field: str(uuid.uuid4())},
        headers=auth_headers(master_id),
    )

    assert response.status_code == 422

    read_response = client.get(
        f"/api/v1/products/{product['external_id']}",
        headers=auth_headers(master_id),
    )
    assert read_response.json()["master_id"] == str(master_id)


def test_other_master_cannot_update_product(
    client: TestClient,
    master_id: uuid.UUID,
    other_master_id: uuid.UUID,
    auth_headers,
) -> None:
    product = create_product(client, auth_headers(master_id))

    response = client.put(
        f"/api/v1/products/{product['external_id']}",
        json={"price": 1},
        headers=auth_headers(other_master_id),
    )

    assert response.status_code == 404


def test_delete_soft_deletes_and_hides_product(
    client: TestClient,
    db_session: Session,
    master_id: uuid.UUID,
    auth_headers,
) -> None:
    product = create_product(client, auth_headers(master_id))

    response = client.delete(
        f"/api/v1/products/{product['external_id']}",
        headers=auth_headers(master_id),
    )

    assert response.status_code == 204

    read_response = client.get(
        f"/api/v1/products/{product['external_id']}",
        headers=auth_headers(master_id),
    )
    assert read_response.status_code == 404

    stored = db_session.scalar(
        select(Product).where(Product.external_id == uuid.UUID(product["external_id"]))
    )
    assert stored is not None
    assert stored.is_active is False


def test_other_master_cannot_delete_product(
    client: TestClient,
    master_id: uuid.UUID,
    other_master_id: uuid.UUID,
    auth_headers,
) -> None:
    product = create_product(client, auth_headers(master_id))

    response = client.delete(
        f"/api/v1/products/{product['external_id']}",
        headers=auth_headers(other_master_id),
    )

    assert response.status_code == 404


def test_unknown_product_returns_404(
    client: TestClient,
    master_id: uuid.UUID,
    auth_headers,
) -> None:
    response = client.get(
        f"/api/v1/products/{uuid.uuid4()}",
        headers=auth_headers(master_id),
    )

    assert response.status_code == 404


def test_product_id_must_be_uuid(
    client: TestClient,
    master_id: uuid.UUID,
    auth_headers,
) -> None:
    response = client.get(
        "/api/v1/products/not-a-uuid",
        headers=auth_headers(master_id),
    )

    assert response.status_code == 422


def test_authentication_is_required(client: TestClient) -> None:
    response = client.post("/api/v1/products", json=PRODUCT_PAYLOAD)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_invalid_token_is_rejected(client: TestClient) -> None:
    response = client.get(
        f"/api/v1/products/{uuid.uuid4()}",
        headers={"Authorization": "Bearer not-a-token"},
    )

    assert response.status_code == 401


def test_expired_token_is_rejected(
    client: TestClient,
    master_id: uuid.UUID,
    access_token,
) -> None:
    token = access_token(master_id, expired=True)

    response = client.get(
        f"/api/v1/products/{uuid.uuid4()}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_refresh_token_is_rejected(
    client: TestClient,
    master_id: uuid.UUID,
    access_token,
) -> None:
    token = access_token(master_id, token_type="refresh")

    response = client.get(
        f"/api/v1/products/{uuid.uuid4()}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "subject",
    [None, "not-a-uuid", 123],
    ids=["missing", "non_uuid", "non_string"],
)
def test_invalid_subject_is_rejected(
    client: TestClient,
    encode_token,
    subject,
) -> None:
    payload = {
        "role": "user",
        "type": "access",
        "exp": datetime.now(UTC) + timedelta(minutes=5),
    }
    if subject is not None:
        payload["sub"] = subject

    response = client.get(
        f"/api/v1/products/{uuid.uuid4()}",
        headers={"Authorization": f"Bearer {encode_token(payload)}"},
    )

    assert response.status_code == 401
