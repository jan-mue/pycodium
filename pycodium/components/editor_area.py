"""Builds the editor area component, which includes the editor tabs and the editor content."""

import reflex as rx

from pycodium.components.editor_tabs import editor_tabs
from pycodium.components.monaco import monaco
from pycodium.components.settings import settings
from pycodium.state import EditorState

default_monaco_options = {
    "selectOnLineNumbers": True,
    "roundedSelection": False,
    "readOnly": False,
    "cursorStyle": "line",
    "automaticLayout": True,
    "minimap": {"enabled": True},
    "scrollBeyondLastLine": False,
    "lineNumbers": "on",
}


def editor_content() -> rx.Component:
    """Builds the editor content area based on the active tab."""
    active_tab = EditorState.active_tab

    return rx.cond(
        active_tab.is_none(),
        rx.el.div(
            rx.el.div("Welcome to PyCodium", class_name="text-xl mb-2"),
            rx.el.div("Open a file to start editing", class_name="text-sm"),
            class_name="flex-1 flex items-center justify-center text-muted-foreground flex-col",
        ),
        rx.el.div(
            rx.cond(
                active_tab.is_special & (active_tab.special_component == "settings"),
                settings(),
                monaco(
                    value=active_tab.content,
                    language=active_tab.language,
                    path=EditorState.active_file_uri,
                    theme="vs-dark",
                    options=default_monaco_options,
                    on_change=lambda content: EditorState.update_tab_content(active_tab.id, content),
                    completion_response=EditorState.completion_response,
                    diagnostics_response=EditorState.diagnostics_response,
                    on_diagnostics_request=EditorState.handle_diagnostics_request,
                    hover_info=EditorState.hover_info,
                    workspace_version=EditorState.workspace_version,
                    python_path=EditorState.python_path,
                    definition_response=EditorState.definition_response,
                    on_definition_request=EditorState.handle_definition_request,
                    declaration_response=EditorState.declaration_response,
                    signature_help_response=EditorState.signature_help_response,
                    reference_response=EditorState.reference_response,
                    rename_response=EditorState.rename_response,
                    prepare_rename_response=EditorState.prepare_rename_response,
                    on_completion_request=EditorState.handle_completion_request,
                    on_hover_request=EditorState.handle_hover_request,
                    on_declaration_request=EditorState.handle_declaration_request,
                    on_signature_help_request=EditorState.handle_signature_help_request,
                    on_reference_request=EditorState.handle_reference_request,
                    on_prepare_rename_request=EditorState.handle_prepare_rename_request,
                    on_rename_request=EditorState.handle_rename_request,
                ),
            ),
            class_name="flex-1",
        ),
    )


def editor_area() -> rx.Component:
    """Build the editor area component, which includes the editor tabs and the editor content."""
    return rx.el.div(
        rx.cond(EditorState.tabs.length() > 0, editor_tabs()),  # type: ignore[attr-defined]
        editor_content(),
        class_name="flex flex-col h-full bg-pycodium-editor-bg",
    )
