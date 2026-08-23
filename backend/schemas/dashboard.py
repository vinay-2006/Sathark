# =============================================================================
# schemas.dashboard — Dashboard response schemas
# =============================================================================

from __future__ import annotations

from pydantic import BaseModel, Field


class StatusCount(BaseModel):
    status: str
    count: int


class PriorityCount(BaseModel):
    priority_level: str
    count: int


class CategoryCount(BaseModel):
    category: str
    count: int


class DashboardSummary(BaseModel):
    """Aggregate dashboard data from real DB queries."""

    total_complaints: int = Field(0, description="Total complaint count")
    total_incidents: int = Field(0, description="Total incident count")
    complaints_by_status: list[StatusCount] = Field(default_factory=list)
    incidents_by_status: list[StatusCount] = Field(default_factory=list)
    incidents_by_priority: list[PriorityCount] = Field(default_factory=list)
    incidents_by_category: list[CategoryCount] = Field(default_factory=list)
    complaints_by_category: list[CategoryCount] = Field(default_factory=list)
