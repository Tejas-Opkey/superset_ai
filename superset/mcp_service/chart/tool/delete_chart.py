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

"""MCP tool: delete_chart

Deletes a saved chart by numeric ID or UUID.
Requires explicit confirmation via `confirm=true`.
"""

from __future__ import annotations

from fastmcp import Context
from superset_core.mcp.decorators import tool, ToolAnnotations

from superset.mcp_service.common.delete_schemas import (
    DeleteByIdentifierRequest,
    DeleteResponse,
)


def _resolve_chart_id(identifier: int | str) -> int | None:
    """Resolve chart identifier (id or uuid) to numeric id."""

    from superset.daos.chart import ChartDAO

    if isinstance(identifier, int) or (
        isinstance(identifier, str) and identifier.isdigit()
    ):
        chart_id = int(identifier)
        chart = ChartDAO.find_by_id(chart_id)
        return chart.id if chart else None

    chart = ChartDAO.find_by_id(str(identifier), id_column="uuid")
    return chart.id if chart else None


@tool(
    tags=["mutate"],
    class_permission_name="Chart",
    annotations=ToolAnnotations(
        title="Delete chart",
        readOnlyHint=False,
        destructiveHint=True,
    ),
)
def delete_chart(request: DeleteByIdentifierRequest, ctx: Context) -> DeleteResponse:
    """Delete a chart by ID/UUID.

    Safety:
    - If `confirm` is false, the tool does not delete and returns confirmation_required.
    """

    if not request.confirm:
        return DeleteResponse(
            success=False,
            confirmation_required=True,
            deleted_ids=[],
            object_type="chart",
            message=(
                "Deletion requires explicit confirmation. Re-run with confirm=true to delete."
            ),
        )

    chart_id = _resolve_chart_id(request.identifier)
    if chart_id is None:
        return DeleteResponse(
            success=False,
            confirmation_required=False,
            deleted_ids=[],
            object_type="chart",
            error=f"Chart '{request.identifier}' not found (or not accessible).",
        )

    try:
        from superset.commands.chart.delete import DeleteChartCommand

        DeleteChartCommand([chart_id]).run()
        return DeleteResponse(
            success=True,
            confirmation_required=False,
            deleted_ids=[chart_id],
            object_type="chart",
            message=f"Deleted chart {chart_id}.",
        )
    except Exception as ex:  # pragma: no cover
        return DeleteResponse(
            success=False,
            confirmation_required=False,
            deleted_ids=[],
            object_type="chart",
            error=str(ex),
        )
