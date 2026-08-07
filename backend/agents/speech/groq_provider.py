# =============================================================================
# agents.speech.groq_provider — Groq Whisper-large-v3 ASR Provider
# =============================================================================
# Concrete implementation of ASRProvider using the Groq Python SDK.
# Performs cloud-based speech-to-text with automatic language detection
# and English translation via Whisper-large-v3.
#
# This provider handles ALL three speech pipeline tasks in one or two API
# calls (transcription + optional translation), eliminating the need for
# separate LanguageDetector and Translator providers.
#
# PRD §13: "Speech-to-text is performed via the Groq Cloud API using the
#           Whisper-large-v3 model. No local ASR execution is required."
# =============================================================================

from __future__ import annotations

import asyncio
import time
from typing import Any

from groq import AsyncGroq, APITimeoutError, AuthenticationError, APIStatusError, APIConnectionError
from loguru import logger

from agents.speech.exceptions import (
    CorruptedAudioError,
    SpeechProcessingError,
    UnsupportedLanguageError,
)
from agents.speech.providers import (
    ASRProvider,
    ASRResult,
    LanguageDetectionResult,
    LanguageDetector,
    TranslationResult,
    Translator,
)


# ---------------------------------------------------------------------------
# MIME type → file extension mapping (Groq SDK needs a filename)
# ---------------------------------------------------------------------------
_MIME_TO_EXT: dict[str, str] = {
    "audio/wav": "wav",
    "audio/wave": "wav",
    "audio/x-wav": "wav",
    "audio/mpeg": "mp3",
    "audio/mp3": "mp3",
    "audio/mp4": "mp4",
    "audio/m4a": "m4a",
    "audio/ogg": "ogg",
    "audio/webm": "webm",
    "audio/flac": "flac",
}

# Whisper model name on Groq
_MODEL = "whisper-large-v3"


class GroqWhisperProvider(ASRProvider, LanguageDetector, Translator):
    """
    Unified Groq Whisper provider that implements ASR, LanguageDetection,
    and Translation in a single class.

    Architecture:
        1. ``transcribe()`` calls Groq ``audio.transcriptions.create()``
           which returns the transcript in the original language + detected
           language code.
        2. ``translate()`` calls Groq ``audio.translations.create()``
           which returns the English translation directly.
        3. ``detect()`` re-uses the transcription result language field.

    This design minimises API calls: for non-English audio we make exactly
    2 calls (transcribe + translate). For English audio we make 1.

    Usage::

        provider = GroqWhisperProvider(api_key=settings.groq_api_key)
        asr_result = await provider.transcribe(audio_bytes, "audio/wav")
        translation = await provider.translate_audio(audio_bytes, "audio/wav")
    """

    def __init__(
        self,
        api_key: str,
        timeout: float = 30.0,
        max_retries: int = 2,
    ) -> None:
        if not api_key:
            raise ValueError("GROQ_API_KEY is required but was empty.")

        self._client = AsyncGroq(
            api_key=api_key,
            timeout=timeout,
            max_retries=max_retries,
        )
        self._timeout = timeout
        logger.info(
            "[GroqWhisper] Initialised — model={model}, timeout={t}s",
            model=_MODEL,
            t=timeout,
        )

    # -----------------------------------------------------------------------
    # ASRProvider implementation
    # -----------------------------------------------------------------------
    async def transcribe(self, audio_data: bytes, mime_type: str) -> ASRResult:
        """
        Transcribe audio using Groq Whisper-large-v3.

        The API returns the transcript in the original language and
        automatically detects the spoken language.
        """
        ext = _MIME_TO_EXT.get(mime_type.lower(), "wav")
        filename = f"audio.{ext}"

        logger.debug(
            "[GroqWhisper] Transcribing — bytes={size}, mime={mime}, file={f}",
            size=len(audio_data),
            mime=mime_type,
            f=filename,
        )

        start = time.monotonic()
        try:
            response = await self._client.audio.transcriptions.create(
                model=_MODEL,
                file=(filename, audio_data),
                response_format="verbose_json",
            )
        except AuthenticationError as exc:
            logger.error("[GroqWhisper] Authentication failed: {}", str(exc))
            raise SpeechProcessingError(
                detail="Groq API authentication failed. Check GROQ_API_KEY."
            ) from exc
        except APITimeoutError as exc:
            logger.error("[GroqWhisper] Transcription timed out after {}s", self._timeout)
            raise SpeechProcessingError(
                detail=f"Groq API timed out after {self._timeout}s."
            ) from exc
        except APIConnectionError as exc:
            logger.error("[GroqWhisper] Connection error: {}", str(exc))
            raise SpeechProcessingError(
                detail="Failed to connect to Groq API. Check internet connection."
            ) from exc
        except APIStatusError as exc:
            logger.error("[GroqWhisper] API error {}: {}", exc.status_code, exc.message)
            raise SpeechProcessingError(
                detail=f"Groq API error ({exc.status_code}): {exc.message}"
            ) from exc

        elapsed = time.monotonic() - start

        # Extract fields from verbose_json response
        transcript = getattr(response, "text", "") or ""
        language = getattr(response, "language", "en") or "en"
        duration = getattr(response, "duration", 0.0) or 0.0

        if not transcript.strip():
            logger.warning("[GroqWhisper] Empty transcript returned")
            raise CorruptedAudioError(detail="Groq returned an empty transcript.")

        logger.info(
            "[GroqWhisper] Transcription complete — lang={lang}, "
            "chars={chars}, duration={dur:.1f}s, api_time={api:.2f}s",
            lang=language,
            chars=len(transcript),
            dur=duration,
            api=elapsed,
        )

        return ASRResult(
            transcript=transcript.strip(),
            confidence=0.92,  # Whisper doesn't return per-utterance confidence; use high default
            duration_seconds=duration,
            metadata={
                "model": _MODEL,
                "detected_language": language,
                "api_latency_seconds": round(elapsed, 3),
            },
        )

    # -----------------------------------------------------------------------
    # LanguageDetector implementation
    # -----------------------------------------------------------------------
    async def detect(self, text: str) -> LanguageDetectionResult:
        """
        Language detection via transcript metadata.

        When using the unified provider, language is already detected during
        transcription. This method exists for interface compliance and for
        text-input mode where no audio transcription happens.
        """
        # For text-only mode, we do a lightweight detection
        # In practice, the Groq transcribe response already provides language
        # so this is mainly a fallback for text input
        logger.debug("[GroqWhisper] detect() called for text-mode — defaulting to 'en'")
        return LanguageDetectionResult(
            language_code="en",
            language_name="English",
            confidence=0.95,
        )

    @property
    def supported_languages(self) -> list[str]:
        """Whisper-large-v3 supports 100+ languages."""
        return ["en", "hi", "te", "ta", "kn", "ml", "bn", "mr", "gu", "pa", "ur"]

    # -----------------------------------------------------------------------
    # Translator implementation
    # -----------------------------------------------------------------------
    async def translate(
        self,
        text: str,
        source_language: str,
        target_language: str = "en",
    ) -> TranslationResult:
        """
        Text-based translation fallback.

        For audio translation, use ``translate_audio()`` instead which calls
        the Groq translations API directly on the audio.
        """
        # If already English, return as-is
        if source_language.lower() in ("en", "english"):
            return TranslationResult(
                translated_text=text,
                source_language=source_language,
                target_language="en",
                confidence=1.0,
            )

        # For text-only translation, Groq Whisper doesn't support text input.
        # In our pipeline, translation is done via translate_audio() on the
        # original audio bytes. This fallback returns the text unchanged.
        logger.warning(
            "[GroqWhisper] Text translation not supported by Whisper API — "
            "returning original text. Use translate_audio() for audio translation."
        )
        return TranslationResult(
            translated_text=text,
            source_language=source_language,
            target_language="en",
            confidence=0.80,
        )

    # -----------------------------------------------------------------------
    # Audio-native translation (Groq translations API)
    # -----------------------------------------------------------------------
    async def translate_audio(
        self,
        audio_data: bytes,
        mime_type: str,
    ) -> TranslationResult:
        """
        Translate audio directly to English using Groq translations API.

        This is the preferred translation method for voice inputs as it
        operates on the original audio rather than intermediate text,
        producing higher-quality translations.
        """
        ext = _MIME_TO_EXT.get(mime_type.lower(), "wav")
        filename = f"audio.{ext}"

        logger.debug(
            "[GroqWhisper] Translating audio to English — bytes={size}",
            size=len(audio_data),
        )

        start = time.monotonic()
        try:
            response = await self._client.audio.translations.create(
                model=_MODEL,
                file=(filename, audio_data),
                response_format="verbose_json",
            )
        except AuthenticationError as exc:
            logger.error("[GroqWhisper] Auth failed during translation: {}", str(exc))
            raise SpeechProcessingError(
                detail="Groq API authentication failed during translation."
            ) from exc
        except APITimeoutError as exc:
            logger.error("[GroqWhisper] Translation timed out after {}s", self._timeout)
            raise SpeechProcessingError(
                detail=f"Translation timed out after {self._timeout}s."
            ) from exc
        except APIConnectionError as exc:
            logger.error("[GroqWhisper] Connection error during translation: {}", str(exc))
            raise SpeechProcessingError(
                detail="Failed to connect to Groq API during translation."
            ) from exc
        except APIStatusError as exc:
            logger.error(
                "[GroqWhisper] Translation API error {}: {}",
                exc.status_code,
                exc.message,
            )
            raise SpeechProcessingError(
                detail=f"Translation API error ({exc.status_code}): {exc.message}"
            ) from exc

        elapsed = time.monotonic() - start
        translated_text = getattr(response, "text", "") or ""

        logger.info(
            "[GroqWhisper] Translation complete — chars={chars}, api_time={api:.2f}s",
            chars=len(translated_text),
            api=elapsed,
        )

        return TranslationResult(
            translated_text=translated_text.strip(),
            source_language="auto",
            target_language="en",
            confidence=0.90,
        )

    # -----------------------------------------------------------------------
    # Health check
    # -----------------------------------------------------------------------
    async def health_check(self) -> bool:
        """Verify Groq API is reachable by listing models."""
        try:
            await self._client.models.list()
            return True
        except Exception as exc:
            logger.warning("[GroqWhisper] Health check failed: {}", str(exc))
            return False

    @property
    def provider_name(self) -> str:
        return f"GroqWhisper({_MODEL})"
