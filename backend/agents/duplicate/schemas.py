# =============================================================================
# agents.duplicate.schemas — Pydantic models for Duplicate Detection I/O
# =============================================================================
# Defines the public API contract for POST /duplicate.
# =============================================================================

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class DuplicateCheckRequest(BaseModel):
    """
    Request body for ``POST /duplicate``.

    Example::

        {
            "description": "Huge pothole near CBIT Main Gate.",
            "category": "Road",
            "latitude": 17.392,
            "longitude": 78.319
        }
    """

    description: str = Field(
        ...,
        min_length=1,
        max_length=10_000,
        description="Complaint text to check for duplicates.",
    )
    category: str = Field(
        ...,
        min_length=1,
        max_length=64,
        description="Complaint category (Road, Garbage, Water, etc.).",
    )
    latitude: float = Field(
        ...,
        ge=-90.0,
        le=90.0,
        description="WGS-84 latitude of the complaint location.",
    )
    longitude: float = Field(
        ...,
        ge=-180.0,
        le=180.0,
        description="WGS-84 longitude of the complaint location.",
    )

    @field_validator("category")
    @classmethod
    def normalize_category(cls, v: str) -> str:
        """Strip and title-case the category for consistent matching."""
        return v.strip().title()


class DuplicateCheckResponse(BaseModel):
    """
    Response body for ``POST /duplicate``.

    Duplicate found::

        {
            "incident_exists": true,
            "incident_id": "INC-102",
            "similarity": 0.91,
            "distance_meters": 18.2
        }

    No duplicate::

        {
            "incident_exists": false,
            "incident_id": null,
            "similarity": 0.73,
            "distance_meters": null
        }
    """

    incident_exists: bool = Field(
        ...,
        description="True if the complaint matches an existing incident.",
    )
    incident_id: str | None = Field(
        None,
        description="Human-readable incident code (e.g. INC-102) if duplicate, else null.",
    )
    similarity: float | None = Field(
        None,
        description="Cosine similarity score of the best match (0.0–1.0). "
                    "Null if no candidates were found.",
    )
    distance_meters: float | None = Field(
        None,
        description="Distance in metres to the best matching incident. "
                    "Null if no duplicate.",
    )


class CandidateIncident(BaseModel):
    """
    Internal model representing a single candidate incident from the repository.

    Not part of the public API — used between repository → service.
    """

    incident_id: str = Field(..., description="UUID of the incident.")
    incident_code: str = Field(..., description="Human-readable code (INC-xxx).")
    category: str = Field(..., description="Incident category.")
    distance_meters: float = Field(..., description="Haversine distance in metres.")
    cosine_distance: float = Field(
        ...,
        description="pgvector cosine distance (0 = identical, 2 = opposite). "
                    "Converted to similarity = 1 - cosine_distance.",
    )

    @property
    def similarity(self) -> float:
        """Convert pgvector cosine distance to similarity score (0.0–1.0)."""
        return max(0.0, 1.0 - self.cosine_distance)
