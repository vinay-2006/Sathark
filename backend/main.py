# =============================================================================
# SATHARK AI Pipeline — Application Entry Point
# =============================================================================
# Creates and configures the FastAPI application instance.
#
# Run with:
#   uvicorn main:app --reload
# =============================================================================

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from loguru import logger
from pathlib import Path

from api.router import api_router
from config import Settings, get_settings, setup_logging
from utils.exceptions import SatharkError, sathark_error_handler, unhandled_exception_handler


# ---------------------------------------------------------------------------
# Lifespan — startup / shutdown hooks
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan context manager.

    Startup:
        - Initialise logging
        - Create all database tables (idempotent — safe on every boot)
        - Serve static uploads directory

    Shutdown:
        - Dispose database engine connection pool
    """
    settings = get_settings()
    setup_logging(settings)
    logger.info(
        "Starting {name} v{version} [{env}]",
        name=settings.app_name,
        version=settings.app_version,
        env=settings.app_env,
    )

    # -- Database initialisation --------------------------------------------
    # Import models to ensure all ORM classes are registered in Base.metadata
    # before create_all is called.  This is idempotent — existing tables are
    # not dropped or modified.
    from models import Base  # noqa: F401 — triggers registration of all models
    from utils.database import engine, dispose_engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables verified / created.")

    # -- Ensure upload directories exist ------------------------------------
    from utils.storage import AUDIO_DIR, IMAGES_DIR
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    logger.info("Upload directories ready at {}", IMAGES_DIR.parent)

    yield  # ← Application is running

    # -- Shutdown ------------------------------------------------------------
    logger.info("Shutting down {name}…", name=settings.app_name)
    await dispose_engine()


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------
def create_app() -> FastAPI:
    """Build and return the fully configured FastAPI application."""
    settings: Settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Backend API for the SATHARK AI Citizen Complaint Pipeline. "
            "Orchestrates Authentication, Complaint Management, Speech Intake, "
            "NLP Analysis, Duplicate Detection, and Triage agents."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        debug=settings.app_debug,
        lifespan=lifespan,
    )

    # -- CORS ---------------------------------------------------------------
    # TODO: Restrict origins in production.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # -- Exception handlers -------------------------------------------------
    app.add_exception_handler(SatharkError, sathark_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, unhandled_exception_handler)

    # -- Routers ------------------------------------------------------------
    app.include_router(api_router, prefix="/api/v1")

    # -- Static files (uploaded media) --------------------------------------
    uploads_dir = Path(__file__).resolve().parent / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")

    return app


# ---------------------------------------------------------------------------
# Module-level instance — ``uvicorn main:app``
# ---------------------------------------------------------------------------
app = create_app()
