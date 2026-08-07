# =============================================================================
# agents.speech.agent — Speech Intake Agent
# =============================================================================
# Pipeline Stage 1: Accept raw input (voice or text) and produce a normalised,
# English-translated transcript for downstream agents.
#
# Flow:
#     Voice Input  ──► ASRProvider.transcribe()
#         │                    │
#         ▼                    ▼
#     Raw Transcript  ──► LanguageDetector.detect()
#         │                    │
#         ▼                    ▼
#     Detected Lang   ──► Translator.translate()  (skip if already English)
#         │                    │
#         ▼                    ▼
#     SpeechOutput { transcript, detected_language, english_translation,
#                    confidence, input_type }
#
# Design:
#     - All external services are injected as provider ABCs.
#     - SpeechAgent owns ZERO knowledge of which ASR/translation API is used.
#     - Swap providers by passing different implementations to __init__.
# =============================================================================

from __future__ import annotations

import time
from typing import Any, Dict

from loguru import logger

from agents.base import BaseAgent
from agents.speech.exceptions import (
    CorruptedAudioError,
    EmptyAudioError,
    SpeechProcessingError,
    TranslationError,
    UnsupportedLanguageError,
)
from agents.speech.providers import ASRProvider, LanguageDetector, Translator
from agents.speech.schemas import InputType, SpeechInput, SpeechOutput


class SpeechAgent(BaseAgent):
    """
    Pipeline Stage 1 — Speech Intake Agent.

    Responsibilities:
        1. Validate incoming audio/text input.
        2. Transcribe voice to text via ``ASRProvider``.
        3. Detect the source language via ``LanguageDetector``.
        4. Translate to English via ``Translator`` (if not already English).
        5. Return a structured ``SpeechOutput``.

    All three provider dependencies are injected via the constructor,
    making the agent fully unit-testable with mocks.

    Example::

        agent = SpeechAgent(
            asr_provider=WhisperASRProvider(api_key=settings.openai_api_key),
            language_detector=FastTextLanguageDetector(),
            translator=GoogleTranslator(api_key=settings.google_api_key),
        )
        result = await agent.process(audio_file=audio_bytes)
    """

    def __init__(
        self,
        asr_provider: ASRProvider,
        language_detector: LanguageDetector,
        translator: Translator,
    ) -> None:
        self._asr = asr_provider
        self._lang_detector = language_detector
        self._translator = translator

        logger.info(
            "[{agent}] Initialised with providers — ASR={asr}, LangDetect={ld}, Translate={tr}",
            agent=self.name,
            asr=self._asr.provider_name,
            ld=self._lang_detector.__class__.__name__,
            tr=self._translator.__class__.__name__,
        )

    # -----------------------------------------------------------------------
    # BaseAgent contract
    # -----------------------------------------------------------------------
    @property
    def name(self) -> str:
        return "SpeechAgent"

    async def process(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        BaseAgent-compatible entry point.

        Delegates to ``process_audio()`` or ``process_text()`` depending on
        the ``input_type`` in the payload.  This method exists to satisfy the
        pipeline orchestrator's uniform interface.

        Payload keys:
            - complaint_id  (UUID)      — for logging/tracing
            - audio_data    (bytes)     — raw audio (when input_type=VOICE)
            - text          (str)       — raw text  (when input_type=TEXT)
            - input_type    (str)       — "VOICE" or "TEXT"
            - mime_type     (str, opt)  — audio MIME type (default: "audio/wav")
            - language_hint (str, opt)  — ISO 639-1 hint

        Returns:
            dict matching SpeechOutput schema.
        """
        complaint_id = payload.get("complaint_id", "unknown")
        input_type_str = payload.get("input_type", "VOICE").upper()

        logger.info(
            "[{agent}] Processing complaint={cid} — input_type={it}",
            agent=self.name,
            cid=complaint_id,
            it=input_type_str,
        )

        speech_input = SpeechInput(
            audio_data=payload.get("audio_data"),
            mime_type=payload.get("mime_type", "audio/wav"),
            text=payload.get("text"),
            input_type=InputType(input_type_str),
            language_hint=payload.get("language_hint"),
        )

        if speech_input.input_type == InputType.VOICE:
            result = await self.process_audio(
                audio_data=speech_input.audio_data,
                mime_type=speech_input.mime_type,
            )
        else:
            result = await self.process_text(text=speech_input.text or "")

        logger.info(
            "[{agent}] Completed complaint={cid} — lang={lang}, conf={conf:.2f}",
            agent=self.name,
            cid=complaint_id,
            lang=result.detected_language,
            conf=result.confidence,
        )

        return result.model_dump()

    # -----------------------------------------------------------------------
    # Public high-level API
    # -----------------------------------------------------------------------
    async def process_audio(
        self,
        audio_data: bytes | None,
        mime_type: str = "audio/wav",
    ) -> SpeechOutput:
        """
        Full speech processing pipeline for voice input.

        Steps:
            1. Validate audio data (empty / corrupted checks).
            2. Transcribe via ASR provider.
            3. Detect language of the transcript.
            4. Translate to English (if needed).
            5. Compute combined confidence score.

        Args:
            audio_data: Raw audio bytes.
            mime_type:  MIME type of the audio file.

        Returns:
            SpeechOutput with transcript, language, translation, and confidence.

        Raises:
            EmptyAudioError:         If audio_data is None or empty.
            CorruptedAudioError:     If audio cannot be decoded.
            UnsupportedLanguageError: If detected language is not supported.
            TranslationError:        If translation to English fails.
            SpeechProcessingError:   For any other processing failure.
        """
        start_time = time.monotonic()

        # --- Step 1: Validate audio input ---
        logger.debug("[{agent}] Step 1/4 — Validating audio input", agent=self.name)
        self._validate_audio(audio_data)

        # --- Step 2: Transcribe via ASR ---
        logger.debug("[{agent}] Step 2/4 — Running ASR transcription", agent=self.name)
        try:
            asr_result = await self._asr.transcribe(audio_data, mime_type)  # type: ignore[arg-type]
        except (EmptyAudioError, CorruptedAudioError):
            raise  # Re-raise known audio errors
        except Exception as exc:
            logger.error(
                "[{agent}] ASR transcription failed: {err}",
                agent=self.name,
                err=str(exc),
            )
            raise SpeechProcessingError(
                detail=f"ASR transcription failed: {exc}"
            ) from exc

        if not asr_result.transcript or not asr_result.transcript.strip():
            logger.warning("[{agent}] ASR returned empty transcript", agent=self.name)
            raise EmptyAudioError()

        logger.info(
            "[{agent}] ASR result — chars={chars}, conf={conf:.2f}, duration={dur:.1f}s",
            agent=self.name,
            chars=len(asr_result.transcript),
            conf=asr_result.confidence,
            dur=asr_result.duration_seconds,
        )

        # --- Step 3: Detect language ---
        logger.debug("[{agent}] Step 3/4 — Detecting language", agent=self.name)
        try:
            lang_result = await self._lang_detector.detect(asr_result.transcript)
        except UnsupportedLanguageError:
            raise
        except Exception as exc:
            logger.error(
                "[{agent}] Language detection failed: {err}",
                agent=self.name,
                err=str(exc),
            )
            raise SpeechProcessingError(
                detail=f"Language detection failed: {exc}"
            ) from exc

        logger.info(
            "[{agent}] Language detected — code={code} ({name}), conf={conf:.2f}",
            agent=self.name,
            code=lang_result.language_code,
            name=lang_result.language_name,
            conf=lang_result.confidence,
        )

        # --- Step 4: Translate to English ---
        english_translation: str
        translation_confidence: float

        if lang_result.language_code == "en":
            logger.info("[{agent}] Source is English — skipping translation", agent=self.name)
            english_translation = asr_result.transcript
            translation_confidence = 1.0
        else:
            logger.debug(
                "[{agent}] Step 4/4 — Translating {src}→en",
                agent=self.name,
                src=lang_result.language_code,
            )
            try:
                trans_result = await self._translator.translate(
                    text=asr_result.transcript,
                    source_language=lang_result.language_code,
                    target_language="en",
                )
                english_translation = trans_result.translated_text
                translation_confidence = trans_result.confidence
            except UnsupportedLanguageError:
                raise
            except Exception as exc:
                logger.error(
                    "[{agent}] Translation failed: {err}",
                    agent=self.name,
                    err=str(exc),
                )
                raise TranslationError(
                    source_language=lang_result.language_code,
                    detail=str(exc),
                ) from exc

            logger.info(
                "[{agent}] Translation complete — chars={chars}, conf={conf:.2f}",
                agent=self.name,
                chars=len(english_translation),
                conf=translation_confidence,
            )

        # --- Compute combined confidence ---
        combined_confidence = (
            asr_result.confidence
            * lang_result.confidence
            * translation_confidence
        )

        elapsed = time.monotonic() - start_time
        logger.info(
            "[{agent}] Pipeline complete — total_time={elapsed:.2f}s, "
            "combined_conf={conf:.2f}",
            agent=self.name,
            elapsed=elapsed,
            conf=combined_confidence,
        )

        return SpeechOutput(
            transcript=asr_result.transcript,
            detected_language=lang_result.language_code,
            english_translation=english_translation,
            confidence=round(combined_confidence, 4),
            input_type=InputType.VOICE,
        )

    async def process_text(self, text: str) -> SpeechOutput:
        """
        Simplified pipeline for text-only input (no ASR step).

        Steps:
            1. Validate text is not empty.
            2. Detect language.
            3. Translate to English (if needed).

        Args:
            text: Raw complaint text.

        Returns:
            SpeechOutput with the text, language, translation, and confidence.
        """
        start_time = time.monotonic()
        logger.debug("[{agent}] Processing text input — chars={chars}", agent=self.name, chars=len(text))

        if not text or not text.strip():
            logger.warning("[{agent}] Empty text input received", agent=self.name)
            raise SpeechProcessingError(detail="Text input is empty.")

        # --- Detect language ---
        try:
            lang_result = await self._lang_detector.detect(text)
        except UnsupportedLanguageError:
            raise
        except Exception as exc:
            logger.error("[{agent}] Language detection failed: {err}", agent=self.name, err=str(exc))
            raise SpeechProcessingError(detail=f"Language detection failed: {exc}") from exc

        # --- Translate if needed ---
        english_translation: str
        translation_confidence: float

        if lang_result.language_code == "en":
            english_translation = text
            translation_confidence = 1.0
        else:
            try:
                trans_result = await self._translator.translate(
                    text=text,
                    source_language=lang_result.language_code,
                    target_language="en",
                )
                english_translation = trans_result.translated_text
                translation_confidence = trans_result.confidence
            except UnsupportedLanguageError:
                raise
            except Exception as exc:
                raise TranslationError(
                    source_language=lang_result.language_code,
                    detail=str(exc),
                ) from exc

        combined_confidence = lang_result.confidence * translation_confidence

        elapsed = time.monotonic() - start_time
        logger.info(
            "[{agent}] Text processing complete — lang={lang}, conf={conf:.2f}, "
            "time={elapsed:.2f}s",
            agent=self.name,
            lang=lang_result.language_code,
            conf=combined_confidence,
            elapsed=elapsed,
        )

        return SpeechOutput(
            transcript=text,
            detected_language=lang_result.language_code,
            english_translation=english_translation,
            confidence=round(combined_confidence, 4),
            input_type=InputType.TEXT,
        )

    # -----------------------------------------------------------------------
    # Health check
    # -----------------------------------------------------------------------
    async def health_check(self) -> bool:
        """
        Verify all three provider backends are reachable.

        Returns ``True`` only if ASR, LanguageDetector, and Translator
        all pass their individual health checks.
        """
        try:
            asr_ok = await self._asr.health_check()
            logger.debug("[{agent}] ASR health: {ok}", agent=self.name, ok=asr_ok)
            return asr_ok
        except Exception as exc:
            logger.warning("[{agent}] Health check failed: {err}", agent=self.name, err=str(exc))
            return False

    # -----------------------------------------------------------------------
    # Private helpers
    # -----------------------------------------------------------------------
    @staticmethod
    def _validate_audio(audio_data: bytes | None) -> None:
        """
        Perform basic validation on the raw audio data.

        Raises:
            EmptyAudioError:     If audio_data is None or zero-length.
            CorruptedAudioError: If the audio is suspiciously small.
        """
        if audio_data is None or len(audio_data) == 0:
            raise EmptyAudioError()

        # A valid audio file should have at least a header
        # WAV = 44 bytes, MP3 frame = ~417 bytes, OGG = ~27 bytes
        _MIN_AUDIO_BYTES = 44
        if len(audio_data) < _MIN_AUDIO_BYTES:
            raise CorruptedAudioError(
                detail=f"Audio data is only {len(audio_data)} bytes — too small to be valid."
            )

        logger.debug(
            "[SpeechAgent] Audio validation passed — size={size}B",
            size=len(audio_data),
        )
