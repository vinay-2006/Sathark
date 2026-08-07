# =============================================================================
# api.endpoints.complaints — Complaint CRUD endpoints
# =============================================================================
# Thin HTTP layer — delegates all business logic to ComplaintService.
#
# TODO:
#   - Implement POST   /complaints      → create
#   - Implement GET    /complaints       → list (with pagination)
#   - Implement GET    /complaints/{id}  → get by id
#   - Implement PATCH  /complaints/{id}  → update status
#   - Add file-upload support for voice / image modalities.
# =============================================================================

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status

from schemas.complaint import ComplaintCreate, ComplaintResponse
from services.complaint_service import ComplaintService, get_complaint_service

router = APIRouter()


@router.post(
    "/",
    response_model=ComplaintResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a new complaint",
)
async def create_complaint(
    payload: ComplaintCreate,
    service: ComplaintService = Depends(get_complaint_service),
) -> ComplaintResponse:
    """
    Accept a new complaint submission and persist it.

    TODO: Implement — delegate to ``service.create(payload)``.
    """
    return await service.create(payload)


@router.get(
    "/",
    response_model=list[ComplaintResponse],
    summary="List all complaints",
)
async def list_complaints(
    skip: int = 0,
    limit: int = 50,
    service: ComplaintService = Depends(get_complaint_service),
) -> list[ComplaintResponse]:
    """
    Return a paginated list of complaints.

    TODO: Implement — delegate to ``service.list_all(skip, limit)``.
    """
    return await service.list_all(skip=skip, limit=limit)


@router.get(
    "/{complaint_id}",
    response_model=ComplaintResponse,
    summary="Get a complaint by ID",
)
async def get_complaint(
    complaint_id: UUID,
    service: ComplaintService = Depends(get_complaint_service),
) -> ComplaintResponse:
    """
    Retrieve a single complaint by its UUID.

    TODO: Implement — delegate to ``service.get_by_id(complaint_id)``.
    """
    return await service.get_by_id(complaint_id)
