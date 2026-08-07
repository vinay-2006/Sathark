# =============================================================================
# services.timeline_service — Timeline / audit-trail operations
# =============================================================================
# TimelineEvents are always logged by the system; they are never created,
# updated, or deleted through user-facing endpoints.
#
# Usage from other services:
#     await timeline_service.log_event(
#         complaint_id=complaint.id,
#         event="Complaint submitted by citizen.",
#         event_type="system",
#         performed_by=user_id,
#     )
# =============================================================================

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from loguru import logger
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.timeline import TimelineEvent
from schemas.timeline import TimelineEventResponse, TimelineListResponse
from utils.exceptions import SatharkError


class TimelineService:
    """
    Service responsible for complaint audit-trail persistence.

    Rows written here are immutable — no update or delete methods provided.
    """

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    # ------------------------------------------------------------------
    # Reads
    # ------------------------------------------------------------------

    async def get_for_complaint(self, complaint_id: UUID | str) -> TimelineListResponse:
        """
        Return all timeline events for a complaint, ordered chronologically.

        Args:
            complaint_id: The complaint UUID.

        Returns:
            ``TimelineListResponse`` with ordered events and total count.
        """
        import uuid
        cid = uuid.UUID(str(complaint_id)) if isinstance(complaint_id, str) else complaint_id

        count_result = await self._db.execute(
            select(func.count())
            .select_from(TimelineEvent)
            .where(TimelineEvent.complaint_id == cid)
        )
        total = count_result.scalar_one()

        rows_result = await self._db.execute(
            select(TimelineEvent)
            .where(TimelineEvent.complaint_id == cid)
            .order_by(TimelineEvent.timestamp.asc())
        )
        events = rows_result.scalars().all()

        return TimelineListResponse(
            complaint_id=cid,
            events=[TimelineEventResponse.model_validate(e) for e in events],
            total=total,
        )

    async def get_all(self, skip: int = 0, limit: int = 100) -> list[TimelineEventResponse]:
        """
        Return a paginated slice of all timeline events (admin only).

        Results are ordered by timestamp descending (newest first).
        """
        result = await self._db.execute(
            select(TimelineEvent)
            .order_by(TimelineEvent.timestamp.desc())
            .offset(skip)
            .limit(limit)
        )
        events = result.scalars().all()
        return [TimelineEventResponse.model_validate(e) for e in events]

    # ------------------------------------------------------------------
    # Writes
    # ------------------------------------------------------------------

    async def log_event(
        self,
        *,
        complaint_id: UUID | str,
        event: str,
        event_type: str = "system",
        performed_by: UUID | str | None = None,
    ) -> TimelineEvent:
        """
        Append an audit event to a complaint's timeline.

        This is a fire-and-log operation: always succeeds unless the DB is
        unavailable.  Do not raise on failure in non-critical paths — catch
        and log instead.

        Args:
            complaint_id:  The complaint this event belongs to.
            event:         Human-readable description of what happened.
            event_type:    Category: system | status_change | file_upload |
                           assignment | resolution.
            performed_by:  UUID of the acting user; None for system events.

        Returns:
            The persisted ``TimelineEvent`` ORM object.
        """
        import uuid
        cid = uuid.UUID(str(complaint_id)) if isinstance(complaint_id, str) else complaint_id
        pby = uuid.UUID(str(performed_by)) if performed_by else None

        row = TimelineEvent(
            complaint_id=cid,
            event=event,
            event_type=event_type,
            performed_by=pby,
            timestamp=datetime.now(timezone.utc),
        )
        self._db.add(row)
        await self._db.commit()
        await self._db.refresh(row)
        logger.debug(
            "Timeline event logged complaint_id={} type={} event={}",
            complaint_id,
            event_type,
            event,
        )
        return row


# ---------------------------------------------------------------------------
# Dependency provider
# ---------------------------------------------------------------------------

def get_timeline_service(db: AsyncSession) -> TimelineService:
    """Return a TimelineService bound to the current DB session."""
    return TimelineService(db)
