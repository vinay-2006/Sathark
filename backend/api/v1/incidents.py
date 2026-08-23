# =============================================================================
# api.v1.incidents — Incident CRUD + Priority API endpoints
# =============================================================================
# Source: Prioritization-Agent/Sathark/backend/api/v1/incidents.py
# All imports adapted to Main's package paths.
# =============================================================================

from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from utils.dependencies import get_db
from core.responses import SuccessResponse
from utils.exceptions import SatharkError
from schemas.incident import (
    IncidentCreate,
    IncidentMergeRequest,
    IncidentStatusUpdateRequest,
    IncidentResponse,
    IncidentDetail,
)
from services.incident_service import IncidentService
from agents.priority.schemas import PriorityOutput
from agents.priority.constants import PriorityEngineConfig

router = APIRouter()

# Default API configuration
DEFAULT_API_PRIORITY_CONFIG = PriorityEngineConfig()

# Service instance
_incident_service = IncidentService()


@router.put("/{incident_id}", response_model=SuccessResponse[IncidentResponse])
async def api_update_incident_status(
    incident_id: UUID,
    payload: IncidentStatusUpdateRequest,
    db: AsyncSession = Depends(get_db),
):
    """Update incident status and propagate side effects to linked complaints and notifications."""
    try:
        res = await _incident_service.update_incident_status(
            db, incident_id, payload.status, payload.note
        )
        return SuccessResponse(data=res, message=f"Incident status updated to {payload.status}")
    except SatharkError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


class RecalculatePriorityRequest(BaseModel):
    incident_id: UUID
    trigger: str = "manual_recalculation"


@router.post("", response_model=SuccessResponse[IncidentResponse], status_code=status.HTTP_201_CREATED)
async def api_create_incident(
    data: IncidentCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new Incident from initial complaint and available evidence."""
    try:
        res = await _incident_service.create_incident(db, data, priority_config=DEFAULT_API_PRIORITY_CONFIG)
        return SuccessResponse(data=res, message="Incident created successfully")
    except SatharkError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.post("/merge", response_model=SuccessResponse[IncidentResponse])
async def api_merge_complaint(
    request: IncidentMergeRequest,
    db: AsyncSession = Depends(get_db),
):
    """Attach/merge a complaint to an existing incident and recalculate priority."""
    try:
        res = await _incident_service.merge_complaint(db, request, priority_config=DEFAULT_API_PRIORITY_CONFIG)
        return SuccessResponse(data=res, message="Complaint merged and priority updated")
    except SatharkError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.post("/priority", response_model=SuccessResponse[PriorityOutput])
async def api_recalculate_priority(
    payload: RecalculatePriorityRequest,
    db: AsyncSession = Depends(get_db),
):
    """Trigger priority recalculation for an incident."""
    try:
        p_output = await _incident_service.recalculate_incident_priority(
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
    res_list = await _incident_service.list_incidents(db)
    return SuccessResponse(data=res_list)


@router.get("/{incident_id}", response_model=SuccessResponse[IncidentDetail])
async def api_get_incident(
    incident_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get incident detail including timeline and priority history."""
    try:
        detail = await _incident_service.get_incident(db, incident_id)
        return SuccessResponse(data=detail)
    except SatharkError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
