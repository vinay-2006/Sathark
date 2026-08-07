from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from core.database import get_db
from core.responses import SuccessResponse
from core.exceptions import SatharkError
from modules.incidents.schemas import (
    IncidentCreate,
    IncidentMergeRequest,
    IncidentResponse,
    IncidentDetail,
)
from modules.incidents.service import (
    create_incident,
    merge_complaint,
    get_incident,
    list_incidents,
    recalculate_incident_priority,
)
from agents.priority.schemas import PriorityOutput
from agents.priority.constants import PriorityEngineConfig

router = APIRouter(prefix="/incidents", tags=["incidents"])
singular_router = APIRouter(prefix="", tags=["incidents"])

# Default API configuration — unconfigured by default so business rules/weights must be explicitly supplied.
# Does not invent factor weights or numeric scales not defined in PRD.
DEFAULT_API_PRIORITY_CONFIG = PriorityEngineConfig()


class RecalculatePriorityRequest(BaseModel):
    incident_id: UUID
    trigger: str = "manual_recalculation"


@router.post("", response_model=SuccessResponse[IncidentResponse], status_code=status.HTTP_201_CREATED)
@singular_router.post("/incident", response_model=SuccessResponse[IncidentResponse], status_code=status.HTTP_201_CREATED, include_in_schema=False)
async def api_create_incident(
    data: IncidentCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new Incident from initial complaint and available evidence."""
    try:
        res = await create_incident(db, data, priority_config=DEFAULT_API_PRIORITY_CONFIG)
        return SuccessResponse(data=res, message="Incident created successfully")
    except SatharkError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.post("/merge", response_model=SuccessResponse[IncidentResponse])
@singular_router.post("/incident/merge", response_model=SuccessResponse[IncidentResponse], include_in_schema=False)
async def api_merge_complaint(
    request: IncidentMergeRequest,
    db: AsyncSession = Depends(get_db),
):
    """Attach/merge a complaint to an existing incident and recalculate priority."""
    try:
        res = await merge_complaint(db, request, priority_config=DEFAULT_API_PRIORITY_CONFIG)
        return SuccessResponse(data=res, message="Complaint merged and priority updated")
    except SatharkError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.post("/priority", response_model=SuccessResponse[PriorityOutput])
@singular_router.post("/priority", response_model=SuccessResponse[PriorityOutput], include_in_schema=False)
async def api_recalculate_priority(
    payload: RecalculatePriorityRequest,
    db: AsyncSession = Depends(get_db),
):
    """Trigger priority recalculation for an incident."""
    try:
        p_output = await recalculate_incident_priority(
            db, payload.incident_id, trigger=payload.trigger, priority_config=DEFAULT_API_PRIORITY_CONFIG
        )
        return SuccessResponse(data=p_output, message="Priority recalculated successfully")
    except SatharkError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.get("", response_model=SuccessResponse[list[IncidentResponse]])
async def api_list_incidents(
    db: AsyncSession = Depends(get_db),
):
    """List all incidents with dynamically calculated age_hours."""
    res_list = await list_incidents(db)
    return SuccessResponse(data=res_list)


@router.get("/{incident_id}", response_model=SuccessResponse[IncidentDetail])
@singular_router.get("/incident/{incident_id}", response_model=SuccessResponse[IncidentDetail], include_in_schema=False)
async def api_get_incident(
    incident_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get incident detail including timeline and priority history."""
    try:
        detail = await get_incident(db, incident_id)
        return SuccessResponse(data=detail)
    except SatharkError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
