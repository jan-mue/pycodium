"""Regressions for language server failures and process cleanup."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import pytest

from pycodium.utils.lsp_client import BasedPyrightLSPClient

if TYPE_CHECKING:
    from pathlib import Path

    from pytest_mock import MockerFixture


@pytest.mark.parametrize("failure", [RuntimeError("LSP shutdown error"), BrokenPipeError(), TimeoutError()])
async def test_shutdown_failure_reaps_process(mocker: MockerFixture, failure: Exception) -> None:
    client = BasedPyrightLSPClient()
    process = mocker.Mock(returncode=None)
    process.wait = mocker.AsyncMock(return_value=0)
    client.process = process
    mocker.patch.object(client, "_send_request", new_callable=mocker.AsyncMock, side_effect=failure)
    await client.stop_server()
    process.terminate.assert_called_once()
    process.wait.assert_awaited_once()
    assert client.process is None


async def test_unresponsive_process_is_killed(mocker: MockerFixture) -> None:
    client = BasedPyrightLSPClient()
    process = mocker.Mock(returncode=None)
    process.wait = mocker.AsyncMock(side_effect=[TimeoutError(), 0])
    client.process = process
    mocker.patch.object(client, "_send_request", new_callable=mocker.AsyncMock, side_effect=RuntimeError("shutdown"))
    await client.stop_server()
    process.terminate.assert_called_once()
    process.kill.assert_called_once()
    assert process.wait.await_count == 2
    assert client.process is None


async def test_initialization_failure_reaps_candidate(mocker: MockerFixture) -> None:
    client = BasedPyrightLSPClient()
    process = mocker.Mock(returncode=None)
    process.wait = mocker.AsyncMock(return_value=0)
    process.stdout.read = mocker.AsyncMock(return_value=b"")
    mocker.patch("asyncio.create_subprocess_exec", new_callable=mocker.AsyncMock, return_value=process)
    mocker.patch.object(client, "_initialize", new_callable=mocker.AsyncMock, side_effect=RuntimeError("initialize"))
    with pytest.raises(RuntimeError, match="initialize"):
        await client.start_server()
    process.terminate.assert_called_once()
    process.wait.assert_awaited_once()
    assert client.process is None


@pytest.mark.parametrize("data", [b"", b"Content-Length: bad\r\n\r\n"])
async def test_reader_failure_wakes_pending_requests(mocker: MockerFixture, data: bytes) -> None:
    process = mocker.Mock(returncode=1)
    process.stdout.read = mocker.AsyncMock(return_value=data)
    mocker.patch("asyncio.create_subprocess_exec", return_value=process)
    client = BasedPyrightLSPClient()
    process.stdin.drain = mocker.AsyncMock()
    async with asyncio.timeout(1):
        with pytest.raises(RuntimeError, match="disconnected"):
            await client.start_server()
    assert client.reader is None
    assert client.process is None
    assert not client.pending_requests


async def test_workspace_initialization(mocker: MockerFixture, tmp_path: Path) -> None:
    client = BasedPyrightLSPClient(project_root=tmp_path)
    request = mocker.patch.object(client, "_send_request", new_callable=mocker.AsyncMock)
    mocker.patch.object(client, "_send_notification", new_callable=mocker.AsyncMock)
    process = mocker.Mock(returncode=0)
    process.wait = mocker.AsyncMock(return_value=0)
    mocker.patch("asyncio.create_subprocess_exec", return_value=process)
    await client.start_server()
    try:
        assert request.await_args is not None
        assert request.await_args.args[1]["workspaceFolders"] == [{"uri": tmp_path.as_uri(), "name": tmp_path.name}]
    finally:
        await client.stop_server()
