# =============================================================================
# services.speech_service — Reusable Speech Processing Service
# =============================================================================
# Thin orchestration layer that wires the GroqWhisperProvider into the
# SpeechAgent and exposes a clean async API for the endpoint layer.
#
# The endpoint only calls this service — all business logic lives here.
#
# Flow:
#   1. Validate uploaded audio file (format, size, non-empty).
#   2. Call Groq Whisper for transcription (original language).
#   3. If non-English, call Groq Whisper for English translation.
#   4. Return structured SpeechResponse.
# =============================================================================

from __future__ import annotations

import time
from typing import Optional

from loguru import logger

from agents.speech.groq_provider import GroqWhisperProvider
from config.settings import get_settings


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
_SUPPORTED_MIME_TYPES = {
    "audio/wav", "audio/wave", "audio/x-wav",
    "audio/mpeg", "audio/mp3",
    "audio/mp4", "audio/m4a",
    "audio/ogg",
    "audio/webm",
    "audio/flac",
}

_SUPPORTED_EXTENSIONS = {
    ".wav", ".mp3", ".mp4", ".m4a", ".ogg", ".webm", ".flac", ".mpeg",
}

_MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB (Groq Whisper limit)
_MIN_FILE_SIZE_BYTES = 100               # Minimum viable audio


# ---------------------------------------------------------------------------
# Validation errors (HTTP-friendly)
# ---------------------------------------------------------------------------
class SpeechValidationError(Exception):
    """Raised when audio file validation fails."""

    def __init__(self, detail: str, status_code: int = 400):
        self.detail = detail
        self.status_code = status_code
        super().__init__(detail)


class SpeechAPIError(Exception):
    """Raised when the Groq API fails."""

    def __init__(self, detail: str, status_code: int = 502):
        self.detail = detail
        self.status_code = status_code
        super().__init__(detail)


# ---------------------------------------------------------------------------
# Response DTO
# ---------------------------------------------------------------------------
class SpeechResponse:
    """Structured response from the Speech Service."""

    __slots__ = ("transcript", "detected_language", "english_translation", "confidence")

    def __init__(
        self,
        transcript: str,
        detected_language: str,
        english_translation: str,
        confidence: float,
    ):
        self.transcript = transcript
        self.detected_language = detected_language
        self.english_translation = english_translation
        self.confidence = confidence

    def to_dict(self) -> dict:
        return {
            "transcript": self.transcript,
            "detected_language": self.detected_language,
            "english_translation": self.english_translation,
            "confidence": round(self.confidence, 4),
        }


# ---------------------------------------------------------------------------
# Speech Service
# ---------------------------------------------------------------------------
class SpeechService:
    """
    Reusable service that orchestrates Groq Whisper speech processing.

    Injected into the API endpoint via FastAPI dependency injection.

    Example::

        service = SpeechService()
        result = await service.process_audio(
            audio_data=file_bytes,
            filename="recording.wav",
            content_type="audio/wav",
        )
    """

    def __init__(self, groq_api_key: str | None = None) -> None:
        settings = get_settings()
        api_key = groq_api_key or getattr(settings, "groq_api_key", "")

        if not api_key:
            logger.warning(
                "[SpeechService] GROQ_API_KEY not set — speech processing will fail"
            )

        self._provider: GroqWhisperProvider | None = None
        self._api_key = api_key

        logger.info("[SpeechService] Initialised — key_set={}", bool(api_key))

    def _get_provider(self) -> GroqWhisperProvider:
        """Lazy-initialise the Groq provider to avoid errors during import."""
        if self._provider is None:
            if not self._api_key:
                raise SpeechAPIError(
                    detail="GROQ_API_KEY is not configured. Set it in your .env file.",
                    status_code=503,
                )
            self._provider = GroqWhisperProvider(api_key=self._api_key)
        return self._provider

    # -----------------------------------------------------------------------
    # Validation
    # -----------------------------------------------------------------------
    def validate_audio(
        self,
        audio_data: bytes | None,
        filename: str,
        content_type: str,
    ) -> None:
        """
        Validate uploaded audio file.

        Raises:
            SpeechValidationError on any validation failure.
        """
        # 1. File exists
        if audio_data is None or len(audio_data) == 0:
            raise SpeechValidationError("No audio file provided or file is empty.")

        # 2. Minimum size (not just noise / headers)
        if len(audio_data) < _MIN_FILE_SIZE_BYTES:
            raise SpeechValidationError(
                f"Audio file too small ({len(audio_data)} bytes). "
                f"Minimum is {_MIN_FILE_SIZE_BYTES} bytes."
            )

        # 3. Maximum size
        if len(audio_data) > _MAX_FILE_SIZE_BYTES:
            raise SpeechValidationError(
                f"Audio file too large ({len(audio_data) / (1024*1024):.1f} MB). "
                f"Maximum is {_MAX_FILE_SIZE_BYTES / (1024*1024):.0f} MB."
            )

        # 4. Content type check
        if content_type and content_type.lower() not in _SUPPORTED_MIME_TYPES:
            # Fall back to extension check
            ext = _get_extension(filename)
            if ext not in _SUPPORTED_EXTENSIONS:
                raise SpeechValidationError(
                    f"Unsupported audio format: {content_type} ({filename}). "
                    f"Supported: {', '.join(sorted(_SUPPORTED_EXTENSIONS))}"
                )

        logger.debug(
            "[SpeechService] Audio validated — file={f}, size={s}, type={t}",
            f=filename,
            s=len(audio_data),
            t=content_type,
        )

    # -----------------------------------------------------------------------
    # Core processing
    # -----------------------------------------------------------------------
    async def process_audio(
        self,
        audio_data: bytes,
        filename: str,
        content_type: str,
    ) -> SpeechResponse:
        """
        Full speech processing pipeline:
            1. Validate audio
            2. Transcribe via Groq Whisper (original language)
            3. If non-English, translate via Groq Whisper
            4. Return structured response

        Args:
            audio_data:   Raw audio bytes.
            filename:     Original filename.
            content_type: MIME type.

        Returns:
            SpeechResponse with transcript, language, translation, confidence.

        Raises:
            SpeechValidationError: Invalid audio input.
            SpeechAPIError: Groq API failure.
        """
        start = time.monotonic()

        # --- Step 1: Validate ---
        self.validate_audio(audio_data, filename, content_type)

        provider = self._get_provider()

        # Resolve MIME type (prefer content_type, fall back to extension)
        mime = content_type.lower() if content_type else "audio/wav"
        if mime not in _SUPPORTED_MIME_TYPES:
            ext = _get_extension(filename)
            mime = _ext_to_mime(ext)

        # --- Step 2: Transcribe ---
        logger.info(
            "[SpeechService] Starting transcription — file={f}, size={s}",
            f=filename,
            s=len(audio_data),
        )
        try:
            asr_result = await provider.transcribe(audio_data, mime)
        except Exception as exc:
            raise SpeechAPIError(
                detail=f"Transcription failed: {exc}",
            ) from exc

        transcript = asr_result.transcript
        detected_language = asr_result.metadata.get("detected_language", "en")
        confidence = asr_result.confidence

        logger.info(
            "[SpeechService] Transcript received — lang={lang}, chars={chars}",
            lang=detected_language,
            chars=len(transcript),
        )

        # --- Step 3: Translate if non-English ---
        if detected_language.lower() not in ("en", "english"):
            logger.info(
                "[SpeechService] Non-English detected ({lang}), translating...",
                lang=detected_language,
            )
            try:
                translation_result = await provider.translate_audio(audio_data, mime)
                english_translation = translation_result.translated_text
                # Blend confidences
                confidence = round(asr_result.confidence * translation_result.confidence, 4)
            except Exception as exc:
                logger.warning(
                    "[SpeechService] Translation failed, using original transcript: {}",
                    str(exc),
                )
                english_translation = transcript  # Graceful fallback
        else:
            english_translation = transcript

        elapsed = time.monotonic() - start
        logger.info(
            "[SpeechService] Pipeline complete — lang={lang}, "
            "transcript_chars={tc}, translation_chars={ec}, "
            "confidence={conf:.4f}, elapsed={elapsed:.2f}s",
            lang=detected_language,
            tc=len(transcript),
            ec=len(english_translation),
            conf=confidence,
            elapsed=elapsed,
        )

        return SpeechResponse(
            transcript=transcript,
            detected_language=detected_language,
            english_translation=english_translation,
            confidence=confidence,
        )

    # -----------------------------------------------------------------------
    # Health check
    # -----------------------------------------------------------------------
    async def health_check(self) -> bool:
        """Check if Groq API is reachable."""
        try:
            provider = self._get_provider()
            return await provider.health_check()
        except Exception:
            return False


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _get_extension(filename: str) -> str:
    """Extract file extension (lowercase, with dot)."""
    if "." in filename:
        return "." + filename.rsplit(".", 1)[-1].lower()
    return ""


def _ext_to_mime(ext: str) -> str:
    """Convert file extension to MIME type."""
    mapping = {
        ".wav": "audio/wav",
        ".mp3": "audio/mpeg",
        ".mp4": "audio/mp4",
        ".m4a": "audio/m4a",
        ".ogg": "audio/ogg",
        ".webm": "audio/webm",
        ".flac": "audio/flac",
    }
    return mapping.get(ext, "audio/wav")


# ---------------------------------------------------------------------------
# FastAPI Dependency
# ---------------------------------------------------------------------------
def get_speech_service() -> SpeechService:
    """FastAPI dependency that returns a SpeechService instance."""
    return SpeechService()
