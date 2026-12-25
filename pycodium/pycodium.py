"""Welcome to Reflex! This file outlines the steps to create a basic app."""

import logging
from typing import TYPE_CHECKING

import reflex as rx
from reflex.app import App
from reflex.config import get_config
from reflex.event import EventSpec
from reflex.session_middleware import session_endpoint, trusted_session_origins
from reflex.utils.exec import is_prod_mode
from typing_extensions import override

from pycodium.components.activity_bar import activity_bar
from pycodium.components.editor_area import editor_area
from pycodium.components.hotkey_watcher import GlobalHotkeyWatcher
from pycodium.components.menu_events import tauri_menu_handler
from pycodium.components.resizable_panels import group, handle, panel
from pycodium.components.sidebar import sidebar
from pycodium.components.status_bar import status_bar
from pycodium.constants import TAURI_ORIGINS
from pycodium.state import EditorState

if TYPE_CHECKING:
    from starlette.requests import Request
    from starlette.responses import Response

logger = logging.getLogger(__name__)


def backend_exception_handler(exception: Exception) -> EventSpec:
    """Handle backend exceptions and show appropriate toast messages.

    Args:
        exception: The exception that occurred.

    Returns:
        An EventSpec with an error toast describing the error.
    """
    if isinstance(exception, PermissionError):
        logger.error("Permission denied: %s", exception)
        return rx.toast.error(f"Permission denied: {exception.filename or 'unknown file'}")

    if isinstance(exception, FileNotFoundError):
        logger.error("File not found: %s", exception)
        return rx.toast.error(f"File not found: {exception.filename or 'unknown file'}")

    if isinstance(exception, IsADirectoryError):
        logger.error("Is a directory: %s", exception)
        return rx.toast.error(f"Cannot open directory as file: {exception.filename or 'unknown'}")

    if isinstance(exception, OSError):
        logger.error("I/O error: %s", exception)
        return rx.toast.error(f"I/O error: {exception.strerror or str(exception)}")

    logger.error("Unhandled exception: %s", exception)
    if is_prod_mode():
        error_message = "An unexpected error occurred. Please try again."
    else:
        error_message = f"{type(exception).__name__}: {exception}"

    return rx.toast(
        "An error occurred.",
        level="error",
        description=error_message,
        position="top-center",
        id="backend_error",
        style={"width": "500px"},
    )


def index() -> rx.Component:
    """Main page of the PyCodium IDE. Test."""
    return rx.el.div(
        GlobalHotkeyWatcher.create(
            on_key_down=lambda key, key_info: rx.cond(
                key_info.meta_key & rx.Var.create(["s", "w"]).contains(key),
                EditorState.on_key_down(key, key_info).prevent_default,
                None,
            )
        ),
        tauri_menu_handler(
            on_file_selected=EditorState.menu_open_file,
            on_folder_selected=EditorState.menu_open_folder,
            on_save=EditorState.menu_save,
            on_save_as=EditorState.menu_save_as,
            on_close_tab=EditorState.menu_close_tab,
        ),
        rx.el.div(
            activity_bar(),
            group(
                rx.cond(
                    EditorState.sidebar_visible,
                    rx.fragment(
                        panel(
                            sidebar(),
                            default_size=20,
                            min_size=15,
                            max_size=40,
                            class_name="h-full",
                        ),
                        handle(
                            class_name="w-1 hover:bg-pycodium-highlight hover:cursor-col-resize",
                        ),
                    ),
                ),
                panel(
                    rx.el.div(
                        group(
                            panel(
                                editor_area(),
                                class_name="h-full overflow-hidden",
                            ),
                            direction="vertical",
                            class_name="h-full",
                        ),
                        class_name="h-full flex flex-col overflow-hidden",
                    ),
                    class_name="h-full",
                ),
                direction="horizontal",
                class_name="flex-1",
            ),
            class_name="flex-1 flex overflow-hidden",
        ),
        status_bar(),
        class_name="h-screen flex flex-col overflow-hidden bg-pycodium-bg",
    )


class PyCodiumApp(App):
    """Reflex app that trusts the Tauri frontend origins for browser sessions."""

    @override
    def __post_init__(self) -> None:
        if is_prod_mode():
            config = get_config()
            config.cors_allowed_origins = list(
                dict.fromkeys((*[origin for origin in config.cors_allowed_origins if origin != "*"], *TAURI_ORIGINS))
            )
            config._non_default_attributes.add("cors_allowed_origins")  # type: ignore[reportPrivateUsage]
        super().__post_init__()

    @override
    async def _issue_session(self, request: "Request") -> "Response":
        """Issue a browser session, accepting the Tauri frontend origins.

        Tauri serves the production frontend from a custom protocol origin,
        which Reflex's configured origins do not include for session exchange.

        Args:
            request: The incoming session request.

        Returns:
            Session metadata and the HttpOnly cookie.
        """
        config = get_config()
        return await session_endpoint(
            request,
            manager=self._session_token_manager,
            allowed_origins=(*trusted_session_origins(config), *TAURI_ORIGINS),
            trusted_proxy_hops=config.trusted_proxy_hops,
        )


app = PyCodiumApp(
    stylesheets=["/index.css"],
    backend_exception_handler=backend_exception_handler,
)
app.add_page(index, title="PyCodium", description="A modern Python IDE.", on_load=EditorState.open_project)
