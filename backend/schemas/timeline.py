# =============================================================================
# schemas.timeline — Timeline transport schemas
# =============================================================================

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


# ---------------------------------------------------------------------------
# Response
# ---------------------------------------------------------------------------
class TimelineEventResponse(BaseModel):
    """Public representation of a single timeline audit event."""

    id: UUID
    complaint_id: UUID
    event: str
    event_type: str
    performed_by: UUID | None = None
    timestamp: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------
class TimelineListResponse(BaseModel):
    """Ordered list of timeline events for a complaint."""

    complaint_id: UUID
    events: list[TimelineEventResponse]
    total: int
