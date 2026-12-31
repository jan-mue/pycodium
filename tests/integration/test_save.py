"""Integration tests for saving edits from Monaco."""

from __future__ import annotations

from typing import TYPE_CHECKING

from reflex.testing import AppHarness

from tests.helpers import open_file, wait_for_editor_content

if TYPE_CHECKING:
    from pathlib import Path

    from playwright.sync_api import Page


def test_save_immediately_after_typing(cli_app_page: Page, test_folder: Path) -> None:
    """Save the complete buffer even when edits are still in flight."""
    page = cli_app_page
    open_file(page, "file2.txt")
    wait_for_editor_content(page, "some text", timeout=10000).click()
    page.keyboard.press("End")
    page.keyboard.type("abcdefghij")
    page.keyboard.press("Meta+s")

    file_path = test_folder / "file2.txt"
    AppHarness.poll_for_or_raise_timeout(lambda: file_path.read_text() == "some textabcdefghij")
    wait_for_editor_content(page, "some textabcdefghij")

    # The same model must still accept changes from outside the IDE.
    file_path.write_text("external edit")
    wait_for_editor_content(page, "external edit", timeout=10000)
