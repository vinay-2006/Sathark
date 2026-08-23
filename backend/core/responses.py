# =============================================================================
# core.responses — Standardized API response envelopes
# =============================================================================
# Source: Prioritization-Agent/Sathark/backend/core/responses.py
# Moved as-is. Provides consistent JSON wrappers for all API endpoints.
# =============================================================================

from typing import Generic, TypeVar, Optional, Any
from pydantic import BaseModel

T = TypeVar("T")


class SuccessResponse(BaseModel, Generic[T]):
    success: bool = True
    data: T
    message: Optional[str] = None


class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    code: str
    detail: Optional[Any] = None


class PaginatedResponse(BaseModel, Generic[T]):
    success: bool = True
    data: list[T]
    total: int
    page: int
    size: int
