# =============================================================================
# services.dashboard_service — Real DB queries for dashboard
# =============================================================================
# No mocks. Simply query COUNT(*) GROUP BY status / priority / category.
# =============================================================================

from __future__ import annotations

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.complaint import Complaint
from models.incident import Incident
from schemas.dashboard import (
    CategoryCount,
    DashboardSummary,
    PriorityCount,
    StatusCount,
)


class DashboardService:
    """Dashboard analytics powered by real database queries."""

    async def get_summary(self, db: AsyncSession) -> DashboardSummary:
        """Run all aggregate queries and return dashboard summary."""

        # --- Total counts ---
        total_complaints = await self._count(db, Complaint)
        total_incidents = await self._count(db, Incident)

        # --- Complaints by status ---
        complaints_by_status = await self._group_by(db, Complaint, "status")
        complaints_by_category = await self._group_by(db, Complaint, "category")

        # --- Incidents by status / priority / category ---
        incidents_by_status = await self._group_by(db, Incident, "status")
        incidents_by_priority = await self._group_by(db, Incident, "priority_level")
        incidents_by_category = await self._group_by(db, Incident, "category")

        return DashboardSummary(
            total_complaints=total_complaints,
            total_incidents=total_incidents,
            complaints_by_status=[StatusCount(status=k, count=v) for k, v in complaints_by_status.items()],
            incidents_by_status=[StatusCount(status=k, count=v) for k, v in incidents_by_status.items()],
            incidents_by_priority=[PriorityCount(priority_level=k, count=v) for k, v in incidents_by_priority.items()],
            incidents_by_category=[CategoryCount(category=k, count=v) for k, v in incidents_by_category.items()],
            complaints_by_category=[CategoryCount(category=k, count=v) for k, v in complaints_by_category.items()],
        )

    @staticmethod
    async def _count(db: AsyncSession, model) -> int:
        stmt = select(func.count()).select_from(model)
        result = await db.execute(stmt)
        return result.scalar() or 0

    @staticmethod
    async def _group_by(db: AsyncSession, model, column_name: str) -> dict[str, int]:
        col = getattr(model, column_name)
        stmt = (
            select(col, func.count())
            .where(col.isnot(None))
            .group_by(col)
            .order_by(func.count().desc())
        )
        result = await db.execute(stmt)
        return {str(row[0]): row[1] for row in result.all()}
