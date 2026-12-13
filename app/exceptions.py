GLADOS_UNAVAILABLE_DETAIL = "Glados is unavailable"


class ProductNotFoundError(Exception):
    """Raised when a product does not exist for the requesting master."""


class ClientNotFoundError(Exception):
    """Raised when a client account is missing or inactive in Glados."""


class GladosUnavailableError(Exception):
    """Raised when Glados cannot confirm whether a client account exists."""
