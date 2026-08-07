# =============================================================================
# agents.speech.exceptions — Speech Agent domain exceptions
# =============================================================================
# Fine-grained error types for every failure mode in the speech processing
# pipeline.  All inherit from AgentProcessingError so the global handler
# can catch them uniformly.
# =============================================================================

from __future__ import annotations

from utils.exceptions import AgentProcessingError

_AGENT = "SpeechAgent"


class SpeechProcessingError(AgentProcessingError):
    """Base exception for all Speech Agent failures."""

    def __init__(self, detail: str = ""):
        super().__init__(agent_name=_AGENT, detail=detail)


class EmptyAudioError(SpeechProcessingError):
    """Raised when the submitted audio file is empty or zero-length."""

    def __init__(self):
        super().__init__(detail="Audio data is empty or missing.")


class CorruptedAudioError(SpeechProcessingError):
    """Raised when the audio file cannot be decoded or is malformed."""

    def __init__(self, detail: str = ""):
        super().__init__(
            detail=f"Audio file is corrupted or in an unsupported format. {detail}".strip()
        )


class UnsupportedLanguageError(SpeechProcessingError):
    """Raised when the detected language is not in the supported set."""

    def __init__(self, language_code: str, supported: list[str] | None = None):
        supported_str = ", ".join(supported) if supported else "unknown"
        super().__init__(
            detail=(
                f"Language '{language_code}' is not supported. "
                f"Supported languages: [{supported_str}]."
            )
        )
        self.language_code = language_code


class TranslationError(SpeechProcessingError):
    """Raised when translation to English fails."""

    def __init__(self, source_language: str, detail: str = ""):
        super().__init__(
            detail=(
                f"Translation from '{source_language}' to 'en' failed. {detail}".strip()
            )
        )
        self.source_language = source_language


class ASRTimeoutError(SpeechProcessingError):
    """Raised when the ASR service does not respond within the timeout."""

    def __init__(self, timeout_seconds: float):
        super().__init__(
            detail=f"ASR service timed out after {timeout_seconds:.1f}s."
        )
