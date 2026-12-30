"""Exercise navigation and file opening after interpreter changes."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from playwright.sync_api import expect

from tests.helpers import (
    check_definition,
    navigate_to_app_with_path,
    open_file,
    wait_for_editor_visible,
)

if TYPE_CHECKING:
    from pathlib import Path

    from playwright.sync_api import Page
    from reflex.testing import AppHarness


LSP_TEST_FILE_CONTENT = '''"""Module with code to test LSP features."""


def greet(name: str) -> str:
    """Greet a person."""
    return f"Hello, {name}!"


class Calculator:
    """A simple calculator."""

    def __init__(self, value: int = 0) -> None:
        self.value = value

    def add(self, x: int) -> int:
        self.value += x
        return self.value


result = greet("World")
calc = Calculator(10)
'''


@pytest.fixture(scope="module")
def lsp_interpreter_test_folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Create a test folder with Python files for LSP testing after interpreter change."""
    test_dir = tmp_path_factory.mktemp("lsp_interpreter_test")
    main_py = test_dir / "main.py"
    main_py.write_text(LSP_TEST_FILE_CONTENT)
    return test_dir


def _select_python_interpreter(page: Page) -> None:
    """Open command palette and select the first available Python interpreter.

    Args:
        page: Playwright page instance.
    """
    page.keyboard.press("Meta+Shift+p")

    input_field = page.locator("#command-palette-input")
    expect(input_field).to_be_visible(timeout=5000)
    input_field.fill("Python: Select")

    python_command = page.locator("#command-select-python")
    expect(python_command).to_be_visible(timeout=5000)
    python_command.click()

    interpreter_list = page.locator("#interpreter-list")
    expect(interpreter_list).to_be_visible(timeout=15000)

    first_interpreter = interpreter_list.locator(".command-palette-item").first
    expect(first_interpreter).to_be_visible(timeout=5000)
    first_interpreter.click()

    expect(page.locator("#command-palette-container")).not_to_be_visible(timeout=15000)


@pytest.mark.parametrize(("usage", "definition"), [(20, 4), (21, 9)])
def test_definition_after_interpreter_change(
    reflex_web_app: AppHarness,
    page: Page,
    lsp_interpreter_test_folder: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    usage: int,
    definition: int,
) -> None:
    navigate_to_app_with_path(reflex_web_app, page, lsp_interpreter_test_folder, monkeypatch)
    open_file(page, "main.py")
    wait_for_editor_visible(page, timeout=15000)
    _select_python_interpreter(page)
    check_definition(page, usage, definition)


def test_file_opens_after_interpreter_change(
    reflex_web_app: AppHarness, page: Page, lsp_interpreter_test_folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    navigate_to_app_with_path(reflex_web_app, page, lsp_interpreter_test_folder, monkeypatch)
    expect(page.locator(".file-item").first).to_be_visible(timeout=15000)
    _select_python_interpreter(page)
    open_file(page, "main.py")
    wait_for_editor_visible(page, timeout=15000)
    expect(page.locator(".view-line:has-text('def greet')")).to_be_visible(timeout=10000)
