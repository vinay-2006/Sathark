# =============================================================================
# agents.duplicate.repository — Database operations for Duplicate Detection
# =============================================================================
# Pure data-access layer. No business logic, no decisions.
#
# Responsibilities:
#   1. find_nearby_incidents()  — ST_DWithin / Haversine location filter
#   2. find_similar_vectors()   — pgvector cosine distance search
#   3. get_incident()           — single incident lookup
#
# SQL strategy:
#   - Location filter:  Haversine formula via SQL (no PostGIS dependency)
#   - Vector search:    pgvector <=> operator (cosine distance)
#   - Both filters combined in a single query for efficiency
# =============================================================================

from __future__ import annotations

from typing import Any

from loguru import logger
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from agents.duplicate.constants import LOCATION_RADIUS_METERS, OPEN_STATUSES
from agents.duplicate.exceptions import RepositoryError
from agents.duplicate.schemas import CandidateIncident


class DuplicateRepository:
    """
    Async repository for duplicate detection database operations.

    All methods are pure data-access — no business decisions.
    The service layer is responsible for interpreting results.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_candidates(
        self,
        *,
        embedding: list[float],
        category: str,
        latitude: float,
        longitude: float,
        radius_meters: float = LOCATION_RADIUS_METERS,
        statuses: frozenset[str] = OPEN_STATUSES,
        limit: int = 5,
    ) -> list[CandidateIncident]:
        """
        Find open incidents that match ALL of:
            1. Same category
            2. Within ``radius_meters`` of (latitude, longitude)
            3. Ordered by vector cosine distance (ascending = most similar first)

        Location filtering uses the Haversine formula in SQL — no PostGIS required.
        Vector similarity uses pgvector's ``<=>`` cosine distance operator.

        Args:
            embedding:      Query embedding vector (3072-dim).
            category:       Complaint category to match.
            latitude:       Complaint latitude (WGS-84).
            longitude:      Complaint longitude (WGS-84).
            radius_meters:  Maximum Haversine distance in metres.
            statuses:       Set of eligible incident statuses.
            limit:          Maximum candidates to return.

        Returns:
            List of CandidateIncident, ordered by cosine distance (best first).

        Raises:
            RepositoryError: On any database failure.
        """
        # Build status placeholders
        status_list = list(statuses)

        sql = text("""
            SELECT
                i.id            AS incident_id,
                i.incident_code AS incident_code,
                i.category      AS category,
                -- Haversine distance in metres
                (
                    6371000 * 2 * ASIN(SQRT(
                        POWER(SIN(RADIANS(i.latitude - :lat) / 2), 2)
                        + COS(RADIANS(:lat))
                        * COS(RADIANS(i.latitude))
                        * POWER(SIN(RADIANS(i.longitude - :lng) / 2), 2)
                    ))
                ) AS distance_meters,
                -- pgvector cosine distance (0 = identical, 2 = opposite)
                (i.embedding <=> :embedding) AS cosine_distance
            FROM incidents i
            WHERE
                i.status = ANY(:statuses)
                AND LOWER(i.category) = LOWER(:category)
                AND (
                    6371000 * 2 * ASIN(SQRT(
                        POWER(SIN(RADIANS(i.latitude - :lat) / 2), 2)
                        + COS(RADIANS(:lat))
                        * COS(RADIANS(i.latitude))
                        * POWER(SIN(RADIANS(i.longitude - :lng) / 2), 2)
                    ))
                ) <= :radius
            ORDER BY cosine_distance ASC
            LIMIT :limit
        """)

        # Format embedding as pgvector literal: '[0.1,0.2,...]'
        vec_str = "[" + ",".join(str(v) for v in embedding) + "]"

        try:
            result = await self._session.execute(
                sql,
                {
                    "lat": latitude,
                    "lng": longitude,
                    "radius": radius_meters,
                    "category": category,
                    "statuses": status_list,
                    "embedding": vec_str,
                    "limit": limit,
                },
            )
            rows = result.fetchall()
        except Exception as exc:
            logger.error(
                "[DuplicateRepository] find_candidates failed: {err}",
                err=str(exc)[:120],
            )
            raise RepositoryError(detail=str(exc)) from exc

        candidates = []
        for row in rows:
            candidates.append(
                CandidateIncident(
                    incident_id=str(row.incident_id),
                    incident_code=row.incident_code,
                    category=row.category,
                    distance_meters=round(float(row.distance_meters), 2),
                    cosine_distance=float(row.cosine_distance),
                )
            )

        logger.debug(
            "[DuplicateRepository] Found {n} candidates within {r}m for category='{c}'",
            n=len(candidates),
            r=radius_meters,
            c=category,
        )
        return candidates

    async def get_incident(self, incident_id: str) -> dict[str, Any] | None:
        """
        Retrieve a single incident by UUID.

        Returns a dict with incident fields, or None if not found.

        Raises:
            RepositoryError: On database failure.
        """
        sql = text("""
            SELECT
                id, incident_code, category, description, status,
                latitude, longitude, complaint_count, created_at
            FROM incidents
            WHERE id = :id
        """)

        try:
            result = await self._session.execute(sql, {"id": incident_id})
            row = result.fetchone()
        except Exception as exc:
            logger.error(
                "[DuplicateRepository] get_incident failed: {err}",
                err=str(exc)[:120],
            )
            raise RepositoryError(detail=str(exc)) from exc

        if row is None:
            return None

        return {
            "id": str(row.id),
            "incident_code": row.incident_code,
            "category": row.category,
            "description": row.description,
            "status": row.status,
            "latitude": float(row.latitude),
            "longitude": float(row.longitude),
            "complaint_count": row.complaint_count,
            "created_at": str(row.created_at),
        }
