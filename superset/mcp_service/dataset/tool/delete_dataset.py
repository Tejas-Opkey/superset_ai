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

"""MCP tool: delete_dataset

Deletes a dataset (physical or virtual) by numeric ID or UUID.
Requires explicit confirmation via `confirm=true`.
"""

from __future__ import annotations

from fastmcp import Context
from superset_core.mcp.decorators import tool, ToolAnnotations

from superset.mcp_service.common.delete_schemas import (
    DeleteByIdentifierRequest,
    DeleteResponse,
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
        title="Delete dataset",
        readOnlyHint=False,
        destructiveHint=True,
    ),
)
def delete_dataset(request: DeleteByIdentifierRequest, ctx: Context) -> DeleteResponse:
    """Delete a dataset by ID/UUID.

    Safety:
    - If `confirm` is false, the tool does not delete and returns confirmation_required.
    """

    if not request.confirm:
        return DeleteResponse(
            success=False,
            confirmation_required=True,
            deleted_ids=[],
            object_type="dataset",
            message=(
                "Deletion requires explicit confirmation. Re-run with confirm=true to delete."
            ),
        )

    dataset_id = _resolve_dataset_id(request.identifier)
    if dataset_id is None:
        return DeleteResponse(
            success=False,
            confirmation_required=False,
            deleted_ids=[],
            object_type="dataset",
            error=f"Dataset '{request.identifier}' not found (or not accessible).",
        )

    try:
        from superset.commands.dataset.delete import DeleteDatasetCommand

        DeleteDatasetCommand([dataset_id]).run()
        return DeleteResponse(
            success=True,
            confirmation_required=False,
            deleted_ids=[dataset_id],
            object_type="dataset",
            message=f"Deleted dataset {dataset_id}.",
        )
    except Exception as ex:  # pragma: no cover
        return DeleteResponse(
            success=False,
            confirmation_required=False,
            deleted_ids=[],
            object_type="dataset",
            error=str(ex),
        )
