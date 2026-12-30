"""Integration tests for the production backend accepting Tauri frontend origins."""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
from reflex.testing import AppHarness

from pycodium.constants import PROJECT_ROOT_DIR, TAURI_ORIGINS

if TYPE_CHECKING:
    from pathlib import Path

    import pytest


def test_event_websocket_accepts_tauri_origin(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Test that the backend accepts the configured Tauri frontend origins."""
    # This second harness must not rebuild the session-scoped browser app's live frontend.
    monkeypatch.setenv("REFLEX_WEB_WORKDIR", str(tmp_path / ".web"))
    monkeypatch.setenv("REFLEX_CORS_ALLOWED_ORIGINS", ",".join(TAURI_ORIGINS))
    with AppHarness.create(root=PROJECT_ROOT_DIR) as harness:
        assert harness.backend is not None
        assert harness.backend.servers
        assert harness.backend.servers[0].sockets
        port = harness.backend.servers[0].sockets[0].getsockname()[1]
        backend_url = f"http://127.0.0.1:{port}"

        for origin in TAURI_ORIGINS:
            response = httpx.get(
                f"{backend_url}/_event/",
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
