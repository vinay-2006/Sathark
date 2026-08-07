# =============================================================================
# api.endpoints.health — Health-check endpoint
# =============================================================================

from fastapi import APIRouter, Depends

from config.settings import Settings
from schemas.health import HealthCheck
from utils.dependencies import get_settings_dep

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthCheck,
    summary="Service health check",
    description="Returns the current status, version, and environment of the API.",
)
async def health_check(
    settings: Settings = Depends(get_settings_dep),
) -> HealthCheck:
    """Lightweight liveness probe — always returns 200 if the process is up."""
    return HealthCheck(
        status="ok",
        version=settings.app_version,
        environment=settings.app_env,
    )
