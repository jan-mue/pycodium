"""Models for tabs in the application."""

from __future__ import annotations

import asyncio  # noqa: TC003

from pydantic import BaseModel, Field


class Tab(BaseModel):
    """A class representing a generic tab."""

    id: str
    title: str


class EditorTab(Tab):
    """A class representing an editor tab."""

    class Config:
        """Pydantic configuration."""

        arbitrary_types_allowed = True

    language: str
    content: str
    encoding: str
    path: str
    on_not_active: asyncio.Event
    editing_locally: bool = False
    last_saved_content: str | None = Field(default=None, exclude=True, repr=False)
    is_special: bool = False
    special_component: str | None = None
