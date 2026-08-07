# =============================================================================
# agents.duplicate.exceptions — Duplicate Detection domain exceptions
# =============================================================================

from __future__ import annotations

from utils.exceptions import SatharkError


class DuplicateDetectionError(SatharkError):
    """Base exception for all Duplicate Detection Agent errors."""

    def __init__(self, detail: str = "Duplicate detection failed.", status_code: int = 500):
        super().__init__(message=detail, status_code=status_code)
        self.detail = detail


class InvalidCoordinatesError(DuplicateDetectionError):
    """Raised when latitude/longitude values are out of valid range."""

    def __init__(self, latitude: float, longitude: float):
        super().__init__(
            detail=f"Invalid coordinates: lat={latitude}, lng={longitude}. "
                   f"Latitude must be [-90, 90], longitude [-180, 180].",
            status_code=400,
        )


class InvalidCategoryError(DuplicateDetectionError):
    """Raised when the complaint category is empty or invalid."""

    def __init__(self, category: str):
        super().__init__(
            detail=f"Invalid category: '{category}'.",
            status_code=400,
        )


class EmbeddingFailedError(DuplicateDetectionError):
    """Raised when the EmbeddingService fails to generate an embedding."""

    def __init__(self, detail: str = ""):
        super().__init__(
            detail=f"Embedding generation failed during duplicate detection. {detail}".strip(),
            status_code=502,
        )


class RepositoryError(DuplicateDetectionError):
    """Raised when a database query in the duplicate repository fails."""

    def __init__(self, detail: str = ""):
        super().__init__(
            detail=f"Duplicate detection repository error. {detail}".strip(),
            status_code=500,
        )
