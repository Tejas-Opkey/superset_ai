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

"""Unit tests for MCP destructive tools.

These tests focus on the safety guard: confirm must be true.
"""

from __future__ import annotations


def test_delete_dataset_requires_confirm() -> None:
    from superset.mcp_service.dataset.tool.delete_dataset import delete_dataset
    from superset.mcp_service.common.delete_schemas import DeleteByIdentifierRequest

    res = delete_dataset(DeleteByIdentifierRequest(identifier=1, confirm=False), ctx=None)  # type: ignore[arg-type]
    assert res.confirmation_required is True
    assert res.success is False


def test_delete_chart_requires_confirm() -> None:
    from superset.mcp_service.chart.tool.delete_chart import delete_chart
    from superset.mcp_service.common.delete_schemas import DeleteByIdentifierRequest

    res = delete_chart(DeleteByIdentifierRequest(identifier=1, confirm=False), ctx=None)  # type: ignore[arg-type]
    assert res.confirmation_required is True
    assert res.success is False


def test_delete_dashboard_requires_confirm() -> None:
    from superset.mcp_service.dashboard.tool.delete_dashboard import delete_dashboard
    from superset.mcp_service.common.delete_schemas import DeleteByIdentifierRequest

    res = delete_dashboard(
        DeleteByIdentifierRequest(identifier=1, confirm=False),
        ctx=None,  # type: ignore[arg-type]
    )
    assert res.confirmation_required is True
    assert res.success is False


def test_remove_charts_from_dashboard_requires_confirm() -> None:
    from superset.mcp_service.dashboard.tool.remove_chart_from_dashboard import (
        RemoveChartsFromDashboardRequest,
        remove_charts_from_dashboard,
    )

    res = remove_charts_from_dashboard(
        RemoveChartsFromDashboardRequest(
            dashboard_id=1,
            chart_ids=[1, 2],
            confirm=False,
        ),
        ctx=None,  # type: ignore[arg-type]
    )
    assert res.confirmation_required is True
    assert res.success is False


def test_rename_dataset_requires_confirm() -> None:
    from superset.mcp_service.common.rename_schemas import RenameByIdentifierRequest
    from superset.mcp_service.dataset.tool.rename_dataset import rename_dataset

    res = rename_dataset(
        RenameByIdentifierRequest(identifier=1, new_name="new_name", confirm=False),
        ctx=None,  # type: ignore[arg-type]
    )
    assert res.confirmation_required is True
    assert res.success is False


def test_rename_dashboard_requires_confirm() -> None:
    from superset.mcp_service.common.rename_schemas import RenameByIdentifierRequest
    from superset.mcp_service.dashboard.tool.rename_dashboard import rename_dashboard

    res = rename_dashboard(
        RenameByIdentifierRequest(identifier=1, new_name="new_title", confirm=False),
        ctx=None,  # type: ignore[arg-type]
    )
    assert res.confirmation_required is True
    assert res.success is False
