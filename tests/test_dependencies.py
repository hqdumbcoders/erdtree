from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.dependencies import get_glados_api
from app.exceptions import GLADOS_UNAVAILABLE_DETAIL


def request_with_state(**state) -> SimpleNamespace:
    return SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(**state)))


def test_get_glados_api_returns_configured_adapter() -> None:
    adapter = object()

    assert get_glados_api(request_with_state(glados=adapter)) is adapter


def test_get_glados_api_requires_configured_adapter() -> None:
    with pytest.raises(HTTPException) as exc_info:
        get_glados_api(request_with_state())

    assert exc_info.value.status_code == 503
    assert exc_info.value.detail == GLADOS_UNAVAILABLE_DETAIL
