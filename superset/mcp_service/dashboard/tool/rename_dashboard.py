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

"""MCP tool: rename_dashboard

Renames a dashboard by numeric ID or UUID.
Requires explicit confirmation via `confirm=true`.

Implementation notes:
- Uses Superset's UpdateDashboardCommand so the same validations and ownership checks
  apply as in the REST API/UI.
"""

from __future__ import annotations

from fastmcp import Context
from superset_core.mcp.decorators import ToolAnnotations, tool

from superset.mcp_service.common.rename_schemas import (
    RenameByIdentifierRequest,
    RenameResponse,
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

    dashboard = DashboardDAO.find_by_id(str(identifier), id_column="uuid")
    return dashboard.id if dashboard else None


@tool(
    tags=["mutate"],
    class_permission_name="Dashboard",
    annotations=ToolAnnotations(
        title="Rename dashboard",
        readOnlyHint=False,
        destructiveHint=False,
    ),
)
def rename_dashboard(
    request: RenameByIdentifierRequest, ctx: Context
) -> RenameResponse:
    """Rename a dashboard by ID/UUID.

    Safety:
    - If `confirm` is false, the tool does not rename and returns confirmation_required.
    """

    if not request.confirm:
        return RenameResponse(
            success=False,
            confirmation_required=True,
            object_type="dashboard",
            message=(
                "Rename requires explicit confirmation. Re-run with confirm=true to rename."
            ),
        )

    dashboard_id = _resolve_dashboard_id(request.identifier)
    if dashboard_id is None:
        return RenameResponse(
            success=False,
            confirmation_required=False,
            object_type="dashboard",
            error=f"Dashboard '{request.identifier}' not found (or not accessible).",
        )

    try:
        from superset.commands.dashboard.update import UpdateDashboardCommand
        from superset.daos.dashboard import DashboardDAO

        dashboard = DashboardDAO.find_by_id(dashboard_id)
        old_title = getattr(dashboard, "dashboard_title", None) if dashboard else None

        UpdateDashboardCommand(dashboard_id, {"dashboard_title": request.new_name}).run()

        return RenameResponse(
            success=True,
            confirmation_required=False,
            object_type="dashboard",
            object_id=dashboard_id,
            old_name=old_title,
            new_name=request.new_name,
            message=f"Renamed dashboard {dashboard_id}.",
        )
    except Exception as ex:  # pragma: no cover
        return RenameResponse(
            success=False,
            confirmation_required=False,
            object_type="dashboard",
            object_id=dashboard_id,
            error=str(ex),
        )
