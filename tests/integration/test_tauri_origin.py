"""Integration tests for the production backend accepting Tauri frontend origins."""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
import pytest
from reflex.testing import AppHarness

from pycodium.constants import PROJECT_ROOT_DIR, TAURI_ORIGINS

if TYPE_CHECKING:
    from collections.abc import Generator


@pytest.fixture(scope="module")
def tauri_origin_harness() -> Generator[AppHarness, None, None]:
    """Start the app with the same Tauri origin allowlist as PyCodium."""
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setenv("REFLEX_CORS_ALLOWED_ORIGINS", ",".join(TAURI_ORIGINS))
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
def test_event_websocket_accepts_tauri_origin(tauri_origin_harness: AppHarness, origin: str) -> None:
    """Test that the backend accepts the configured Tauri frontend origins."""
    response = httpx.get(
        f"{_backend_url(tauri_origin_harness)}/_event/",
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
