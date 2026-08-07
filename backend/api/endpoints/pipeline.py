# =============================================================================
# api.endpoints.pipeline — Pipeline trigger endpoint
# =============================================================================
# Allows callers to kick off the full AI agent pipeline for a given complaint.
#
# TODO:
#   - Add background-task support (return 202 + poll endpoint).
#   - Add webhook / callback URL option for async notification.
# =============================================================================

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends

from schemas.complaint import ComplaintResponse
from services.pipeline_service import PipelineService, get_pipeline_service

router = APIRouter()


@router.post(
    "/{complaint_id}/run",
    response_model=ComplaintResponse,
    summary="Run the AI pipeline on a complaint",
)
async def run_pipeline(
    complaint_id: UUID,
    pipeline: PipelineService = Depends(get_pipeline_service),
) -> ComplaintResponse:
    """
    Trigger the four-stage AI pipeline for the specified complaint.

    Stages: Speech → NLP → Duplicate Detection → Triage.

    TODO: Implement — delegate to ``pipeline.run(complaint_id)``.
    """
    return await pipeline.run(complaint_id)
