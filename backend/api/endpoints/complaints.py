# =============================================================================
# api.endpoints.complaints — Complaint CRUD endpoints (full implementation)
# =============================================================================
# Thin HTTP layer — all business logic delegated to ComplaintService.
#
# Endpoints:
#   POST   /complaints/              — create a complaint (citizen)
#   GET    /complaints/              — list complaints (role-filtered)
#   GET    /complaints/{id}          — get a single complaint
#   PUT    /complaints/{id}          — update a complaint
#   POST   /complaints/{id}/upload/image  — attach an image
#   POST   /complaints/{id}/upload/audio  — attach an audio recording
# =============================================================================

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from models.user import User, UserRole
from schemas.common import APIResponse, ok
from schemas.complaint import (
    ComplaintCreate,
    ComplaintListResponse,
    ComplaintResponse,
    ComplaintUpdate,
)
from services.complaint_service import ComplaintService, get_complaint_service
from services.notification_service import NotificationService, get_notification_service
from services.timeline_service import TimelineService, get_timeline_service
from utils.dependencies import get_current_user, get_db, require_role
from utils.storage import save_audio, save_image

router = APIRouter()


# ---------------------------------------------------------------------------
# Dependency wiring
# ---------------------------------------------------------------------------

async def _get_notification_dep(db: AsyncSession = Depends(get_db)) -> NotificationService:
    return get_notification_service(db)


async def _get_timeline_dep(db: AsyncSession = Depends(get_db)) -> TimelineService:
    return get_timeline_service(db)


def _get_service(
    db: AsyncSession = Depends(get_db),
    notification_service: NotificationService = Depends(_get_notification_dep),
    timeline_service: TimelineService = Depends(_get_timeline_dep),
) -> ComplaintService:
    return get_complaint_service(db, notification_service, timeline_service)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post(
    "/",
    response_model=APIResponse[ComplaintResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Submit a new complaint",
    description="Creates a complaint linked to the authenticated citizen.",
)
async def create_complaint(
    payload: ComplaintCreate,
    current_user: User = Depends(get_current_user),
    service: ComplaintService = Depends(_get_service),
) -> APIResponse[ComplaintResponse]:
    """Submit a new complaint. Requires authentication."""
    complaint = await service.create(payload, user_id=current_user.id)
    return ok("Complaint submitted successfully.", complaint)


@router.get(
    "/",
    response_model=APIResponse[ComplaintListResponse],
    status_code=status.HTTP_200_OK,
    summary="List complaints",
    description=(
        "Citizens see their own complaints only. "
        "Officers and Admins see all complaints. "
        "Supports optional `status` and `category` query filters."
    ),
)
async def list_complaints(
    skip: int = Query(0, ge=0, description="Pagination offset."),
    limit: int = Query(50, ge=1, le=200, description="Max records to return."),
    status_filter: str | None = Query(None, alias="status", description="Filter by status."),
    category_filter: str | None = Query(None, alias="category", description="Filter by category."),
    current_user: User = Depends(get_current_user),
    service: ComplaintService = Depends(_get_service),
) -> APIResponse[ComplaintListResponse]:
    """List complaints, role-filtered."""
    result = await service.list_all(
        requesting_user_id=current_user.id,
        requesting_user_role=current_user.role,
        skip=skip,
        limit=limit,
        status_filter=status_filter,
        category_filter=category_filter,
    )
    return ok("Complaints retrieved.", result)


@router.get(
    "/{complaint_id}",
    response_model=APIResponse[ComplaintResponse],
    status_code=status.HTTP_200_OK,
    summary="Get a complaint by ID",
    description="Citizens can only view their own complaints.",
)
async def get_complaint(
    complaint_id: UUID,
    current_user: User = Depends(get_current_user),
    service: ComplaintService = Depends(_get_service),
) -> APIResponse[ComplaintResponse]:
    """Retrieve a single complaint."""
    complaint = await service.get_by_id(
        complaint_id,
        requesting_user_id=current_user.id,
        requesting_user_role=current_user.role,
    )
    return ok("Complaint retrieved.", complaint)


@router.put(
    "/{complaint_id}",
    response_model=APIResponse[ComplaintResponse],
    status_code=status.HTTP_200_OK,
    summary="Update a complaint",
    description=(
        "Citizens can update their own complaints while status is SUBMITTED. "
        "Officers can update the complaint status. "
        "Admins have full update access."
    ),
)
async def update_complaint(
    complaint_id: UUID,
    payload: ComplaintUpdate,
    current_user: User = Depends(get_current_user),
    service: ComplaintService = Depends(_get_service),
) -> APIResponse[ComplaintResponse]:
    """Partially update a complaint."""
    complaint = await service.update(
        complaint_id,
        payload,
        requesting_user_id=current_user.id,
        requesting_user_role=current_user.role,
    )
    return ok("Complaint updated.", complaint)


@router.post(
    "/{complaint_id}/upload/image",
    response_model=APIResponse[ComplaintResponse],
    status_code=status.HTTP_200_OK,
    summary="Attach an image to a complaint",
    description=(
        "Uploads and attaches an image file (JPG, PNG, WebP) to the complaint. "
        "Replaces any previously attached image. Max size: 10 MB."
    ),
)
async def upload_complaint_image(
    complaint_id: UUID,
    file: UploadFile,
    current_user: User = Depends(get_current_user),
    service: ComplaintService = Depends(_get_service),
) -> APIResponse[ComplaintResponse]:
    """Upload an image to a complaint."""
    image_path = await save_image(file)
    complaint = await service.attach_image(
        complaint_id,
        image_path,
        requesting_user_id=current_user.id,
        requesting_user_role=current_user.role,
    )
    return ok("Image uploaded and attached to complaint.", complaint)


@router.post(
    "/{complaint_id}/upload/audio",
    response_model=APIResponse[ComplaintResponse],
    status_code=status.HTTP_200_OK,
    summary="Attach an audio recording to a complaint",
    description=(
        "Uploads and attaches an audio file (MP3, WAV, OGG, M4A) to the complaint. "
        "Replaces any previously attached audio. Max size: 25 MB."
    ),
)
async def upload_complaint_audio(
    complaint_id: UUID,
    file: UploadFile,
    current_user: User = Depends(get_current_user),
    service: ComplaintService = Depends(_get_service),
) -> APIResponse[ComplaintResponse]:
    """Upload an audio recording to a complaint."""
    audio_path = await save_audio(file)
    complaint = await service.attach_audio(
        complaint_id,
        audio_path,
        requesting_user_id=current_user.id,
        requesting_user_role=current_user.role,
    )
    return ok("Audio uploaded and attached to complaint.", complaint)
