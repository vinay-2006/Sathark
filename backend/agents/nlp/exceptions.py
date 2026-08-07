# =============================================================================
# agents.nlp.exceptions — NLP Agent exception hierarchy
# =============================================================================

from __future__ import annotations

from utils.exceptions import AgentProcessingError

_AGENT = "NLPAgent"


class NLPProcessingError(AgentProcessingError):
    """Base exception for all NLP Agent failures."""

    def __init__(self, detail: str = ""):
        super().__init__(agent_name=_AGENT, detail=detail)


class EmptyTextError(NLPProcessingError):
    """Raised when the input text is empty or whitespace-only."""

    def __init__(self):
        super().__init__(detail="Input text is empty or missing.")


class PromptLoadError(NLPProcessingError):
    """Raised when the system prompt template cannot be loaded from disk."""

    def __init__(self, path: str, reason: str = ""):
        super().__init__(
            detail=f"Failed to load prompt from '{path}'. {reason}".strip()
        )


class GroqInferenceError(NLPProcessingError):
    """Raised when the Groq API call fails."""

    def __init__(self, detail: str = ""):
        super().__init__(
            detail=f"Groq inference failed. {detail}".strip()
        )


class JSONParseError(NLPProcessingError):
    """Raised when the LLM response is not valid JSON.  Maps to HTTP 500."""

    def __init__(self, raw_response: str = ""):
        super().__init__(
            detail=f"LLM returned invalid JSON. Response: {raw_response[:200]}"
        )
        self.status_code = 500


class TriageValidationError(NLPProcessingError):
    """Raised when parsed JSON fails schema validation.  Maps to HTTP 422."""

    def __init__(self, detail: str = ""):
        super().__init__(
            detail=f"Triage output validation failed. {detail}".strip()
        )
        self.status_code = 422
