from uuid import UUID

import jwt

from app.config import settings

ALGORITHM = "HS256"


class InvalidTokenError(Exception):
    """Raised when an access token is missing, invalid, or expired."""


def decode_access_token(token: str) -> UUID:
    try:
        payload = jwt.decode(
            token,
            settings.AUTH_SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError as exc:
        raise InvalidTokenError from exc

    if payload.get("type") != "access":
        raise InvalidTokenError

    subject = payload.get("sub")
    if not isinstance(subject, str):
        raise InvalidTokenError

    try:
        return UUID(subject)
    except ValueError as exc:
        raise InvalidTokenError from exc
