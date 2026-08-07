# =============================================================================
# agents.speech.schemas — Pydantic models for Speech Agent I/O
# =============================================================================
# Structured input / output contracts for the SpeechAgent.process() method.
# =============================================================================

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class InputType(str, Enum):
    """Modality of the raw complaint input."""

    VOICE = "VOICE"
    TEXT = "TEXT"


class SpeechInput(BaseModel):
    """
    Validated input payload for ``SpeechAgent.process()``.

    For VOICE inputs, ``audio_data`` must be provided.
    For TEXT  inputs, ``text`` must be provided.
    """

    audio_data: Optional[bytes] = Field(
        None,
        description="Raw audio bytes (required when input_type is VOICE).",
        exclude=True,  # Exclude from JSON serialisation (binary)
    )
    mime_type: str = Field(
        "audio/wav",
        description="MIME type of the audio file (e.g. audio/wav, audio/mp3, audio/ogg).",
    )
    text: Optional[str] = Field(
        None,
        max_length=10_000,
        description="Raw text input (required when input_type is TEXT).",
    )
    input_type: InputType = Field(
        InputType.VOICE,
        description="Whether the input is voice audio or plain text.",
    )
    language_hint: Optional[str] = Field(
        None,
        max_length=10,
        description="Optional ISO 639-1 hint for the source language.",
    )


class SpeechOutput(BaseModel):
    """
    Structured result returned by ``SpeechAgent.process()``.

    Matches the exact schema required by the user specification:
    ```json
    {
        "transcript": "...",
        "detected_language": "...",
        "english_translation": "...",
        "confidence": 0.93,
        "input_type": "VOICE"
    }
    ```
    """

    transcript: str = Field(
        ...,
        description="Raw transcript produced by ASR (or the original text for TEXT input).",
    )
    detected_language: str = Field(
        ...,
        description="ISO 639-1 code of the detected source language.",
    )
    english_translation: str = Field(
        ...,
        description="English translation of the transcript (same as transcript if already English).",
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Combined confidence score (ASR × language detection × translation).",
    )
    input_type: InputType = Field(
        ...,
        description="Whether the original input was VOICE or TEXT.",
    )
