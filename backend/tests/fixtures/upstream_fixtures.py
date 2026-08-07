import uuid
import pytest
from agents.triage.adapters import (
    NLPInput,
    NLPOutput,
    CVInput,
    CVOutput,
    DuplicateInput,
    DuplicateOutput,
)


@pytest.fixture
def static_nlp_output_fixture() -> NLPOutput:
    """Static contract fixture for documented NLP Agent Output."""
    return NLPOutput(
        severity="HIGH",
        entities=["Hospital Entrance"],
        landmarks=["City Hospital"],
        keywords=["Accident", "Emergency"],
        summary="Major collision blocking hospital access route.",
        confidence=0.96,
    )


@pytest.fixture
def static_cv_output_fixture() -> CVOutput:
    """Static contract fixture for documented CV Agent Output."""
    return CVOutput(
        detected_object="Deep Pothole",
        confidence=0.92,
        visual_severity=85.0,
    )


@pytest.fixture
def static_duplicate_output_fixture() -> DuplicateOutput:
    """Static contract fixture for documented Duplicate Agent Output."""
    return DuplicateOutput(
        is_duplicate=True,
        matched_incident_id=uuid.UUID("11111111-2222-3333-4444-555555555555"),
        similarity_score=0.88,
    )


@pytest.fixture
def raw_evidence_dict_fixture() -> dict:
    """Static raw evidence dictionary matching upstream producer fields."""
    return {
        "severity": "CRITICAL",
        "landmarks": ["St. Jude School"],
        "keywords": ["Children", "Dangerous"],
        "visual_severity": 95.0,
        "confidence": 0.94,
        "cv_confidence": 0.90,
    }
