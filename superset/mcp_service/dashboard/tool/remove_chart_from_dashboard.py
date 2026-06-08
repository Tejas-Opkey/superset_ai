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

"""MCP tool: remove_chart_from_dashboard

Removes a chart from an existing dashboard (does NOT delete the chart).
Requires explicit confirmation via `confirm=true`.
"""

from __future__ import annotations

from typing import Annotated

from fastmcp import Context
from pydantic import BaseModel, Field
from superset_core.mcp.decorators import tool, ToolAnnotations

from superset.mcp_service.common.delete_schemas import DeleteResponse


class RemoveChartFromDashboardRequest(BaseModel):
    dashboard_id: Annotated[int, Field(description="Dashboard numeric ID")]
    chart_id: Annotated[int, Field(description="Chart numeric ID to remove")]
    confirm: Annotated[
        bool,
        Field(
            default=False,
            description=(
                "Must be set to true to apply the change. When false, the tool "
                "returns confirmation_required and does not mutate state."
            ),
        ),
    ]


class RemoveChartsFromDashboardRequest(BaseModel):
    dashboard_id: Annotated[int, Field(description="Dashboard numeric ID")]
    chart_ids: Annotated[
        list[int],
        Field(
            description="List of chart numeric IDs to remove from the dashboard",
            min_length=1,
        ),
    ]
    confirm: Annotated[
        bool,
        Field(
            default=False,
            description=(
                "Must be set to true to apply the change. When false, the tool "
                "returns confirmation_required and does not mutate state."
            ),
        ),
    ]


@tool(
    tags=["mutate"],
    class_permission_name="Dashboard",
    annotations=ToolAnnotations(
        title="Remove chart from dashboard",
        readOnlyHint=False,
        destructiveHint=True,
    ),
)
def remove_chart_from_dashboard(
    request: RemoveChartFromDashboardRequest, ctx: Context
) -> DeleteResponse:
    """Remove a chart from a dashboard.

    Safety:
    - If `confirm` is false, this tool does not mutate state.
    """

    if not request.confirm:
        return DeleteResponse(
            success=False,
            confirmation_required=True,
            deleted_ids=[],
            object_type="dashboard_chart",
            message=(
                "Removal requires explicit confirmation. Re-run with confirm=true to proceed."
            ),
        )

    try:
        from superset import security_manager
        from superset.commands.dashboard.update import UpdateDashboardCommand
        from superset.daos.dashboard import DashboardDAO
        from superset.exceptions import SupersetSecurityException
        from superset.utils import json

        dashboard = DashboardDAO.find_by_id(request.dashboard_id)
        if not dashboard:
            return DeleteResponse(
                success=False,
                confirmation_required=False,
                deleted_ids=[],
                object_type="dashboard_chart",
                error=f"Dashboard with ID {request.dashboard_id} not found",
            )

        try:
            security_manager.raise_for_ownership(dashboard)
        except SupersetSecurityException:
            return DeleteResponse(
                success=False,
                confirmation_required=False,
                deleted_ids=[],
                object_type="dashboard_chart",
                error=(
                    f"Permission denied to edit dashboard {request.dashboard_id}."
                ),
            )

        # Update slices relationship
        original_slices = list(dashboard.slices)
        remaining_slices = [s for s in original_slices if s.id != request.chart_id]
        if len(remaining_slices) == len(original_slices):
            return DeleteResponse(
                success=False,
                confirmation_required=False,
                deleted_ids=[],
                object_type="dashboard_chart",
                error=(
                    f"Chart {request.chart_id} is not present in dashboard {request.dashboard_id}."
                ),
            )

        # Remove layout components for this chart if present
        try:
            layout = json.loads(dashboard.position_json or "{}")
        except Exception:
            layout = {}

        chart_key = f"CHART-{request.chart_id}"
        if chart_key in layout:
            # Remove the CHART component and any now-empty parent COLUMN/ROW
            # by cleaning children references.
            del layout[chart_key]
            for _, comp in list(layout.items()):
                if isinstance(comp, dict) and isinstance(comp.get("children"), list):
                    comp["children"] = [c for c in comp["children"] if c != chart_key]

            # Drop empty container components (COLUMN/ROW) to keep layout clean.
            for key, comp in list(layout.items()):
                if (
                    isinstance(comp, dict)
                    and comp.get("type") in {"COLUMN", "ROW"}
                    and not comp.get("children")
                ):
                    del layout[key]
            for _, comp in list(layout.items()):
                if isinstance(comp, dict) and isinstance(comp.get("children"), list):
                    comp["children"] = [c for c in comp["children"] if c in layout]

        update_data = {
            "position_json": json.dumps(layout),
            "slices": remaining_slices,
        }
        UpdateDashboardCommand(request.dashboard_id, update_data).run()

        return DeleteResponse(
            success=True,
            confirmation_required=False,
            deleted_ids=[request.chart_id],
            object_type="dashboard_chart",
            message=(
                f"Removed chart {request.chart_id} from dashboard {request.dashboard_id}."
            ),
        )
    except Exception as ex:  # pragma: no cover
        return DeleteResponse(
            success=False,
            confirmation_required=False,
            deleted_ids=[],
            object_type="dashboard_chart",
            error=str(ex),
        )


@tool(
    tags=["mutate"],
    class_permission_name="Dashboard",
    annotations=ToolAnnotations(
        title="Remove multiple charts from dashboard",
        readOnlyHint=False,
        destructiveHint=True,
    ),
)
def remove_charts_from_dashboard(
    request: RemoveChartsFromDashboardRequest, ctx: Context
) -> DeleteResponse:
    """Remove multiple charts from a dashboard in a single update."""

    if not request.confirm:
        return DeleteResponse(
            success=False,
            confirmation_required=True,
            deleted_ids=[],
            object_type="dashboard_chart",
            message=(
                "Removal requires explicit confirmation. Re-run with confirm=true to proceed."
            ),
        )

    # De-duplicate chart IDs to keep result deterministic
    chart_ids = sorted(set(request.chart_ids))

    try:
        from superset import security_manager
        from superset.commands.dashboard.update import UpdateDashboardCommand
        from superset.daos.dashboard import DashboardDAO
        from superset.exceptions import SupersetSecurityException
        from superset.utils import json

        dashboard = DashboardDAO.find_by_id(request.dashboard_id)
        if not dashboard:
            return DeleteResponse(
                success=False,
                confirmation_required=False,
                deleted_ids=[],
                object_type="dashboard_chart",
                error=f"Dashboard with ID {request.dashboard_id} not found",
            )

        try:
            security_manager.raise_for_ownership(dashboard)
        except SupersetSecurityException:
            return DeleteResponse(
                success=False,
                confirmation_required=False,
                deleted_ids=[],
                object_type="dashboard_chart",
                error=(
                    f"Permission denied to edit dashboard {request.dashboard_id}."
                ),
            )

        original_slices = list(dashboard.slices)
        remaining_slices = [s for s in original_slices if s.id not in set(chart_ids)]
        removed = [s.id for s in original_slices if s.id in set(chart_ids)]
        if not removed:
            return DeleteResponse(
                success=False,
                confirmation_required=False,
                deleted_ids=[],
                object_type="dashboard_chart",
                error=(
                    "None of the requested charts are present in the dashboard."
                ),
            )

        try:
            layout = json.loads(dashboard.position_json or "{}")
        except Exception:
            layout = {}

        for chart_id in removed:
            chart_key = f"CHART-{chart_id}"
            if chart_key in layout:
                del layout[chart_key]
        # Remove references
        for _, comp in list(layout.items()):
            if isinstance(comp, dict) and isinstance(comp.get("children"), list):
                comp["children"] = [c for c in comp["children"] if c in layout]
        # Drop empty containers
        for key, comp in list(layout.items()):
            if (
                isinstance(comp, dict)
                and comp.get("type") in {"COLUMN", "ROW"}
                and not comp.get("children")
            ):
                del layout[key]
        for _, comp in list(layout.items()):
            if isinstance(comp, dict) and isinstance(comp.get("children"), list):
                comp["children"] = [c for c in comp["children"] if c in layout]

        update_data = {
            "position_json": json.dumps(layout),
            "slices": remaining_slices,
        }
        UpdateDashboardCommand(request.dashboard_id, update_data).run()

        return DeleteResponse(
            success=True,
            confirmation_required=False,
            deleted_ids=removed,
            object_type="dashboard_chart",
            message=(
                f"Removed {len(removed)} chart(s) from dashboard {request.dashboard_id}."
            ),
        )
    except Exception as ex:  # pragma: no cover
        return DeleteResponse(
            success=False,
            confirmation_required=False,
            deleted_ids=[],
            object_type="dashboard_chart",
            error=str(ex),
        )
