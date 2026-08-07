from fastapi import APIRouter
from api.v1.incidents import router as incidents_router, singular_router as incident_singular_router
from api.v1.complaints import router as complaints_router
from api.v1.pipeline import router as pipeline_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(incidents_router)
api_router.include_router(incident_singular_router)
api_router.include_router(complaints_router)
api_router.include_router(pipeline_router)
