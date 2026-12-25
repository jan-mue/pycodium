"""Integration tests for the production backend accepting Tauri frontend origins."""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
import pytest
from reflex import constants
from reflex.config import environment
from reflex.testing import AppHarness

from pycodium.constants import PROJECT_ROOT_DIR, TAURI_ORIGINS

if TYPE_CHECKING:
    from collections.abc import Generator


@pytest.fixture(scope="module")
def production_app_harness() -> Generator[AppHarness, None, None]:
    """Start the PyCodium app in production mode with AppHarness."""
    with pytest.MonkeyPatch.context() as monkeypatch:
        original_set = environment.REFLEX_ENV_MODE.set

        def set_prod_mode(_value: constants.Env | None) -> None:
            original_set(constants.Env.PROD)

        monkeypatch.setattr(environment.REFLEX_ENV_MODE, "set", set_prod_mode)
        monkeypatch.setenv("REFLEX_ENV_MODE", constants.Env.PROD.value)
        with AppHarness.create(root=PROJECT_ROOT_DIR) as harness:
            yield harness


def _backend_url(harness: AppHarness) -> str:
    """Get the URL of the running AppHarness backend."""
    assert harness.backend is not None
    assert harness.backend.servers
    assert harness.backend.servers[0].sockets
    port = harness.backend.servers[0].sockets[0].getsockname()[1]
    return f"http://127.0.0.1:{port}"


@pytest.mark.parametrize("origin", TAURI_ORIGINS)
def test_event_websocket_accepts_tauri_origin(production_app_harness: AppHarness, origin: str) -> None:
    """Test that the production event websocket accepts Tauri frontend origins."""
    response = httpx.get(
        f"{_backend_url(production_app_harness)}/_event/",
        params={"EIO": "4", "transport": "polling"},
        headers={"Origin": origin},
        timeout=10,
    )

    # The origin check passes, so Engine.IO moves on to rejecting the polling
    # transport because PyCodium only serves websocket events.
    assert response.status_code == 400
    assert "Invalid transport" in response.text
    assert "not an accepted origin" not in response.text
    assert set(response.headers.get_list("access-control-allow-origin")) == {origin}


@pytest.mark.parametrize("origin", TAURI_ORIGINS)
def test_session_exchange_accepts_tauri_origin(production_app_harness: AppHarness, origin: str) -> None:
    """Test that the production backend trusts Tauri origins during session exchange."""
    response = httpx.post(
        f"{_backend_url(production_app_harness)}/_reflex/session",
        headers={"Origin": origin},
        json={"session_token": "invalid"},
        timeout=10,
    )

    # A trusted origin reaches token validation (401), while an untrusted origin
    # is rejected before the token is checked (403).
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired session token."
