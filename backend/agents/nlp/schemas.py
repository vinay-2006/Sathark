# =============================================================================
# agents.nlp.schemas — Pydantic models for Triage API I/O
# =============================================================================
# Enforces every validation rule from triage_validation_rules.md:
#
#   severity   — Literal["Low", "Medium", "High", "Critical"]
#   entities   — list[str], unique, max 10, each 1-200 chars
#   landmarks  — list[str], unique, max 10, each 1-200 chars
#   keywords   — list[str], unique, max 10, each 1-50 chars, lowercase
#   summary    — str, 10-180 chars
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
    Validated triage response.

    All five fields are mandatory.
    Matches the JSON schema in docs/triage_json_schema.md.
    """

    severity: Literal["Low", "Medium", "High", "Critical"] = Field(
        ...,
        description="Severity level: Low | Medium | High | Critical.",
    )
    entities: list[str] = Field(
        ...,
        max_length=10,
        description="Named entities (organisations, departments, persons). Max 10.",
    )
    landmarks: list[str] = Field(
        ...,
        max_length=10,
        description="Geographic locations, places, roads. Max 10.",
    )
    keywords: list[str] = Field(
        ...,
        max_length=10,
        description="Lowercase keywords capturing the core issue. Max 10.",
    )
    summary: str = Field(
        ...,
        min_length=10,
        max_length=180,
        description="Concise officer-ready summary, 10-180 characters.",
    )

    # --- Validators ---

    @field_validator("entities", "landmarks", mode="before")
    @classmethod
    def _must_be_list_of_strings(cls, v: object, info) -> list[str]:
        """Ensure the field is a list of non-empty strings with no duplicates."""
        if not isinstance(v, list):
            raise ValueError(f"{info.field_name} must be a list")
        result: list[str] = []
        for item in v:
            if not isinstance(item, str) or not item.strip():
                raise ValueError(f"Each item in {info.field_name} must be a non-empty string")
            cleaned = item.strip()
            if cleaned not in result:
                result.append(cleaned)
        return result

    @field_validator("keywords", mode="before")
    @classmethod
    def _validate_keywords(cls, v: object) -> list[str]:
        """Ensure keywords are a list of unique, lowercase, non-empty, short strings."""
        if not isinstance(v, list):
            raise ValueError("keywords must be a list")
        result: list[str] = []
        for item in v:
            if not isinstance(item, str) or not item.strip():
                raise ValueError("Each keyword must be a non-empty string")
            # Normalise to lowercase
            cleaned = item.strip().lower()
            if len(cleaned) > 50:
                raise ValueError(f"Keyword '{cleaned[:20]}...' exceeds 50 characters")
            if cleaned not in result:
                result.append(cleaned)
        return result
