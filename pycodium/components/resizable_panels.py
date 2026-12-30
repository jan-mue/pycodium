"""Custom component for resizable panels using react-resizable-panels.

Props are documented here: https://github.com/bvaughn/react-resizable-panels/tree/main/packages/react-resizable-panels
"""

from typing import Literal

import reflex as rx


class ResizablePanels(rx.Component):
    """Base class for ResizablePanels components."""

    library = "react-resizable-panels"


class Group(ResizablePanels):
    """Group component."""

    tag = "Group"

    # Group orientation
    orientation: rx.Var[Literal["horizontal", "vertical"]]

    on_layout_change: rx.EventHandler[lambda e0: [e0]]


class Panel(ResizablePanels):
    """Panel component."""

    tag = "Panel"

    # Whether the panel is collapsible
    collapsible: rx.Var[bool]

    # In v4 numeric sizes are pixels; use explicit percentage strings for relative sizes.
    collapsed_size: rx.Var[int | str]
    default_size: rx.Var[int | str]
    max_size: rx.Var[int | str]
    min_size: rx.Var[int | str]

    # Event handlers triggered when the panel is resized
    on_resize: rx.EventHandler[lambda e0: [e0]]


class Separator(ResizablePanels):
    """Separator component."""

    tag = "Separator"


group = Group.create
panel = Panel.create
handle = Separator.create
