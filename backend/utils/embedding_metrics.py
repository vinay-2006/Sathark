# =============================================================================
# utils.embedding_metrics — Embedding Diagnostics & Observability
# =============================================================================
# Thread-safe, process-level metrics collector for the Embedding subsystem.
#
# Captures:
#   - per-call latency (for P50/P95/P99 computation)
#   - retry counts
#   - cache hit / miss rates
#   - API failure counts
#   - similarity scores and duplicate decisions
#
# Structured log events are emitted via loguru for every recorded metric,
# making them indexable in Loki, CloudWatch, or any JSON log aggregator.
#
# Future integration point:
#   - Export get_summary() dict to a /metrics FastAPI endpoint
#   - Feed into Prometheus via prometheus_client (not added yet)
# =============================================================================

from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from loguru import logger


# ---------------------------------------------------------------------------
# Per-call event (structured log + in-memory storage)
# ---------------------------------------------------------------------------

@dataclass
class EmbeddingEvent:
    """One recorded embedding call."""

    text_length: int
    latency_ms: float
    dimension: int
    cached: bool
    retry_count: int
    success: bool
    error_type: str | None = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class SimilarityEvent:
    """One recorded similarity / duplicate-decision event."""

    score: float
    is_duplicate: bool
    threshold: float
    complaint_id_a: str | None = None
    complaint_id_b: str | None = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


# ---------------------------------------------------------------------------
# Main metrics collector
# ---------------------------------------------------------------------------

class EmbeddingMetricsCollector:
    """
    Thread-safe, process-level metrics collector for the Embedding Agent.

    Usage::

        metrics = EmbeddingMetricsCollector()      # or use the global singleton

        metrics.record_call(
            text_length=len(text),
            latency_ms=elapsed * 1000,
            dimension=3072,
            cached=False,
            retry_count=0,
            success=True,
        )

        summary = metrics.get_summary()
    """

    def __init__(self) -> None:
        self._lock           = threading.Lock()
        self._events:       list[EmbeddingEvent]    = []
        self._sim_events:   list[SimilarityEvent]   = []
        self._total_calls   = 0
        self._total_failures = 0
        self._cache_hits    = 0
        self._cache_misses  = 0
        self._total_retries = 0

    # -----------------------------------------------------------------------
    # Recording
    # -----------------------------------------------------------------------

    def record_call(
        self,
        *,
        text_length: int,
        latency_ms: float,
        dimension: int,
        cached: bool,
        retry_count: int,
        success: bool,
        error_type: str | None = None,
    ) -> None:
        """Record a single embed() call."""
        event = EmbeddingEvent(
            text_length=text_length,
            latency_ms=latency_ms,
            dimension=dimension,
            cached=cached,
            retry_count=retry_count,
            success=success,
            error_type=error_type,
        )

        with self._lock:
            self._events.append(event)
            self._total_calls += 1
            if not success:
                self._total_failures += 1
            if cached:
                self._cache_hits += 1
            else:
                self._cache_misses += 1
            self._total_retries += retry_count

        logger.debug(
            "[EmbeddingMetrics] call — "
            "chars={chars}, latency={lat:.1f}ms, dim={dim}, "
            "cached={cached}, retries={ret}, ok={ok}{err}",
            chars=text_length,
            lat=latency_ms,
            dim=dimension,
            cached=cached,
            ret=retry_count,
            ok=success,
            err=f", error={error_type}" if error_type else "",
        )

    def record_api_failure(self, error_type: str, detail: str = "") -> None:
        """Explicitly log an API failure (call record_call separately)."""
        logger.warning(
            "[EmbeddingMetrics] API failure — type={t}, detail={d}",
            t=error_type,
            d=detail[:120],
        )

    def record_similarity(
        self,
        *,
        score: float,
        is_duplicate: bool,
        threshold: float,
        complaint_id_a: str | None = None,
        complaint_id_b: str | None = None,
    ) -> None:
        """Record a similarity comparison and its duplicate decision."""
        event = SimilarityEvent(
            score=score,
            is_duplicate=is_duplicate,
            threshold=threshold,
            complaint_id_a=complaint_id_a,
            complaint_id_b=complaint_id_b,
        )
        with self._lock:
            self._sim_events.append(event)

        logger.info(
            "[EmbeddingMetrics] similarity — score={s:.4f}, duplicate={dup}, "
            "threshold={thr}, cid_a={a}, cid_b={b}",
            s=score,
            dup=is_duplicate,
            thr=threshold,
            a=complaint_id_a or "—",
            b=complaint_id_b or "—",
        )

    # -----------------------------------------------------------------------
    # Aggregation helpers
    # -----------------------------------------------------------------------

    def _latencies(self) -> list[float]:
        with self._lock:
            return [e.latency_ms for e in self._events if e.success and not e.cached]

    def _percentile(self, data: list[float], p: float) -> float:
        if not data:
            return 0.0
        sorted_data = sorted(data)
        idx = (p / 100) * (len(sorted_data) - 1)
        lo, hi = int(idx), min(int(idx) + 1, len(sorted_data) - 1)
        return sorted_data[lo] + (sorted_data[hi] - sorted_data[lo]) * (idx - lo)

    # -----------------------------------------------------------------------
    # Summary
    # -----------------------------------------------------------------------

    def get_summary(self) -> dict[str, Any]:
        """
        Return a JSON-serialisable summary dict suitable for a /metrics endpoint
        or dashboard ingestion.
        """
        with self._lock:
            total   = self._total_calls
            hits    = self._cache_hits
            misses  = self._cache_misses
            failures = self._total_failures
            retries  = self._total_retries

        lats = self._latencies()

        avg_lat  = sum(lats) / len(lats) if lats else 0.0
        p50      = self._percentile(lats, 50)
        p95      = self._percentile(lats, 95)
        p99      = self._percentile(lats, 99)
        hit_rate = (hits / total * 100) if total > 0 else 0.0

        with self._lock:
            sim_scores = [e.score for e in self._sim_events]
            dup_count  = sum(1 for e in self._sim_events if e.is_duplicate)

        return {
            "total_calls":         total,
            "total_failures":      failures,
            "success_rate_pct":    round((1 - failures / total) * 100, 2) if total else 100.0,
            "total_retries":       retries,
            "cache": {
                "hits":            hits,
                "misses":          misses,
                "hit_rate_pct":    round(hit_rate, 2),
            },
            "latency_ms": {
                "avg":  round(avg_lat, 2),
                "p50":  round(p50, 2),
                "p95":  round(p95, 2),
                "p99":  round(p99, 2),
                "samples": len(lats),
            },
            "similarity": {
                "total_comparisons": len(sim_scores),
                "duplicates_found":  dup_count,
                "avg_score":         round(sum(sim_scores) / len(sim_scores), 4) if sim_scores else 0.0,
            },
        }

    def log_summary(self) -> None:
        """Emit the full summary as a single structured log line."""
        summary = self.get_summary()
        logger.info("[EmbeddingMetrics] summary — {s}", s=summary)

    def reset(self) -> None:
        """Reset all counters (useful between test runs)."""
        with self._lock:
            self._events.clear()
            self._sim_events.clear()
            self._total_calls    = 0
            self._total_failures = 0
            self._cache_hits     = 0
            self._cache_misses   = 0
            self._total_retries  = 0


# ---------------------------------------------------------------------------
# Process-level singleton — import and use directly
# ---------------------------------------------------------------------------
metrics = EmbeddingMetricsCollector()
