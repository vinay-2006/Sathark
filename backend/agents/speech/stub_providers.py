# =============================================================================
# agents.speech.stub_providers — Stub implementations for development & testing
# =============================================================================
# These stubs allow the SpeechAgent to run end-to-end without any external
# AI services.  They return deterministic, hardcoded results.
#
# Swap for real providers by injecting different implementations via DI.
# =============================================================================

from __future__ import annotations

from loguru import logger

from agents.speech.exceptions import (
    CorruptedAudioError,
    EmptyAudioError,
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
# Supported languages (for stubs)
# ---------------------------------------------------------------------------
_SUPPORTED_LANGUAGES = {
    "en": "English",
    "hi": "Hindi",
    "ta": "Tamil",
    "te": "Telugu",
    "kn": "Kannada",
    "ml": "Malayalam",
    "mr": "Marathi",
    "bn": "Bengali",
    "gu": "Gujarati",
    "pa": "Punjabi",
    "ur": "Urdu",
}


class StubASRProvider(ASRProvider):
    """
    Stub ASR that returns a hardcoded transcript for any valid audio.

    Validates:
        - Audio data is not empty.
        - Audio has a minimum size (crude corruption check).

    TODO: Replace with a real ASR provider:
        - ``WhisperASRProvider`` (OpenAI Whisper API)
        - ``GoogleASRProvider`` (Google Cloud Speech-to-Text)
        - ``BharatGenASRProvider`` (BharatGen ASR endpoint)
    """

    # Minimum bytes for a valid audio file header
    _MIN_AUDIO_SIZE = 44  # WAV header is 44 bytes

    async def transcribe(self, audio_data: bytes, mime_type: str) -> ASRResult:
        logger.debug(
            "[StubASR] Transcribing audio — size={size}B, mime={mime}",
            size=len(audio_data),
            mime=mime_type,
        )

        # --- Validation ---
        if not audio_data or len(audio_data) == 0:
            raise EmptyAudioError()

        if len(audio_data) < self._MIN_AUDIO_SIZE:
            raise CorruptedAudioError(
                detail=f"Audio too small ({len(audio_data)}B). Minimum: {self._MIN_AUDIO_SIZE}B."
            )

        # --- Stub response ---
        # TODO: Replace with actual ASR API call.
        #   Example (Whisper):
        #       response = await self._client.audio.transcriptions.create(
        #           model="whisper-1",
        #           file=("audio.wav", audio_data, mime_type),
        #       )
        #       return ASRResult(
        #           transcript=response.text,
        #           confidence=0.95,
        #           duration_seconds=response.duration,
        #       )

        transcript = (
            "मेरे इलाके में पिछले तीन दिनों से पानी नहीं आ रहा है। "
            "कृपया इसे जल्द से जल्द ठीक करें।"
        )

        logger.info("[StubASR] Transcription complete — chars={}", len(transcript))
        return ASRResult(
            transcript=transcript,
            confidence=0.92,
            duration_seconds=12.5,
            metadata={"provider": "stub", "mime_type": mime_type},
        )


class StubLanguageDetector(LanguageDetector):
    """
    Stub language detector that returns Hindi for any input.

    TODO: Replace with a real language detector:
        - ``FastTextLanguageDetector`` (fastText lid.176 model)
        - ``LinguaLanguageDetector`` (lingua-py library)
        - ``GoogleLanguageDetector`` (Cloud Translation detectLanguage)
    """

    async def detect(self, text: str) -> LanguageDetectionResult:
        logger.debug("[StubLangDetect] Detecting language — text_len={}", len(text))

        if not text or not text.strip():
            raise UnsupportedLanguageError(
                language_code="unknown",
                supported=list(_SUPPORTED_LANGUAGES.keys()),
            )

        # TODO: Replace with actual language detection:
        #   Example (fastText):
        #       predictions = self._model.predict(text.replace("\n", " "))
        #       lang_code = predictions[0][0].replace("__label__", "")
        #       confidence = float(predictions[1][0])
        #       return LanguageDetectionResult(
        #           language_code=lang_code,
        #           language_name=_SUPPORTED_LANGUAGES.get(lang_code, "Unknown"),
        #           confidence=confidence,
        #       )

        detected_code = "hi"
        result = LanguageDetectionResult(
            language_code=detected_code,
            language_name=_SUPPORTED_LANGUAGES.get(detected_code, "Unknown"),
            confidence=0.95,
        )
        logger.info(
            "[StubLangDetect] Detected: {code} ({name}) — conf={conf:.2f}",
            code=result.language_code,
            name=result.language_name,
            conf=result.confidence,
        )
        return result

    @property
    def supported_languages(self) -> list[str]:
        return list(_SUPPORTED_LANGUAGES.keys())


class StubTranslator(Translator):
    """
    Stub translator that returns a hardcoded English translation.

    TODO: Replace with a real translation provider:
        - ``GoogleTranslator`` (Cloud Translation API)
        - ``BharatGenTranslator`` (BharatGen translation endpoint)
        - ``IndicTransTranslator`` (IndicTrans2 model)
        - ``OpusMTTranslator`` (Helsinki-NLP/Opus-MT HuggingFace)
    """

    async def translate(
        self,
        text: str,
        source_language: str,
        target_language: str = "en",
    ) -> TranslationResult:
        logger.debug(
            "[StubTranslator] Translating {src}→{tgt} — text_len={len}",
            src=source_language,
            tgt=target_language,
            len=len(text),
        )

        if source_language not in _SUPPORTED_LANGUAGES:
            raise UnsupportedLanguageError(
                language_code=source_language,
                supported=list(_SUPPORTED_LANGUAGES.keys()),
            )

        # No translation needed if already English
        if source_language == target_language:
            logger.info("[StubTranslator] Source is already English — skipping translation")
            return TranslationResult(
                translated_text=text,
                source_language=source_language,
                target_language=target_language,
                confidence=1.0,
            )

        # TODO: Replace with actual translation API call:
        #   Example (Google Translate):
        #       response = await self._client.translate(
        #           text,
        #           source_language=source_language,
        #           target_language=target_language,
        #       )
        #       return TranslationResult(
        #           translated_text=response.translated_text,
        #           source_language=source_language,
        #           target_language=target_language,
        #           confidence=response.confidence,
        #       )

        translated = (
            "There has been no water supply in my area for the last three days. "
            "Please fix this as soon as possible."
        )

        logger.info("[StubTranslator] Translation complete — chars={}", len(translated))
        return TranslationResult(
            translated_text=translated,
            source_language=source_language,
            target_language=target_language,
            confidence=0.94,
        )

    @property
    def supported_pairs(self) -> list[tuple[str, str]]:
        return [(lang, "en") for lang in _SUPPORTED_LANGUAGES if lang != "en"]
