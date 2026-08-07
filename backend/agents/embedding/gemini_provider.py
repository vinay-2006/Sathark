# =============================================================================
# agents.embedding.gemini_provider — Google Gemini Embedding API provider
# =============================================================================
# SDK: google-genai 2.x (google.genai) — NOT the deprecated google.generativeai
# Model: gemini-embedding-001  |  Dimension: 3072
# Task type: RETRIEVAL_DOCUMENT
#
# Features (production-grade):
#   T3  In-process LRU cache (SHA256 on normalized text, 1024 entries default)
#   T4  Exponential backoff + ±20% jitter, selective retry (429/503 only)
#   T5  Input validation with domain exceptions before any API call
#   T6  encode_many() with bounded concurrency and partial-failure semantics
#   T10 No magic numbers, full typing, structured logging
# =============================================================================

from __future__ import annotations

import asyncio
import hashlib
import random
import re
import time
from collections import OrderedDict
from threading import Lock
from typing import Any

from loguru import logger

from agents.embedding.exceptions import (
    APIError,
    EmptyTextError,
    InvalidResponseError,
    TimeoutError,
)
from agents.embedding.provider import EmbeddingProvider
from agents.embedding.schemas import EmbeddingMetadata
from config.embedding import cfg


# ---------------------------------------------------------------------------
# Text normalization helpers (Task 3, Task 5)
# ---------------------------------------------------------------------------

_WS_PATTERN = re.compile(r"\s+")


def _normalize_text(text: str) -> str:
    """
    Normalize text before caching and embedding.

    Steps:
        1. Strip leading/trailing whitespace.
        2. Collapse internal runs of whitespace to a single space.
        3. Lowercase.

    This ensures "Large  Pothole\n" and "large pothole" share one cache entry.
    """
    return _WS_PATTERN.sub(" ", text.strip()).lower()


def _sha256(text: str) -> str:
    """Return the SHA-256 hex digest of a UTF-8 string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# LRU cache (Task 3)
# ---------------------------------------------------------------------------

class _LRUCache:
    """
    Thread-safe, fixed-capacity LRU cache backed by collections.OrderedDict.

    Keys are SHA-256 digests of normalized complaint text.
    Values are list[float] embedding vectors.
    """

    def __init__(self, capacity: int) -> None:
        self._capacity = max(1, capacity)
        self._data: OrderedDict[str, list[float]] = OrderedDict()
        self._lock = Lock()

    def get(self, key: str) -> list[float] | None:
        with self._lock:
            if key not in self._data:
                return None
            self._data.move_to_end(key)          # most-recently used
            return self._data[key]

    def put(self, key: str, value: list[float]) -> None:
        with self._lock:
            if key in self._data:
                self._data.move_to_end(key)
            self._data[key] = value
            if len(self._data) > self._capacity:
                self._data.popitem(last=False)   # evict least-recently used

    def __len__(self) -> int:
        with self._lock:
            return len(self._data)


# ---------------------------------------------------------------------------
# Retry helpers (Task 4)
# ---------------------------------------------------------------------------

def _jittered_delay(attempt: int, initial: float, maximum: float, jitter: float) -> float:
    """
    Return an exponential backoff delay with uniform jitter.

    Formula:
        base  = min(initial * 2^(attempt-1), maximum)
        delay = base * Uniform(1 - jitter, 1 + jitter)

    Args:
        attempt: 1-indexed retry number.
        initial: Base delay for first retry (seconds).
        maximum: Hard cap on the computed delay (seconds).
        jitter:  Fraction of base added/subtracted randomly (e.g. 0.20 = ±20%).
    """
    base  = min(initial * (2 ** (attempt - 1)), maximum)
    noise = random.uniform(-jitter, jitter)
    return max(0.0, base * (1 + noise))


def _is_retryable(exc: Exception) -> bool:
    """
    Return True only for transient Gemini API errors that warrant a retry.

    Retryable:   HTTP 429, 503, RESOURCE_EXHAUSTED keyword.
    Not retryable: HTTP 400, 401, 403, 404, TimeoutError, InvalidResponseError.
    """
    err_str = str(exc).lower()

    # Non-retryable codes take priority
    for code in cfg.NON_RETRYABLE_HTTP_CODES:
        if code in err_str:
            return False

    # Retryable codes / terms
    for code in cfg.RETRYABLE_HTTP_CODES:
        if code in err_str:
            return True
    for term in cfg.RETRYABLE_ERROR_TERMS:
        if term.lower() in err_str:
            return True

    return False


# ---------------------------------------------------------------------------
# GeminiProvider
# ---------------------------------------------------------------------------

class GeminiProvider(EmbeddingProvider):
    """
    Production-grade embedding provider backed by Google Gemini Embedding API
    (``gemini-embedding-001``) via the google-genai SDK (v2.x).

    Architecture
    ────────────
    encode(text)
      │
      ├─ validate_input()         — EmptyTextError / ValueError before API call
      ├─ normalize + SHA256       — canonical cache key
      ├─ LRU cache lookup         — return cached vector if hit
      │
      └─ API call loop (retries)
           │
           ├─ asyncio.to_thread(_embed_sync)   — no event-loop blocking
           ├─ asyncio.wait_for(timeout)        — per-call timeout
           ├─ jittered exponential backoff     — 429/503 only
           └─ _parse_response()               — SDK-version-agnostic

    Cache
    ─────
    Size: cfg.CACHE_SIZE (default 1024 entries).
    Key:  SHA-256(normalize(text)).
    Thread-safe OrderedDict LRU eviction.

    Retry
    ─────
    Max attempts: cfg.MAX_RETRIES + 1.
    Delay: jittered exponential (initial=1s, max=16s, jitter=±20%).
    Retried: 429, 503, RESOURCE_EXHAUSTED.
    Not retried: 400, 401, 403, 404, TimeoutError, InvalidResponseError.

    Concurrency (embed_many)
    ────────────────────────
    asyncio.Semaphore(cfg.BATCH_CONCURRENCY) bounds parallel Gemini calls.
    Partial failures: returns Exception for failing items, vector for successes.
    """

    def __init__(
        self,
        api_key: str,
        timeout: float | None = None,
        model: str | None = None,
        max_retries: int | None = None,
        cache_size: int | None = None,
    ) -> None:
        """
        Args:
            api_key:     Gemini API key. Must not be empty.
            timeout:     Per-call timeout in seconds. Defaults to cfg.API_TIMEOUT.
            model:       Model name. Defaults to cfg.EMBEDDING_MODEL.
            max_retries: Max retry count. Defaults to cfg.MAX_RETRIES.
            cache_size:  LRU cache capacity. Defaults to cfg.CACHE_SIZE.
        """
        if not api_key:
            raise ValueError("GEMINI_API_KEY must not be empty.")

        self._api_key     = api_key
        self._timeout     = timeout     if timeout     is not None else cfg.API_TIMEOUT
        self._model       = model       if model       is not None else cfg.EMBEDDING_MODEL
        self._max_retries = max_retries if max_retries is not None else cfg.MAX_RETRIES
        self._cache       = _LRUCache(cache_size if cache_size is not None else cfg.CACHE_SIZE)
        self._client      = None   # lazy init on first encode()
        self._client_lock = Lock()

        logger.info(
            "[GeminiProvider] Ready — model={m}, timeout={t}s, "
            "max_retries={r}, cache_size={c}",
            m=self._model,
            t=self._timeout,
            r=self._max_retries,
            c=cfg.CACHE_SIZE,
        )

    # -----------------------------------------------------------------------
    # EmbeddingProvider properties
    # -----------------------------------------------------------------------

    @property
    def model_name(self) -> str:
        return self._model

    @property
    def dimension(self) -> int:
        return cfg.EMBEDDING_DIMENSION

    @property
    def cache_size(self) -> int:
        return len(self._cache)

    # -----------------------------------------------------------------------
    # Task 5 — Input validation
    # -----------------------------------------------------------------------

    def _validate(self, text: str | None) -> str:
        """
        Validate and normalize raw input text.

        Returns the normalized text (whitespace collapsed, stripped, lowercased).

        Raises:
            EmptyTextError: text is None, empty, or whitespace-only.
            ValueError:     text exceeds cfg.MAX_TEXT_LENGTH.
        """
        if text is None or not isinstance(text, str):
            raise EmptyTextError()

        normalized = _normalize_text(text)

        if len(normalized) < cfg.MIN_TEXT_LENGTH:
            raise EmptyTextError()

        if len(text) > cfg.MAX_TEXT_LENGTH:
            raise ValueError(
                f"Input text too long: {len(text)} characters "
                f"(max {cfg.MAX_TEXT_LENGTH})."
            )

        return normalized

    # -----------------------------------------------------------------------
    # Task 3+4 — encode() with cache + retry
    # -----------------------------------------------------------------------

    async def encode(self, text: str) -> list[float]:
        """
        Embed a single text string.

        1. Validate and normalize input.
        2. Check LRU cache (SHA-256 key).
        3. If miss: call Gemini API with retry + jitter.
        4. Store result in cache and return.

        Returns:
            list[float] of length cfg.EMBEDDING_DIMENSION (3072).

        Raises:
            EmptyTextError:       Input is empty or whitespace-only.
            ValueError:           Input exceeds MAX_TEXT_LENGTH.
            TimeoutError:         API call timed out.
            APIError:             Non-retryable API failure.
            InvalidResponseError: API returned a malformed response.
        """
        normalized = self._validate(text)
        cache_key  = _sha256(normalized)

        # --- Cache lookup ---
        cached_vec = self._cache.get(cache_key)
        if cached_vec is not None:
            logger.debug(
                "[GeminiProvider] Cache HIT — key={k:.8}..., chars={c}",
                k=cache_key,
                c=len(text),
            )
            return cached_vec

        # --- API call with retry ---
        logger.debug(
            "[GeminiProvider] Cache MISS — calling API, chars={c}", c=len(text)
        )
        vector, _ = await self._encode_with_meta(normalized)

        self._cache.put(cache_key, vector)
        return vector

    async def encode_with_meta(self, text: str) -> tuple[list[float], EmbeddingMetadata]:
        """
        Embed a single text and return (vector, metadata).

        Metadata includes: latency_ms, cached flag, retry_count, model, dimension.
        """
        normalized = self._validate(text)
        cache_key  = _sha256(normalized)

        cached_vec = self._cache.get(cache_key)
        if cached_vec is not None:
            meta = EmbeddingMetadata.build(
                dimension=len(cached_vec),
                latency_ms=0.0,
                cached=True,
                retry_count=0,
                model=self._model,
            )
            return cached_vec, meta

        t0 = time.perf_counter()
        vector, retry_count = await self._encode_with_meta(normalized)
        latency_ms = (time.perf_counter() - t0) * 1000

        self._cache.put(cache_key, vector)

        meta = EmbeddingMetadata.build(
            dimension=len(vector),
            latency_ms=latency_ms,
            cached=False,
            retry_count=retry_count,
            model=self._model,
        )
        return vector, meta

    # -----------------------------------------------------------------------
    # Task 6 — encode_many() with bounded concurrency + partial failure
    # -----------------------------------------------------------------------

    async def encode_many(
        self, texts: list[str]
    ) -> list[list[float] | Exception]:
        """
        Embed a batch of texts concurrently with bounded API concurrency.

        Partial-failure semantics: each result is either:
            - list[float]  — success
            - Exception    — failure for that specific item

        Order is preserved.
        Failed items do NOT cause other items to fail.

        Concurrency is bounded by cfg.BATCH_CONCURRENCY (default 5) to avoid
        overwhelming the Gemini rate limit.

        Args:
            texts: Batch of complaint strings to embed.

        Returns:
            list of same length as ``texts``.
        """
        sem = asyncio.Semaphore(cfg.BATCH_CONCURRENCY)

        async def _embed_one(text: str, idx: int) -> list[float] | Exception:
            async with sem:
                try:
                    return await self.encode(text)
                except Exception as exc:
                    logger.warning(
                        "[GeminiProvider] batch item {i} failed: {e}",
                        i=idx,
                        e=str(exc)[:80],
                    )
                    return exc

        tasks   = [_embed_one(t, i) for i, t in enumerate(texts)]
        results = await asyncio.gather(*tasks, return_exceptions=False)

        successes = sum(1 for r in results if not isinstance(r, Exception))
        logger.info(
            "[GeminiProvider] encode_many done — total={tot}, ok={ok}, fail={fail}",
            tot=len(texts),
            ok=successes,
            fail=len(texts) - successes,
        )
        return list(results)

    async def health_check(self) -> bool:
        """Probe Gemini reachability with a minimal embedding call."""
        try:
            await self.encode("health check probe")
            return True
        except Exception:
            return False

    # -----------------------------------------------------------------------
    # Internal: API call with retry loop
    # -----------------------------------------------------------------------

    async def _encode_with_meta(self, normalized_text: str) -> tuple[list[float], int]:
        """
        Call the Gemini API with exponential-backoff retry.

        Returns:
            (vector, retry_count)

        The caller is responsible for cache storage.
        """
        last_exc: Exception | None = None
        retry_count = 0

        for attempt in range(self._max_retries + 1):
            if attempt > 0:
                delay = _jittered_delay(
                    attempt,
                    cfg.INITIAL_BACKOFF,
                    cfg.MAX_BACKOFF,
                    cfg.JITTER_FACTOR,
                )
                logger.warning(
                    "[GeminiProvider] Retry {a}/{r} — sleeping {d:.2f}s",
                    a=attempt,
                    r=self._max_retries,
                    d=delay,
                )
                await asyncio.sleep(delay)
                retry_count += 1

            try:
                vector = await asyncio.wait_for(
                    asyncio.to_thread(self._embed_sync, normalized_text),
                    timeout=self._timeout,
                )
                if attempt > 0:
                    logger.info(
                        "[GeminiProvider] Succeeded on attempt {a}", a=attempt + 1
                    )
                return vector, retry_count

            except asyncio.TimeoutError as exc:
                logger.error(
                    "[GeminiProvider] Timeout on attempt {a} ({t}s)",
                    a=attempt + 1,
                    t=self._timeout,
                )
                raise TimeoutError(timeout_s=self._timeout) from exc

            except (InvalidResponseError, EmptyTextError):
                raise  # never retry on bad data

            except APIError as exc:
                last_exc = exc
                if attempt >= self._max_retries or not _is_retryable(exc):
                    raise
                # transient — fall through to next iteration

            except Exception as exc:
                last_exc = exc
                wrapped = APIError(detail=str(exc))
                if attempt >= self._max_retries or not _is_retryable(wrapped):
                    raise APIError(detail=str(exc)) from exc
                # transient — fall through

        raise APIError(detail=str(last_exc)) from last_exc

    # -----------------------------------------------------------------------
    # Synchronous Gemini call (runs in thread pool)
    # -----------------------------------------------------------------------

    def _get_client(self) -> Any:
        """Return the cached google.genai client (thread-safe lazy init)."""
        if self._client is not None:
            return self._client
        with self._client_lock:
            if self._client is not None:   # double-checked locking
                return self._client
            try:
                from google import genai  # type: ignore[import]
            except ImportError as exc:
                raise APIError(
                    detail="google-genai is not installed. Run: pip install google-genai"
                ) from exc
            self._client = genai.Client(api_key=self._api_key)
            logger.debug("[GeminiProvider] google.genai Client created")
        return self._client

    def _embed_sync(self, text: str) -> list[float]:
        """
        Synchronous Gemini API call.

        Always invoked via asyncio.to_thread() to avoid blocking the event loop.

        Raises:
            APIError:             On SDK or network exceptions.
            InvalidResponseError: On malformed API response.
        """
        try:
            client = self._get_client()
            result = client.models.embed_content(
                model=self._model,
                contents=text,
                config={"task_type": cfg.EMBEDDING_TASK_TYPE},
            )
        except (APIError, InvalidResponseError):
            raise
        except Exception as exc:
            logger.error("[GeminiProvider] SDK error: {e}", e=str(exc)[:120])
            raise APIError(detail=str(exc)) from exc

        return self._parse_response(result)

    # -----------------------------------------------------------------------
    # Response parsing (SDK-version agnostic)
    # -----------------------------------------------------------------------

    def _parse_response(self, result: Any) -> list[float]:
        """
        Extract the embedding vector from a Gemini API response.

        Handles three response shapes:
            1. EmbedContentResponse.embeddings[0].values  (google.genai 2.x)
            2. dict["embedding"]                          (legacy format)
            3. object.embedding                           (old SDK attribute)

        Raises:
            InvalidResponseError: If no embedding can be extracted.
        """
        embedding: list | None = None

        if hasattr(result, "embeddings") and result.embeddings:
            first = result.embeddings[0]
            if hasattr(first, "values"):
                embedding = list(first.values)

        elif isinstance(result, dict):
            embedding = result.get("embedding")

        elif hasattr(result, "embedding"):
            embedding = result.embedding

        if embedding is None:
            raise InvalidResponseError(
                detail=f"No embedding found in response ({type(result).__name__})."
            )

        if not isinstance(embedding, (list, tuple)) or len(embedding) == 0:
            raise InvalidResponseError(
                detail=f"Embedding field is not a non-empty sequence "
                       f"({type(embedding).__name__})."
            )

        vector = [float(v) for v in embedding]

        expected = cfg.EMBEDDING_DIMENSION
        if len(vector) != expected:
            logger.warning(
                "[GeminiProvider] Unexpected dimension: expected={exp}, got={got}",
                exp=expected,
                got=len(vector),
            )

        return vector
