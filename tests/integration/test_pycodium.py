"""Integration tests for PyCodium using Playwright."""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
from playwright.sync_api import ConsoleMessage, Page, expect

from tests.helpers import open_file

if TYPE_CHECKING:
    from reflex.testing import AppHarness


def test_frontend_reachable(reflex_web_app: AppHarness) -> None:
    """Test that the frontend is reachable via HTTP."""
    assert reflex_web_app.frontend_url is not None
    response = httpx.get(reflex_web_app.frontend_url, timeout=60)
    assert response.status_code == 200


def test_app_loads_with_dark_theme(app_page: Page) -> None:
    """Test that the app loads with dark theme."""
    root_theme = app_page.locator('div[data-is-root-theme="true"]')
    expect(root_theme).to_be_visible()


def test_activity_bar_visible(app_page: Page) -> None:
    """Test that the activity bar is visible with icons."""
    activity_bar = app_page.locator('[class*="bg-pycodium-activity-bar"]')
    expect(activity_bar).to_be_visible()


def test_activity_bar_icons_have_tooltips(app_page: Page) -> None:
    """Test that activity bar icons have proper tooltips."""
    explorer_icon = app_page.locator('[title="Explorer"]')
    expect(explorer_icon).to_be_visible()

    search_icon = app_page.locator('[title="Search"]')
    expect(search_icon).to_be_visible()

    settings_icon = app_page.locator('[title="Settings"]')
    expect(settings_icon).to_be_visible()


def test_status_bar_visible(app_page: Page) -> None:
    """Test that the status bar is visible."""
    status_bar = app_page.locator('[class*="bg-pycodium-statusbar-bg"]')
    expect(status_bar).to_be_visible()


def test_sidebar_toggle(app_page: Page) -> None:
    """Test that clicking the explorer icon toggles the sidebar."""
    explorer_icon = app_page.locator('[title="Explorer"].w-12.h-12')
    sidebar = app_page.locator("div.bg-pycodium-sidebar-bg.overflow-auto")
    expect(sidebar).to_be_visible()

    explorer_icon.click()
    expect(sidebar).not_to_be_visible()

    explorer_icon.click()
    expect(sidebar).to_be_visible()


def test_sidebar_resize_preserves_percentage_constraints(app_page: Page) -> None:
    """The sidebar starts at 20% and can resize between 15% and 40%."""
    separator = app_page.get_by_role("separator")
    expect(separator).to_be_visible()
    expect(separator).to_have_attribute("aria-valuemin", "15")
    expect(separator).to_have_attribute("aria-valuemax", "40")
    expect(separator).to_have_attribute("aria-valuenow", "20")

    separator.press("End")
    expect(separator).to_have_attribute("aria-valuenow", "40")
    separator.press("Home")
    expect(separator).to_have_attribute("aria-valuenow", "15")


def test_switch_sidebar_tabs(app_page: Page) -> None:
    """Test switching between sidebar tabs."""
    explorer_icon = app_page.locator('[title="Explorer"]')
    search_icon = app_page.locator('[title="Search"]')

    search_content = app_page.get_by_text("Search functionality would be here")

    search_icon.click()
    expect(search_content).to_be_visible()

    explorer_icon.click()
    expect(search_content).not_to_be_visible()


def test_source_control_tab(app_page: Page) -> None:
    """Test the source control tab content."""
    source_control_icon = app_page.locator('[title="Source Control"]')
    source_control_content = app_page.get_by_text("Source control functionality would be here")

    source_control_icon.click()
    expect(source_control_content).to_be_visible()


def test_debug_tab(app_page: Page) -> None:
    """Test the debug tab content."""
    debug_icon = app_page.locator('[title="Debug"]')
    debug_content = app_page.get_by_text("Debugging tools would be here")

    debug_icon.click()
    expect(debug_content).to_be_visible()


def test_extensions_tab(app_page: Page) -> None:
    """Test the extensions tab content."""
    extensions_icon = app_page.locator('[title="Extensions"]')
    extensions_content = app_page.get_by_text("Extensions marketplace would be here")

    extensions_icon.click()
    expect(extensions_content).to_be_visible()


def test_page_title(app_page: Page) -> None:
    """Test that the page has the correct title."""
    expect(app_page).to_have_title("PyCodium")


def test_app_component_tailwind_classes_are_generated(app_page: Page) -> None:
    """Ensure Tailwind classes from compiled app_components are generated."""
    required_classes = [
        "bg-pycodium-activity-bar",
        "bg-pycodium-sidebar-bg",
        "bg-pycodium-statusbar-bg",
        "text-pycodium-text",
        "text-pycodium-icon",
        "border-pycodium-highlight",
        "bg-pycodium-tab-inactive",
    ]

    for class_name in required_classes:
        is_present = app_page.evaluate(
            """(className) => {
                for (const sheet of document.styleSheets) {
                    for (const rule of sheet.cssRules || []) {
                        if (rule.selectorText?.includes('.' + className)) return true;
                    }
                }
                return false;
            }""",
            class_name,
        )
        assert is_present, f"Tailwind class {class_name!r} is missing from the generated stylesheet"


def test_editor_tab_colors_follow_active_tab(multi_file_page: Page) -> None:
    """Check colors applied via @apply, which need not emit utility selectors."""
    first_tab = open_file(multi_file_page, "first_file.py")
    second_tab = open_file(multi_file_page, "second_file.py")

    # Resolve the theme variables through CSS so this also works if the theme changes.
    colors = multi_file_page.evaluate(
        """() => {
            const probe = document.createElement('div');
            document.body.appendChild(probe);
            const colors = ['active', 'inactive'].map(state => {
                probe.style.backgroundColor = `var(--pycodium-tab-${state})`;
                return getComputedStyle(probe).backgroundColor;
            });
            probe.remove();
            return colors;
        }"""
    )
    active_color, inactive_color = colors
    assert active_color != inactive_color

    expect(second_tab).to_have_css("background-color", active_color)
    expect(first_tab).to_have_css("background-color", inactive_color)

    first_tab.click()
    # Move away from the tab to check its resting color rather than its hover color.
    multi_file_page.locator('[title="Explorer"]').hover()
    expect(first_tab).to_have_css("background-color", active_color)
    expect(second_tab).to_have_css("background-color", inactive_color)


def test_no_console_errors(app_page: Page) -> None:
    """Test that there are no critical console errors on page load."""
    errors: list[str] = []

    def handle_console(msg: ConsoleMessage) -> None:
        if msg.type == "error":
            text = msg.text
            # Filter out expected errors (Tauri not available, React Fragment warning)
            is_expected_error = "__TAURI__" in text or "Failed to load resource" in text or "React.Fragment" in text
            if not is_expected_error:
                errors.append(text)

    app_page.on("console", handle_console)
    app_page.reload()
    app_page.wait_for_load_state("networkidle")

    # Wait for a known element to ensure page has finished rendering
    activity_bar = app_page.locator('[class*="bg-pycodium-activity-bar"]')
    expect(activity_bar).to_be_visible()

    assert len(errors) == 0, f"Console errors found: {errors}"
