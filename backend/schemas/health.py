# =============================================================================
# schemas.health — Health-check response schema
# =============================================================================

from pydantic import BaseModel, Field


class HealthCheck(BaseModel):
    """Response model for the /health endpoint."""

    status: str = Field("ok", description="Service health status.")
    version: str = Field(..., description="Application version string.")
    environment: str = Field(..., description="Current deployment environment.")
