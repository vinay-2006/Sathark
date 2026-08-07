from contextlib import asynccontextmanager
from fastapi import FastAPI
from api.router import api_router
from core.database import engine, Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create tables for minimal scaffolding/dev
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown logic if needed


def create_app() -> FastAPI:
    app = FastAPI(
        title="Sathark Backend",
        description="AI-Powered Civic Incident Intelligence Platform",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.include_router(api_router)
    return app


app = create_app()
