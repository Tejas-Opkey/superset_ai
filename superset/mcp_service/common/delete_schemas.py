# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.

"""Common schemas for destructive MCP tools.

We require an explicit `confirm=true` flag for destructive operations.
This prevents accidental deletions by LLMs.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, Field


class DeleteByIdentifierRequest(BaseModel):
    """Delete request that supports numeric IDs or UUIDs as an identifier."""

    identifier: Annotated[
        int | str,
        Field(
            description=(
                "Identifier to delete. Can be a numeric ID or a UUID string."
            )
        ),
    ]
    confirm: Annotated[
        bool,
        Field(
            default=False,
            description=(
                "Must be set to true to perform the delete. When false, the tool "
                "returns a confirmation_required response and does not mutate state."
            ),
        ),
    ]


class DeleteResponse(BaseModel):
    """Standard response for destructive MCP tools."""

    success: bool = Field(
        default=False,
        description="Whether the delete operation completed successfully.",
    )
    confirmation_required: bool = Field(
        default=False,
        description=(
            "True when confirm=false and the server refused to perform a delete."
        ),
    )
    deleted_ids: list[int] = Field(
        default_factory=list,
        description="Numeric IDs deleted (when success=true).",
    )
    object_type: Literal["dataset", "chart", "dashboard", "dashboard_chart"] = Field(
        description="Type of object affected by this delete operation."
    )
    message: str | None = Field(None, description="Human-readable status message")
    error: str | None = Field(None, description="Error message, if operation failed")
