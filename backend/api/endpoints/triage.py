# =============================================================================
# api.endpoints.triage — POST /triage endpoint
# =============================================================================
# Accepts a complaint description + category, runs ONE Groq inference,
# returns structured triage output.
#
# Error mapping:
#   JSONParseError         → HTTP 500
#   TriageValidationError  → HTTP 422
#   GroqInferenceError     → HTTP 502
#   EmptyTextError         → HTTP 400
# =============================================================================

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from loguru import logger
from pydantic import ValidationError

from agents.nlp.agent import NLPAgent
from agents.nlp.exceptions import (
    EmptyTextError,
    GroqInferenceError,
    JSONParseError,
    NLPProcessingError,
    PromptLoadError,
    TriageValidationError,
)
from agents.nlp.groq_provider import GroqProvider
from agents.nlp.schemas import TriageInput, TriageOutput

router = APIRouter()

# Lazily initialised singleton — created on first request
_agent: NLPAgent | None = None


def _get_agent() -> NLPAgent:
    """Return the singleton NLPAgent, creating it on first call."""
    global _agent
    if _agent is None:
        _agent = NLPAgent(provider=GroqProvider())
    return _agent


@router.post(
    "",
    response_model=TriageOutput,
    summary="Triage a civic complaint",
    description=(
        "Accepts a complaint description and category, performs a single "
        "Groq Llama-3.1-8B-Instant inference, and returns structured "
        "triage output (severity, entities, landmarks, keywords, summary)."
    ),
    responses={
        200: {"description": "Triage completed successfully."},
        400: {"description": "Empty or missing description."},
        422: {"description": "LLM output failed schema validation."},
        500: {"description": "LLM returned unparseable JSON."},
        502: {"description": "Groq API call failed."},
    },
)
async def triage_complaint(body: TriageInput) -> TriageOutput:
    """
    POST /triage

    1. Receive description + category.
    2. Load system prompt from prompts/templates/triage_prompt.md.
    3. Send ONE request to Groq Llama-3.1-8B-Instant.
    4. Force JSON output.
    5. Parse and validate the JSON.
    6. Return validated result.
    """
    agent = _get_agent()

    try:
        result = await agent.triage(
            description=body.description,
            category=body.category,
        )
        return result

    except EmptyTextError as exc:
        logger.warning("Triage rejected — empty text")
        raise HTTPException(status_code=400, detail=exc.message)

    except PromptLoadError as exc:
        logger.error("Triage failed — prompt load error: {err}", err=exc.message)
        raise HTTPException(status_code=500, detail=exc.message)

    except JSONParseError as exc:
        logger.error("Triage failed — JSON parse error")
        raise HTTPException(status_code=500, detail=exc.message)

    except TriageValidationError as exc:
        logger.error("Triage failed — validation error: {err}", err=exc.message)
        raise HTTPException(status_code=422, detail=exc.message)

    except GroqInferenceError as exc:
        logger.error("Triage failed — Groq API error: {err}", err=exc.message)
        raise HTTPException(status_code=502, detail=exc.message)

    except NLPProcessingError as exc:
        logger.error("Triage failed — NLP error: {err}", err=exc.message)
        raise HTTPException(status_code=500, detail=exc.message)

    except ValidationError as exc:
        logger.error("Triage failed — input validation: {err}", err=str(exc))
        raise HTTPException(status_code=422, detail=str(exc))
