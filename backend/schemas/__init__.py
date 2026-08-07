# =============================================================================
# schemas — Pydantic request / response models package
# =============================================================================
# Re-exports for convenient imports:
#   from schemas import ComplaintCreate, UserResponse, LoginResponse, ...
# =============================================================================

# -- Common ------------------------------------------------------------------
from schemas.common import APIErrorResponse, APIResponse, err, ok

# -- Auth --------------------------------------------------------------------
from schemas.auth import LoginRequest, LoginResponse, RegisterRequest

# -- User --------------------------------------------------------------------
from schemas.user import UserResponse, UserUpdate

# -- Complaint ---------------------------------------------------------------
from schemas.complaint import (
    ComplaintCreate,
    ComplaintListResponse,
    ComplaintResponse,
    ComplaintStatus,
    ComplaintUpdate,
    InputModality,
)

# -- Health ------------------------------------------------------------------
from schemas.health import HealthCheck

# -- Notification ------------------------------------------------------------
from schemas.notification import (
    NotificationListResponse,
    NotificationMarkRead,
    NotificationResponse,
)

# -- Timeline ----------------------------------------------------------------
from schemas.timeline import TimelineEventResponse, TimelineListResponse

__all__ = [
    # Common
    "APIResponse",
    "APIErrorResponse",
    "ok",
    "err",
    # Auth
    "RegisterRequest",
    "LoginRequest",
    "LoginResponse",
    # User
    "UserResponse",
    "UserUpdate",
    # Complaint
    "ComplaintCreate",
    "ComplaintUpdate",
    "ComplaintResponse",
    "ComplaintListResponse",
    "ComplaintStatus",
    "InputModality",
    # Health
    "HealthCheck",
    # Notification
    "NotificationResponse",
    "NotificationMarkRead",
    "NotificationListResponse",
    # Timeline
    "TimelineEventResponse",
    "TimelineListResponse",
]
