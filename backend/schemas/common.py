# =============================================================================
# schemas.common — Generic API response envelopes
# =============================================================================
# Every endpoint response is wrapped in one of these two schemas:
#
#   Success → APIResponse[T]  → {"success": true, "message": "…", "data": {…}}
#   Failure → APIErrorResponse → {"success": false, "message": "…", "errors": […]}
#
# Usage:
#     from schemas.common import APIResponse
#
#     @router.post("/", response_model=APIResponse[UserResponse])
#     async def create_user(…):
#         user = await service.create(payload)
#         return ok("User created.", user)
# =============================================================================

from __future__ import annotations

from typing import Generic, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class APIResponse(BaseModel, Generic[T]):
    """Successful API response envelope."""

    success: bool = True
    message: str
    data: Optional[T] = None

    model_config = {"from_attributes": True}


class APIErrorResponse(BaseModel):
    """Error API response envelope."""

    success: bool = False
    message: str
    errors: list[str] = []


# ---------------------------------------------------------------------------
# Convenience constructors (keep endpoint code terse)
# ---------------------------------------------------------------------------

def ok(message: str, data: T | None = None) -> APIResponse[T]:
    """Build a successful APIResponse."""
    return APIResponse(success=True, message=message, data=data)


def err(message: str, errors: list[str] | None = None) -> APIErrorResponse:
    """Build an error APIErrorResponse."""
    return APIErrorResponse(success=False, message=message, errors=errors or [])
