from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.responses import SuccessResponse
from core.exceptions import SatharkError
from modules.complaints.schemas import (
    ComplaintCreate,
    ComplaintResponse,
    ComplaintUpdateStatus,
)
from modules.complaints.service import (
    create_complaint,
    get_complaint,
    list_complaints,
    update_complaint_status,
)

router = APIRouter(prefix="/complaints", tags=["complaints"])


@router.post("", response_model=SuccessResponse[ComplaintResponse], status_code=status.HTTP_201_CREATED)
async def api_create_complaint(
    data: ComplaintCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new citizen complaint."""
    try:
        res = await create_complaint(db, data)
        return SuccessResponse(data=res, message="Complaint created successfully")
    except SatharkError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.get("", response_model=SuccessResponse[list[ComplaintResponse]])
async def api_list_complaints(
    db: AsyncSession = Depends(get_db),
):
    """List all citizen complaints."""
    res_list = await list_complaints(db)
    return SuccessResponse(data=res_list)


@router.get("/{complaint_id}", response_model=SuccessResponse[ComplaintResponse])
async def api_get_complaint(
    complaint_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get complaint details by ID."""
    try:
        res = await get_complaint(db, complaint_id)
        return SuccessResponse(data=res)
    except SatharkError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.patch("/{complaint_id}/status", response_model=SuccessResponse[ComplaintResponse])
async def api_update_complaint_status(
    complaint_id: UUID,
    status_update: ComplaintUpdateStatus,
    db: AsyncSession = Depends(get_db),
):
    """Update complaint status."""
    try:
        res = await update_complaint_status(db, complaint_id, status_update)
        return SuccessResponse(data=res, message="Complaint status updated")
    except SatharkError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
