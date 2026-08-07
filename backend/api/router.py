# =============================================================================
# api.router — Top-level API router aggregation
# =============================================================================
# Collects all endpoint routers and mounts them under a common prefix.
# New endpoint modules should be registered here.
# =============================================================================

from fastapi import APIRouter

from api.endpoints import complaints, duplicate, health, pipeline, speech, triage

api_router = APIRouter()

# -- Health ----------------------------------------------------------------
api_router.include_router(
    health.router,
    tags=["Health"],
)

# -- Speech Processing -----------------------------------------------------
api_router.include_router(
    speech.router,
    prefix="/speech",
    tags=["Speech"],
)

# -- Complaints CRUD ------------------------------------------------------
api_router.include_router(
    complaints.router,
    prefix="/complaints",
    tags=["Complaints"],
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

# -- Duplicate Detection ---------------------------------------------------
api_router.include_router(
    duplicate.router,
    prefix="/duplicate",
    tags=["Duplicate Detection"],
)
