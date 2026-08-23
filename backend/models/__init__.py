# =============================================================================
# models — SQLAlchemy ORM models package
# =============================================================================
# Re-exports for convenient imports.
#
# IMPORTANT: All models must be imported here so that SQLAlchemy's mapper
# registry is populated before ``Base.metadata.create_all()`` is called
# in the application lifespan.
# =============================================================================

from models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from models.complaint import Complaint
from models.notification import Notification, NotificationType
from models.timeline import TimelineEvent
from models.user import User, UserRole
from models.incident import Incident
from models.incident_timeline import IncidentTimeline
from models.priority_history import PriorityHistory

__all__ = [
    # Base
    "Base",
    "TimestampMixin",
    "UUIDPrimaryKeyMixin",
    # Domain models
    "User",
    "UserRole",
    "Complaint",
    "Notification",
    "NotificationType",
    "TimelineEvent",
    "Incident",
    "IncidentTimeline",
    "PriorityHistory",
]

