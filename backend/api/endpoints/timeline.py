# =============================================================================
# api.endpoints.timeline — Timeline / audit-trail endpoints
# =============================================================================
# Timeline events are system-generated; these endpoints are read-only.
#
# Endpoints:
#   GET /timeline/                    — list all events (admin only)
#   GET /timeline/{complaint_id}      — events for a specific complaint
# =============================================================================

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from models.user import User, UserRole
from schemas.common import APIResponse, ok
from schemas.timeline import TimelineEventResponse, TimelineListResponse
from services.complaint_service import ComplaintService, get_complaint_service
from services.notification_service import NotificationService, get_notification_service
from services.timeline_service import TimelineService, get_timeline_service
from utils.dependencies import get_current_user, get_db, require_role

router = APIRouter()


# ---------------------------------------------------------------------------
# Dependency wiring
# ---------------------------------------------------------------------------

def _get_timeline_service(db: AsyncSession = Depends(get_db)) -> TimelineService:
    return get_timeline_service(db)


async def _get_notification_dep(db: AsyncSession = Depends(get_db)) -> NotificationService:
    return get_notification_service(db)


async def _get_timeline_dep(db: AsyncSession = Depends(get_db)) -> TimelineService:
    return get_timeline_service(db)


def _get_complaint_service(
    db: AsyncSession = Depends(get_db),
    notification_service: NotificationService = Depends(_get_notification_dep),
    timeline_service: TimelineService = Depends(_get_timeline_dep),
) -> ComplaintService:
    return get_complaint_service(db, notification_service, timeline_service)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get(
    "/",
    response_model=APIResponse[list[TimelineEventResponse]],
    status_code=status.HTTP_200_OK,
    summary="List all timeline events (Admin only)",
    description="Returns a paginated feed of all timeline events across all complaints.",
)
async def list_all_timeline_events(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    service: TimelineService = Depends(_get_timeline_service),
) -> APIResponse[list[TimelineEventResponse]]:
    """Retrieve all timeline events (admin only)."""
    events = await service.get_all(skip=skip, limit=limit)
    return ok(f"{len(events)} timeline event(s) retrieved.", events)


@router.get(
    "/{complaint_id}",
    response_model=APIResponse[TimelineListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get timeline for a complaint",
    description=(
        "Returns all chronologically ordered events for a specific complaint. "
        "Citizens may only view the timeline of their own complaints."
    ),
)
async def get_complaint_timeline(
    complaint_id: UUID,
    current_user: User = Depends(get_current_user),
    timeline_service: TimelineService = Depends(_get_timeline_service),
    complaint_service: ComplaintService = Depends(_get_complaint_service),
) -> APIResponse[TimelineListResponse]:
    """Retrieve the timeline for a specific complaint."""
    # Enforce ownership: reuse complaint service's get_by_id which applies RBAC.
    await complaint_service.get_by_id(
        complaint_id,
        requesting_user_id=current_user.id,
        requesting_user_role=current_user.role,
    )
    result = await timeline_service.get_for_complaint(complaint_id)
    return ok("Timeline retrieved.", result)
