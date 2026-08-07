from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.responses import SuccessResponse
from core.exceptions import SatharkError
from pipeline.schemas import PipelineInput, PipelineOutput
from pipeline.orchestrator import PipelineOrchestrator
from api.v1.incidents import DEFAULT_API_PRIORITY_CONFIG

router = APIRouter(prefix="/pipeline", tags=["pipeline"])


@router.post("/run", response_model=SuccessResponse[PipelineOutput], status_code=status.HTTP_201_CREATED)
async def api_run_pipeline(
    payload: PipelineInput,
    db: AsyncSession = Depends(get_db),
):
    """
    Run pre-incident pipeline: Complaint Creation -> Triage -> Incident (Create/Merge) -> Priority Calculation -> Complaint Linking.
    """
    try:
        orchestrator = PipelineOrchestrator()
        cfg = payload.priority_config or DEFAULT_API_PRIORITY_CONFIG
        out = await orchestrator.run(db, payload, priority_config=cfg)
        return SuccessResponse(data=out, message="Pipeline executed successfully")
    except SatharkError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
