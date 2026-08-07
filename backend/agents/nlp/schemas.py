# =============================================================================
# agents.nlp.schemas — Pydantic models for Triage API I/O
# =============================================================================
# Input:  description + category
# Output: severity, entities, landmarks, keywords, summary
#
# Validation rules (from user spec):
#   422 if severity missing, summary missing,
#        entities/landmarks/keywords not lists.
#   Allowed severity: Low | Medium | High
# =============================================================================

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class TriageInput(BaseModel):
    """Request body for POST /triage."""

    description: str = Field(
        ...,
        min_length=1,
        max_length=10_000,
        description="Citizen complaint description text.",
    )
    category: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Citizen-selected complaint category.",
    )


class TriageOutput(BaseModel):
    """
    Validated response from the NLP triage agent.

    Every field is mandatory.  Severity is constrained to Low | Medium | High.
    entities, landmarks, and keywords must be lists of strings.
    """

    severity: Literal["Low", "Medium", "High"] = Field(
        ...,
        description="Severity level: Low | Medium | High.",
    )
    entities: list[str] = Field(
        ...,
        description="Named entities (organisations, departments, people).",
    )
    landmarks: list[str] = Field(
        ...,
        description="Places, landmarks, roads, or geographic locations.",
    )
    keywords: list[str] = Field(
        ...,
        description="3–6 important keywords capturing the core issue.",
    )
    summary: str = Field(
        ...,
        min_length=1,
        description="Concise one-sentence summary for officer dashboard.",
    )

    @field_validator("entities", "landmarks", "keywords", mode="before")
    @classmethod
    def _must_be_list(cls, v: object, info) -> list:
        if not isinstance(v, list):
            raise ValueError(f"{info.field_name} must be a list")
        return v
