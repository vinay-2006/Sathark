import uuid
from typing import Sequence, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from modules.complaints import repository
from modules.complaints.models import Complaint
from modules.complaints.schemas import ComplaintCreate, ComplaintResponse, ComplaintUpdateStatus
from modules.complaints.exceptions import ComplaintNotFoundError
from modules.complaints.constants import ComplaintStatus


async def create_complaint(db: AsyncSession, data: ComplaintCreate) -> ComplaintResponse:
    complaint = await repository.create(db, data)
    return ComplaintResponse.model_validate(complaint)


async def get_complaint(db: AsyncSession, complaint_id: uuid.UUID) -> ComplaintResponse:
    complaint = await repository.get_by_id(db, complaint_id)
    if not complaint:
        raise ComplaintNotFoundError(str(complaint_id))
    return ComplaintResponse.model_validate(complaint)


async def list_complaints(db: AsyncSession) -> list[ComplaintResponse]:
    complaints = await repository.list_all(db)
    return [ComplaintResponse.model_validate(c) for c in complaints]


async def update_complaint_status(
    db: AsyncSession,
    complaint_id: uuid.UUID,
    status_update: ComplaintUpdateStatus,
) -> ComplaintResponse:
    complaint = await repository.get_by_id(db, complaint_id)
    if not complaint:
        raise ComplaintNotFoundError(str(complaint_id))
    updated = await repository.update_status(db, complaint, status_update.status)
    return ComplaintResponse.model_validate(updated)


async def link_complaint_to_incident(
    db: AsyncSession,
    complaint_id: uuid.UUID,
    incident_id: uuid.UUID,
) -> ComplaintResponse:
    complaint = await repository.get_by_id(db, complaint_id)
    if not complaint:
        raise ComplaintNotFoundError(str(complaint_id))
    updated = await repository.attach_incident(db, complaint, incident_id)
    return ComplaintResponse.model_validate(updated)
