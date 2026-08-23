# =============================================================================
# api.endpoints.dashboard — Dashboard endpoint
# =============================================================================
# GET /dashboard → real aggregate data from DB
# =============================================================================

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from schemas.dashboard import DashboardSummary
from services.dashboard_service import DashboardService
from utils.dependencies import get_db

router = APIRouter()

_dashboard_service = DashboardService()


@router.get(
    "",
    response_model=DashboardSummary,
    summary="Get dashboard summary",
    description="Returns aggregate counts grouped by status, priority, and category from real DB queries.",
)
async def get_dashboard(
    db: AsyncSession = Depends(get_db),
) -> DashboardSummary:
    return await _dashboard_service.get_summary(db)
