# =============================================================================
# api.router — Master API router
# =============================================================================
# Aggregates all endpoint routers.
# Prefix /api/v1 is applied in main.py — do NOT add it here.
# =============================================================================

from fastapi import APIRouter

from api.endpoints.auth import router as auth_router
from api.endpoints.complaints import router as complaints_router
from api.endpoints.pipeline import router as pipeline_router
from api.endpoints.health import router as health_router
from api.endpoints.speech import router as speech_router
from api.endpoints.triage import router as triage_router
from api.endpoints.duplicate import router as duplicate_router
from api.endpoints.notifications import router as notifications_router
from api.endpoints.timeline import router as timeline_router
from api.v1.incidents import router as incidents_router
from api.endpoints.dashboard import router as dashboard_router

api_router = APIRouter()

api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(complaints_router, prefix="/complaints", tags=["complaints"])
api_router.include_router(pipeline_router, prefix="/pipeline", tags=["pipeline"])
api_router.include_router(health_router, prefix="/health", tags=["health"])
api_router.include_router(speech_router, prefix="/speech", tags=["speech"])
api_router.include_router(triage_router, prefix="/triage", tags=["triage"])
api_router.include_router(duplicate_router, prefix="/duplicate", tags=["duplicate"])
api_router.include_router(notifications_router, prefix="/notifications", tags=["notifications"])
api_router.include_router(timeline_router, prefix="/timeline", tags=["timeline"])
api_router.include_router(incidents_router, prefix="/incidents", tags=["incidents"])
api_router.include_router(dashboard_router, prefix="/dashboard", tags=["dashboard"])
