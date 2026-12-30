"""Integration tests for LSP actions in the editor using Playwright.

These tests verify that LSP features like hover work correctly
in the Monaco editor with the basedpyright language server.
"""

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


TEST_PYTHON_CONTENT = '''"""Module for LSP testing."""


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
def lsp_test_folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Create a test folder with Python files for LSP testing.

    Using module scope to share the folder across all tests.
    """
    test_dir = tmp_path_factory.mktemp("lsp_test_project")

    main_py = test_dir / "main.py"
    main_py.write_text(TEST_PYTHON_CONTENT)

    return test_dir


@pytest.fixture
def lsp_editor_page(
    reflex_web_app: AppHarness, page: Page, lsp_test_folder: Path, monkeypatch: pytest.MonkeyPatch
) -> Page:
    """Navigate to the app and open a Python file for LSP testing."""
    page = navigate_to_app_with_path(reflex_web_app, page, lsp_test_folder, monkeypatch)
    open_file(page, "main.py")
    wait_for_editor_visible(page, timeout=15000)
    return page


@pytest.mark.parametrize(("symbol", "line"), [("greet", 20), ("Calculator", 21)])
def test_hover_shows_symbol(lsp_editor_page: Page, symbol: str, line: int) -> None:
    lsp_editor_page.evaluate(
        """line => {
            const editor = window.monaco.editor.getEditors()[0];
            editor.focus();
            editor.setPosition({lineNumber: line, column: 11});
            editor.trigger("test", "editor.action.showHover", null);
        }""",
        line,
    )
    expect(lsp_editor_page.locator(".monaco-hover-content").first).to_contain_text(symbol, timeout=15000)


def test_f12_navigates_to_function_definition(lsp_editor_page: Page) -> None:
    check_definition(lsp_editor_page, 20, 4)
