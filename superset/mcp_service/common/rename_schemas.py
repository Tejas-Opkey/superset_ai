"""Common schemas for rename/update MCP tools.

We require an explicit `confirm=true` flag for state-mutating operations that can
surprise users when triggered by an LLM.

Renames are less destructive than deletes, but they can still break saved links,
confuse users, and cause downstream impacts.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, Field


class RenameByIdentifierRequest(BaseModel):
    """Rename request that supports numeric IDs or UUIDs as an identifier."""

    identifier: Annotated[
        int | str,
        Field(
            description=(
                "Identifier to rename. Can be a numeric ID or a UUID string."
            )
        ),
    ]
    new_name: Annotated[
        str,
        Field(
            min_length=1,
            max_length=250,
            description="New name/title to set on the object.",
        ),
    ]
    confirm: Annotated[
        bool,
        Field(
            default=False,
            description=(
                "Must be set to true to perform the rename. When false, the tool "
                "returns a confirmation_required response and does not mutate state."
            ),
        ),
    ]


class RenameResponse(BaseModel):
    """Standard response for rename MCP tools."""

    success: bool = Field(
        default=False,
        description="Whether the rename operation completed successfully.",
    )
    confirmation_required: bool = Field(
        default=False,
        description=(
            "True when confirm=false and the server refused to perform the rename."
        ),
    )
    object_type: Literal["dataset", "dashboard"] = Field(
        description="Type of object affected by this rename operation."
    )
    object_id: int | None = Field(
        default=None,
        description="Numeric ID of the object that was renamed (when success=true).",
    )
    old_name: str | None = Field(
        default=None,
        description="Previous name/title (when available).",
    )
    new_name: str | None = Field(
        default=None,
        description="New name/title (when success=true).",
    )
    message: str | None = Field(None, description="Human-readable status message")
    error: str | None = Field(None, description="Error message, if operation failed")
