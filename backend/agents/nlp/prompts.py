# =============================================================================
# agents.nlp.prompts — Prompt loader
# =============================================================================
# Loads the system prompt from backend/prompts/templates/triage_prompt.md
# at call time — never hardcoded.
# =============================================================================

from __future__ import annotations

from pathlib import Path

from agents.nlp.exceptions import PromptLoadError

# Path to the prompt template relative to backend root
_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
_TRIAGE_PROMPT_PATH = _BACKEND_DIR / "prompts" / "templates" / "triage_prompt.md"


def load_triage_prompt() -> str:
    """
    Read and return the triage system prompt from disk.

    Returns:
        The full prompt text as a string.

    Raises:
        PromptLoadError: If the file does not exist or cannot be read.
    """
    try:
        return _TRIAGE_PROMPT_PATH.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        raise PromptLoadError(
            path=str(_TRIAGE_PROMPT_PATH),
            reason="File not found.",
        )
    except Exception as exc:
        raise PromptLoadError(
            path=str(_TRIAGE_PROMPT_PATH),
            reason=str(exc),
        ) from exc
