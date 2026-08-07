import uuid
from typing import Sequence, Optional
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from modules.complaints.models import Complaint
from modules.complaints.schemas import ComplaintCreate
from modules.complaints.constants import ComplaintStatus


def _generate_ref_number() -> str:
    """Generate reference number e.g. CMP-20260807-XXXX."""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    short_uuid = uuid.uuid4().hex[:4].upper()
    return f"CMP-{timestamp}-{short_uuid}"


async def create(db: AsyncSession, data: ComplaintCreate) -> Complaint:
    db_complaint = Complaint(
        reference_number=_generate_ref_number(),
        title=data.title,
        description=data.description,
        category=data.category,
        location_lat=data.location_lat,
        location_lng=data.location_lng,
        address=data.address,
        ward=data.ward,
        images=data.images or [],
        raw_evidence=data.raw_evidence or {},
        status=ComplaintStatus.NEW.value,
    )
    db.add(db_complaint)
    await db.commit()
    await db.refresh(db_complaint)
    return db_complaint


async def get_by_id(db: AsyncSession, complaint_id: uuid.UUID) -> Optional[Complaint]:
    stmt = select(Complaint).where(Complaint.id == str(complaint_id))
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def list_all(db: AsyncSession) -> Sequence[Complaint]:
    stmt = select(Complaint).order_by(Complaint.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()


async def update_status(db: AsyncSession, complaint: Complaint, new_status: ComplaintStatus) -> Complaint:
    complaint.status = new_status.value
    complaint.updated_at = datetime.now(timezone.utc)
    db.add(complaint)
    await db.commit()
    await db.refresh(complaint)
    return complaint


async def attach_incident(db: AsyncSession, complaint: Complaint, incident_id: uuid.UUID) -> Complaint:
    complaint.incident_id = str(incident_id)
    complaint.updated_at = datetime.now(timezone.utc)
    db.add(complaint)
    await db.commit()
    await db.refresh(complaint)
    return complaint
