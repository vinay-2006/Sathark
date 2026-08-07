# =============================================================================
# agents.duplicate — Duplicate Detection Agent package
# =============================================================================

from agents.duplicate.agent import DuplicateAgent
from agents.duplicate.constants import (
    LOCATION_RADIUS_METERS,
    SIMILARITY_THRESHOLD,
)
from agents.duplicate.exceptions import (
    DuplicateDetectionError,
    EmbeddingFailedError,
    InvalidCategoryError,
    InvalidCoordinatesError,
    RepositoryError,
)
from agents.duplicate.repository import DuplicateRepository
from agents.duplicate.schemas import (
    CandidateIncident,
    DuplicateCheckRequest,
    DuplicateCheckResponse,
)
from agents.duplicate.service import DuplicateService

__all__ = [
    # Agent
    "DuplicateAgent",
    # Service + Repository
    "DuplicateService",
    "DuplicateRepository",
    # Schemas
    "DuplicateCheckRequest",
    "DuplicateCheckResponse",
    "CandidateIncident",
    # Constants
    "SIMILARITY_THRESHOLD",
    "LOCATION_RADIUS_METERS",
    # Exceptions
    "DuplicateDetectionError",
    "InvalidCoordinatesError",
    "InvalidCategoryError",
    "EmbeddingFailedError",
    "RepositoryError",
]
