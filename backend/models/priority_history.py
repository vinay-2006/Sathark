# =============================================================================
# models.priority_history — Priority recalculation audit trail
# =============================================================================
# Source: Prioritization-Agent/Sathark/backend/modules/incidents/priority_history.py
# Import changed: core.database.Base → models.base.Base
# ORM model, Pydantic schemas, and service functions all in one file
# (matching the original Priority-Agent's single-file design).
# =============================================================================

import uuid
from datetime import datetime, timezone
from typing import Optional, Sequence
from sqlalchemy import Column, String, Float, DateTime, JSON, select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from models.base import Base


class PriorityHistory(Base):
    """
    SQLAlchemy ORM model for storing every priority recalculation history.
    """
    __tablename__ = "priority_history"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    incident_id = Column(String(36), nullable=False, index=True)
    old_score = Column(Float, nullable=True)
    new_score = Column(Float, nullable=False)
    old_priority = Column(String(50), nullable=True)
    new_priority = Column(String(50), nullable=False)
    factor_breakdown = Column(JSON, nullable=False)
    evidence_snapshot = Column(JSON, nullable=False)
    trigger = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))


class PriorityHistoryCreate(BaseModel):
    incident_id: str
    old_score: Optional[float] = None
    new_score: float
    old_priority: Optional[str] = None
    new_priority: str
    factor_breakdown: list[dict]
    evidence_snapshot: dict
    trigger: str


class PriorityHistoryResponse(BaseModel):
    id: str
    incident_id: str
    old_score: Optional[float] = None
    new_score: float
    old_priority: Optional[str] = None
    new_priority: str
    factor_breakdown: list[dict]
    evidence_snapshot: dict
    trigger: str
    created_at: datetime

    model_config = {"from_attributes": True}


async def save_history(db: AsyncSession, data: PriorityHistoryCreate) -> PriorityHistory:
    db_entry = PriorityHistory(
        incident_id=data.incident_id,
        old_score=data.old_score,
        new_score=data.new_score,
        old_priority=data.old_priority,
        new_priority=data.new_priority,
        factor_breakdown=data.factor_breakdown,
        evidence_snapshot=data.evidence_snapshot,
        trigger=data.trigger,
    )
    db.add(db_entry)
    await db.commit()
    await db.refresh(db_entry)
    return db_entry


async def get_history_by_incident(db: AsyncSession, incident_id: str) -> Sequence[PriorityHistory]:
    stmt = (
        select(PriorityHistory)
        .where(PriorityHistory.incident_id == incident_id)
        .order_by(PriorityHistory.created_at.asc())
    )
    result = await db.execute(stmt)
    return result.scalars().all()
