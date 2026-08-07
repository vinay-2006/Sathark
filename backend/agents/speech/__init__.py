# =============================================================================
# agents.speech — Speech Intake Agent package
# =============================================================================

from agents.speech.agent import SpeechAgent
from agents.speech.exceptions import (
    ASRTimeoutError,
    CorruptedAudioError,
    EmptyAudioError,
    SpeechProcessingError,
    TranslationError,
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
from agents.speech.schemas import InputType, SpeechInput, SpeechOutput
from agents.speech.stub_providers import (
    StubASRProvider,
    StubLanguageDetector,
    StubTranslator,
)

__all__ = [
    # Agent
    "SpeechAgent",
    # Provider interfaces
    "ASRProvider",
    "LanguageDetector",
    "Translator",
    # Provider DTOs
    "ASRResult",
    "LanguageDetectionResult",
    "TranslationResult",
    # Schemas
    "InputType",
    "SpeechInput",
    "SpeechOutput",
    # Exceptions
    "SpeechProcessingError",
    "EmptyAudioError",
    "CorruptedAudioError",
    "UnsupportedLanguageError",
    "TranslationError",
    "ASRTimeoutError",
    # Stubs
    "StubASRProvider",
    "StubLanguageDetector",
    "StubTranslator",
]
