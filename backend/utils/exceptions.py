# =============================================================================
# utils.exceptions — Custom exception hierarchy & global handlers
# =============================================================================
# Defines application-specific exceptions and FastAPI exception handlers
# that return consistent JSON error responses.
#
# TODO: Register these handlers in main.py via ``app.add_exception_handler``.
# =============================================================================

from __future__ import annotations

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from loguru import logger


# ---------------------------------------------------------------------------
# Base exception
# ---------------------------------------------------------------------------
class SatharkError(Exception):
    """Base exception for all SATHARK domain errors."""

    def __init__(self, message: str = "An unexpected error occurred.", status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


# ---------------------------------------------------------------------------
# Domain exceptions
# ---------------------------------------------------------------------------
class ComplaintNotFoundError(SatharkError):
    """Raised when a complaint lookup yields no results."""

    def __init__(self, complaint_id: str):
        super().__init__(
            message=f"Complaint '{complaint_id}' not found.",
            status_code=404,
        )


class AgentProcessingError(SatharkError):
    """Raised when an AI agent fails to process a complaint."""

    def __init__(self, agent_name: str, detail: str = ""):
        super().__init__(
            message=f"Agent '{agent_name}' processing failed. {detail}".strip(),
            status_code=502,
        )


class DuplicateDetectedError(SatharkError):
    """Raised when a complaint is flagged as a duplicate."""

    def __init__(self, original_id: str):
        super().__init__(
            message=f"Duplicate of complaint '{original_id}'.",
            status_code=409,
        )


# ---------------------------------------------------------------------------
# Exception handlers (register in main.py)
# ---------------------------------------------------------------------------
async def sathark_error_handler(_request: Request, exc: SatharkError) -> JSONResponse:
    """Handle all SatharkError subclasses with a uniform JSON envelope."""
    logger.warning("Domain error: {msg}", msg=exc.message)
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message},
    )


async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Catch-all for unhandled exceptions — log full traceback."""
    logger.exception("Unhandled exception")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error."},
    )
