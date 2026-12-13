import uuid

import httpx

from app.exceptions import GladosUnavailableError

GLADOS_TIMEOUT_SECONDS = 3.0
ACTIVE_STATUS = "ACTIVE"


class GladosApi:
    def __init__(
        self,
        base_url: str,
        *,
        transport: httpx.BaseTransport | None = None,
    ):
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=GLADOS_TIMEOUT_SECONDS,
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    def user_exists(self, user_id: uuid.UUID) -> bool:
        try:
            response = self._client.get(f"/api/v1/users/{user_id}")
        except httpx.HTTPError as exc:
            raise GladosUnavailableError from exc

        if response.status_code == httpx.codes.NOT_FOUND:
            return False
        if response.status_code != httpx.codes.OK:
            raise GladosUnavailableError

        try:
            payload = response.json()
            external_id = uuid.UUID(str(payload["external_id"]))
            account_status = payload["status"]
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            raise GladosUnavailableError from exc

        if not isinstance(account_status, str):
            raise GladosUnavailableError
        if external_id != user_id:
            raise GladosUnavailableError
        return account_status == ACTIVE_STATUS
