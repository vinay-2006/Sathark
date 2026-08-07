# =============================================================================
# models — SQLAlchemy ORM models package
# =============================================================================
# Re-exports for convenient imports:
#   from models import Base, Complaint
# =============================================================================

from models.base import Base
from models.complaint import Complaint

__all__ = [
    "Base",
    "Complaint",
]
