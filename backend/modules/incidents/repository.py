from typing import Sequence, Optional, Any
from uuid import UUID
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from modules.incidents.models import Incident
from modules.incidents.schemas import IncidentCreate


async def create(db: AsyncSession, data: IncidentCreate) -> Incident:
    complaint_list = [data.initial_complaint_id] if data.initial_complaint_id else []
    evidence_dict = data.evidence_data or {}

    db_incident = Incident(
        title=data.title,
        description=data.description,
        category=data.category,
        location_lat=data.location_lat,
        location_lng=data.location_lng,
        address=data.address,
        ward=data.ward,
        complaint_count=len(complaint_list) if complaint_list else 1,
        complaint_ids=complaint_list,
        evidence_data=evidence_dict,
    )
    db.add(db_incident)
    await db.commit()
    await db.refresh(db_incident)
    return db_incident


async def get_by_id(db: AsyncSession, incident_id: UUID) -> Optional[Incident]:
    stmt = select(Incident).where(Incident.id == str(incident_id))
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def list_all(db: AsyncSession) -> Sequence[Incident]:
    stmt = select(Incident).order_by(Incident.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()


async def attach_complaint(
    db: AsyncSession,
    incident: Incident,
    complaint_id: str,
    new_evidence: Optional[dict[str, Any]] = None,
) -> Incident:
    """
    Attach a complaint to an incident without deleting original complaint.
    Updates complaint_ids, increments complaint_count, and merges new evidence.
    """
    current_ids = list(incident.complaint_ids or [])
    if complaint_id not in current_ids:
        current_ids.append(complaint_id)

    incident.complaint_ids = current_ids
    incident.complaint_count = len(current_ids)

    if new_evidence:
        merged_evidence = dict(incident.evidence_data or {})
        for k, v in new_evidence.items():
            if v is not None:
                merged_evidence[k] = v
        incident.evidence_data = merged_evidence

    incident.updated_at = datetime.now(timezone.utc)
    db.add(incident)
    await db.commit()
    await db.refresh(incident)
    return incident


async def update_priority(
    db: AsyncSession,
    incident: Incident,
    score: float,
    level: str,
) -> Incident:
    incident.priority_score = score
    incident.priority_level = level
    incident.updated_at = datetime.now(timezone.utc)
    db.add(incident)
    await db.commit()
    await db.refresh(incident)
    return incident
