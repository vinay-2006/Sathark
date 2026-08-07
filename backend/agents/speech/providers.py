# =============================================================================
# agents.speech.providers — Abstract provider interfaces for the Speech Agent
# =============================================================================
# These ABCs define the contracts for ASR, Language Detection, and Translation.
# Concrete implementations can be swapped via dependency injection without
# changing SpeechAgent's core logic.
#
# Architecture:
#     SpeechAgent
#         ├── ASRProvider         (voice → raw transcript)
#         ├── LanguageDetector    (text → language code)
#         └── Translator          (text → English translation)
# =============================================================================

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Data transfer objects returned by providers
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ASRResult:
    """Output of an ASR (Automatic Speech Recognition) provider."""

    transcript: str
    confidence: float  # 0.0 – 1.0
    duration_seconds: float = 0.0
    metadata: dict = field(default_factory=dict)


@dataclass(frozen=True)
class LanguageDetectionResult:
    """Output of a language detection provider."""

    language_code: str  # ISO 639-1 (e.g. "hi", "ta", "en")
    language_name: str  # Human-readable (e.g. "Hindi", "Tamil")
    confidence: float   # 0.0 – 1.0


@dataclass(frozen=True)
class TranslationResult:
    """Output of a translation provider."""

    translated_text: str
    source_language: str  # ISO 639-1 code detected/confirmed
    target_language: str  # Always "en" for our pipeline
    confidence: float     # 0.0 – 1.0


# ---------------------------------------------------------------------------
# Provider interfaces
# ---------------------------------------------------------------------------
class ASRProvider(ABC):
    """
    Contract for Automatic Speech Recognition services.

    Implementations might wrap:
        - Google Speech-to-Text
        - OpenAI Whisper
        - BharatGen ASR
        - Azure Cognitive Services Speech

    TODO: Implement concrete providers in agents/speech/providers/ as needed.
    """

    @abstractmethod
    async def transcribe(self, audio_data: bytes, mime_type: str) -> ASRResult:
        """
        Convert raw audio bytes to text.

        Args:
            audio_data: Raw audio file content.
            mime_type:  MIME type of the audio (e.g. "audio/wav", "audio/mp3").

        Returns:
            ASRResult with the transcript and confidence score.

        Raises:
            SpeechProcessingError: If transcription fails.
        """
        ...

    async def health_check(self) -> bool:
        """Verify the ASR backend is reachable."""
        return True

    @property
    def provider_name(self) -> str:
        return self.__class__.__name__


class LanguageDetector(ABC):
    """
    Contract for language identification services.

    Implementations might wrap:
        - langdetect / lingua
        - Google Cloud Translation (detectLanguage)
        - fastText language ID
        - BharatGen language detection

    TODO: Implement concrete detectors in agents/speech/providers/ as needed.
    """

    @abstractmethod
    async def detect(self, text: str) -> LanguageDetectionResult:
        """
        Identify the language of a text string.

        Args:
            text: The text to analyse.

        Returns:
            LanguageDetectionResult with language code and confidence.

        Raises:
            UnsupportedLanguageError: If the language cannot be identified.
        """
        ...

    @property
    def supported_languages(self) -> list[str]:
        """Return ISO 639-1 codes this detector can identify."""
        # TODO: Override in concrete implementations with actual supported set.
        return []


class Translator(ABC):
    """
    Contract for text translation services.

    Implementations might wrap:
        - Google Translate API
        - BharatGen translation
        - IndicTrans2
        - Helsinki-NLP/Opus-MT models

    TODO: Implement concrete translators in agents/speech/providers/ as needed.
    """

    @abstractmethod
    async def translate(
        self,
        text: str,
        source_language: str,
        target_language: str = "en",
    ) -> TranslationResult:
        """
        Translate text from source language to target language.

        Args:
            text:            The text to translate.
            source_language: ISO 639-1 code of the source language.
            target_language: ISO 639-1 code of the target (default: "en").

        Returns:
            TranslationResult with the translated text and metadata.

        Raises:
            TranslationError: If translation fails.
            UnsupportedLanguageError: If source language is not supported.
        """
        ...

    @property
    def supported_pairs(self) -> list[tuple[str, str]]:
        """Return supported (source, target) language pairs."""
        # TODO: Override in concrete implementations.
        return []
