# =============================================================================
# agents.embedding.bge_provider — BAAI/bge-m3 embedding provider
# =============================================================================
# Uses sentence-transformers to load BAAI/bge-m3 once (singleton, lazy).
# All inference is run in a thread pool to keep the async loop unblocked.
#
# BGE-M3 output dimension: 1024
# =============================================================================

from __future__ import annotations

import asyncio
from functools import lru_cache

from loguru import logger

from agents.embedding.exceptions import InferenceError, ModelLoadError
from agents.embedding.provider import EmbeddingProvider

_BGE_DIMENSION = 1024


class BGEProvider(EmbeddingProvider):
    """
    BAAI/bge-m3 embedding provider via sentence-transformers.

    The model is loaded lazily on the first call to ``encode()`` and
    is kept in memory as a process-level singleton for the lifetime of
    the worker.  This avoids the ~2-3 second cold-start on every request.

    All CPU-bound inference is dispatched to the default thread pool via
    ``asyncio.get_event_loop().run_in_executor(None, ...)`` so the async
    event loop is never blocked.

    Usage::

        provider = BGEProvider(model_name="BAAI/bge-m3")
        vector = await provider.encode("Large pothole near CBIT Main Gate.")
    """

    def __init__(self, model_name: str = "BAAI/bge-m3") -> None:
        self._model_name = model_name
        self._model = None  # loaded lazily on first encode()
        logger.info(
            "[BGEProvider] Initialised — model={model} (not loaded yet)",
            model=self._model_name,
        )

    # -----------------------------------------------------------------------
    # EmbeddingProvider contract
    # -----------------------------------------------------------------------

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimension(self) -> int:
        return _BGE_DIMENSION

    async def encode(self, text: str) -> list[float]:
        """
        Embed ``text`` using BGE-M3.

        Loads the model on first call (lazy singleton).
        Runs CPU-bound inference in a thread pool executor.

        Returns:
            Embedding vector as list[float] of length 1024.

        Raises:
            ModelLoadError:  If the sentence-transformers model cannot load.
            InferenceError:  If encode() raises any exception.
        """
        model = await self._get_model()
        return await self._run_inference(model, text)

    async def health_check(self) -> bool:
        """Return True if the model can be loaded, False otherwise."""
        try:
            await self._get_model()
            return True
        except ModelLoadError:
            return False

    # -----------------------------------------------------------------------
    # Internal helpers
    # -----------------------------------------------------------------------

    async def _get_model(self):
        """
        Return the loaded SentenceTransformer model.
        Loads it in a thread pool on first call — subsequent calls are instant.
        """
        if self._model is not None:
            return self._model

        logger.info(
            "[BGEProvider] Loading model={model} (first call, may take a few seconds)",
            model=self._model_name,
        )

        loop = asyncio.get_event_loop()
        try:
            model = await loop.run_in_executor(None, self._load_model_sync)
        except Exception as exc:
            logger.error(
                "[BGEProvider] Model load failed — model={model}, err={err}",
                model=self._model_name,
                err=str(exc),
            )
            raise ModelLoadError(model_name=self._model_name, reason=str(exc)) from exc

        self._model = model
        logger.info(
            "[BGEProvider] Model loaded — model={model}, dimension={dim}",
            model=self._model_name,
            dim=_BGE_DIMENSION,
        )
        return self._model

    def _load_model_sync(self):
        """Synchronous model load — runs in thread pool."""
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore[import]
        except ImportError as exc:
            raise RuntimeError(
                "sentence-transformers is not installed. "
                "Run: pip install sentence-transformers"
            ) from exc

        return SentenceTransformer(self._model_name)

    async def _run_inference(self, model, text: str) -> list[float]:
        """Run model.encode() in a thread pool and return a float list."""
        loop = asyncio.get_event_loop()

        def _encode_sync() -> list[float]:
            embedding = model.encode(
                text,
                normalize_embeddings=True,  # L2-normalised for cosine compatibility
                show_progress_bar=False,
            )
            return embedding.tolist()

        try:
            vector = await loop.run_in_executor(None, _encode_sync)
        except Exception as exc:
            logger.error(
                "[BGEProvider] Inference failed — err={err}",
                err=str(exc),
            )
            raise InferenceError(detail=str(exc)) from exc

        logger.debug(
            "[BGEProvider] Encoded — chars={chars}, dim={dim}",
            chars=len(text),
            dim=len(vector),
        )
        return vector
