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

    def __init__(self, message: str = "An unexpected error occurred.", status_code: int = 500, code: str = "INTERNAL_ERROR"):
        self.message = message
        self.status_code = status_code
        self.code = code
        super().__init__(self.message)


class NotFoundError(SatharkError):
    """Base class for all 404 not-found errors."""

    def __init__(self, message: str = "Resource not found.", code: str = "NOT_FOUND"):
        super().__init__(message=message, status_code=404, code=code)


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


class UserNotFoundError(SatharkError):
    """Raised when a user lookup yields no results."""

    def __init__(self, identifier: str):
        super().__init__(
            message=f"User '{identifier}' not found.",
            status_code=404,
        )


class UserAlreadyExistsError(SatharkError):
    """Raised when registering an e-mail that already exists."""

    def __init__(self, email: str):
        super().__init__(
            message=f"A user with e-mail '{email}' already exists.",
            status_code=409,
        )


class AuthenticationError(SatharkError):
    """Raised when credentials are invalid or a token cannot be verified."""

    def __init__(self, detail: str = "Invalid credentials."):
        super().__init__(message=detail, status_code=401)


class AuthorizationError(SatharkError):
    """Raised when the authenticated user lacks permission for an action."""

    def __init__(self, detail: str = "Insufficient permissions."):
        super().__init__(message=detail, status_code=403)


class InvalidFileTypeError(SatharkError):
    """Raised when an uploaded file has an unsupported MIME type or extension."""

    def __init__(self, filename: str, allowed: list[str]):
        super().__init__(
            message=(
                f"File '{filename}' has an unsupported type. "
                f"Allowed: {', '.join(allowed)}."
            ),
            status_code=422,
        )


class FileSizeLimitError(SatharkError):
    """Raised when an uploaded file exceeds the permitted size limit."""

    def __init__(self, max_mb: int):
        super().__init__(
            message=f"File exceeds the maximum upload size of {max_mb} MB.",
            status_code=413,
        )


# ---------------------------------------------------------------------------
# Exception handlers (register in main.py)
# ---------------------------------------------------------------------------
async def sathark_error_handler(_request: Request, exc: SatharkError) -> JSONResponse:
    """Handle all SatharkError subclasses with a uniform JSON envelope."""
    logger.warning("Domain error: {msg}", msg=exc.message)
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.message,
            "errors": [exc.message],
        },
    )


async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Catch-all for unhandled exceptions — log full traceback."""
    logger.exception("Unhandled exception")
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": "Internal server error.",
            "errors": [str(exc)],
        },
    )
