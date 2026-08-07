# =============================================================================
# agents.duplicate.constants — Duplicate Detection configuration constants
# =============================================================================
# All values read from config.embedding.cfg (env-var overridable).
# This module re-exports them under domain-specific names for clarity.
# =============================================================================

from __future__ import annotations

from config.embedding import cfg

# Cosine similarity threshold above which two complaints are duplicates
SIMILARITY_THRESHOLD: float = cfg.SIMILARITY_THRESHOLD  # 0.85

# Maximum distance (metres) for the location proximity filter
LOCATION_RADIUS_METERS: float = cfg.LOCATION_RADIUS_METERS  # 50.0

# Embedding dimension (for validation)
EMBEDDING_DIMENSION: int = cfg.EMBEDDING_DIMENSION  # 3072

# Open incident statuses eligible for duplicate matching
OPEN_STATUSES: frozenset[str] = frozenset({"open", "in_progress"})
