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

"""MCP tool: rename_dataset

Renames a dataset (physical or virtual) by numeric ID or UUID.
Requires explicit confirmation via `confirm=true`.

Implementation notes:
- Uses Superset's UpdateDatasetCommand so the same validations and ownership checks
  apply as in the REST API/UI.
"""

from __future__ import annotations

from fastmcp import Context
from superset_core.mcp.decorators import ToolAnnotations, tool

from superset.mcp_service.common.rename_schemas import (
    RenameByIdentifierRequest,
    RenameResponse,
)


def _resolve_dataset_id(identifier: int | str) -> int | None:
    """Resolve dataset identifier (id or uuid) to numeric id."""

    from superset.daos.dataset import DatasetDAO

    if isinstance(identifier, int) or (
        isinstance(identifier, str) and identifier.isdigit()
    ):
        dataset_id = int(identifier)
        dataset = DatasetDAO.find_by_id(dataset_id)
        return dataset.id if dataset else None

    dataset = DatasetDAO.find_by_id(str(identifier), id_column="uuid")
    return dataset.id if dataset else None


@tool(
    tags=["mutate"],
    class_permission_name="Dataset",
    annotations=ToolAnnotations(
        title="Rename dataset",
        readOnlyHint=False,
        destructiveHint=False,
    ),
)
def rename_dataset(request: RenameByIdentifierRequest, ctx: Context) -> RenameResponse:
    """Rename a dataset by ID/UUID.

    Safety:
    - If `confirm` is false, the tool does not rename and returns confirmation_required.
    """

    if not request.confirm:
        return RenameResponse(
            success=False,
            confirmation_required=True,
            object_type="dataset",
            message=(
                "Rename requires explicit confirmation. Re-run with confirm=true to rename."
            ),
        )

    dataset_id = _resolve_dataset_id(request.identifier)
    if dataset_id is None:
        return RenameResponse(
            success=False,
            confirmation_required=False,
            object_type="dataset",
            error=f"Dataset '{request.identifier}' not found (or not accessible).",
        )

    try:
        from superset.commands.dataset.update import UpdateDatasetCommand
        from superset.daos.dataset import DatasetDAO

        dataset = DatasetDAO.find_by_id(dataset_id)
        old_name = getattr(dataset, "table_name", None) if dataset else None

        # Superset models store dataset name in `table_name`.
        UpdateDatasetCommand(dataset_id, {"table_name": request.new_name}).run()

        return RenameResponse(
            success=True,
            confirmation_required=False,
            object_type="dataset",
            object_id=dataset_id,
            old_name=old_name,
            new_name=request.new_name,
            message=f"Renamed dataset {dataset_id}.",
        )
    except Exception as ex:  # pragma: no cover
        return RenameResponse(
            success=False,
            confirmation_required=False,
            object_type="dataset",
            object_id=dataset_id,
            error=str(ex),
        )
