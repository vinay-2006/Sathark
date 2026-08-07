# =============================================================================
# api.router — Top-level API router aggregation
# =============================================================================
# Collects all endpoint routers and mounts them under a common prefix.
# New endpoint modules should be registered here.
# =============================================================================

from fastapi import APIRouter

from api.endpoints import (
    auth,
    complaints,
    health,
    notifications,
    pipeline,
    speech,
    timeline,
    triage,
)

api_router = APIRouter()

# -- Health ----------------------------------------------------------------
api_router.include_router(
    health.router,
    tags=["Health"],
)

# -- Authentication --------------------------------------------------------
api_router.include_router(
    auth.router,
    prefix="/auth",
    tags=["Authentication"],
)

# -- Speech Processing -----------------------------------------------------
api_router.include_router(
    speech.router,
    prefix="/speech",
    tags=["Speech"],
)

# -- Complaints CRUD -------------------------------------------------------
api_router.include_router(
    complaints.router,
    prefix="/complaints",
    tags=["Complaints"],
)

# -- Notifications ---------------------------------------------------------
api_router.include_router(
    notifications.router,
    prefix="/notifications",
    tags=["Notifications"],
)

# -- Timeline / Audit Trail ------------------------------------------------
api_router.include_router(
    timeline.router,
    prefix="/timeline",
    tags=["Timeline"],
)

# -- Pipeline Trigger ------------------------------------------------------
api_router.include_router(
    pipeline.router,
    prefix="/pipeline",
    tags=["Pipeline"],
)

# -- Triage (NLP complaint understanding) ----------------------------------
api_router.include_router(
    triage.router,
    prefix="/triage",
    tags=["Triage"],
)
