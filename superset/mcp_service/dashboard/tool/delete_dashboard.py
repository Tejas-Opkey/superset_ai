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

"""MCP tool: delete_dashboard

Deletes a dashboard by numeric ID.

Note: Superset dashboard delete commands operate on numeric IDs.
Requires explicit confirmation via `confirm=true`.
"""

from __future__ import annotations

from fastmcp import Context
from superset_core.mcp.decorators import tool, ToolAnnotations

from superset.mcp_service.common.delete_schemas import (
    DeleteByIdentifierRequest,
    DeleteResponse,
)


def _resolve_dashboard_id(identifier: int | str) -> int | None:
    """Resolve dashboard identifier (id or uuid) to numeric id."""

    from superset.daos.dashboard import DashboardDAO

    if isinstance(identifier, int) or (
        isinstance(identifier, str) and identifier.isdigit()
    ):
        dashboard_id = int(identifier)
        dashboard = DashboardDAO.find_by_id(dashboard_id)
        return dashboard.id if dashboard else None

    # UUID lookup when supported
    dashboard = DashboardDAO.find_by_id(str(identifier), id_column="uuid")
    return dashboard.id if dashboard else None


@tool(
    tags=["mutate"],
    class_permission_name="Dashboard",
    annotations=ToolAnnotations(
        title="Delete dashboard",
        readOnlyHint=False,
        destructiveHint=True,
    ),
)
def delete_dashboard(request: DeleteByIdentifierRequest, ctx: Context) -> DeleteResponse:
    """Delete a dashboard by ID/UUID.

    Safety:
    - If `confirm` is false, the tool does not delete and returns confirmation_required.
    """

    if not request.confirm:
        return DeleteResponse(
            success=False,
            confirmation_required=True,
            deleted_ids=[],
            object_type="dashboard",
            message=(
                "Deletion requires explicit confirmation. Re-run with confirm=true to delete."
            ),
        )

    dashboard_id = _resolve_dashboard_id(request.identifier)
    if dashboard_id is None:
        return DeleteResponse(
            success=False,
            confirmation_required=False,
            deleted_ids=[],
            object_type="dashboard",
            error=(
                f"Dashboard '{request.identifier}' not found (or not accessible)."
            ),
        )

    try:
        from superset.commands.dashboard.delete import DeleteDashboardCommand

        DeleteDashboardCommand([dashboard_id]).run()
        return DeleteResponse(
            success=True,
            confirmation_required=False,
            deleted_ids=[dashboard_id],
            object_type="dashboard",
            message=f"Deleted dashboard {dashboard_id}.",
        )
    except Exception as ex:  # pragma: no cover
        return DeleteResponse(
            success=False,
            confirmation_required=False,
            deleted_ids=[],
            object_type="dashboard",
            error=str(ex),
        )
