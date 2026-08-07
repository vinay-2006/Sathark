from datetime import datetime
from typing import Optional, Any, Union
from uuid import UUID
from pydantic import BaseModel, Field


class PriorityInput(BaseModel):
    incident_id: UUID
    category: Optional[str] = None
    created_at: datetime

    # 7 Scored Factor Stored Evidence Fields
    severity_evidence: Optional[str] = None
    public_impact_evidence: Optional[dict[str, Any]] = None
    duplicate_growth_evidence: Optional[dict[str, Any]] = None
    infrastructure_evidence: Optional[list[str]] = None
    citizen_signals_evidence: Optional[list[str]] = None
    visual_severity_evidence: Optional[Union[float, int, str, dict[str, Any]]] = None

    # Informational Confidence Metadata (Not Scored)
    nlp_confidence: Optional[float] = None
    cv_confidence: Optional[float] = None


class FactorBreakdown(BaseModel):
    factor_name: str
    raw_score: float
    weighted_contribution: float
    evidence_used: Optional[str] = None
    reason: str
    has_evidence: bool


class ConfidenceMetadata(BaseModel):
    nlp_confidence: Optional[float] = None
    cv_confidence: Optional[float] = None
    summary: str = "Informational confidence metadata"


class PriorityOutput(BaseModel):
    final_score: float
    priority_level: str
    weights_configured: bool
    confidence_metadata: ConfidenceMetadata
    factor_breakdown: list[FactorBreakdown]
    evidence_snapshot: dict[str, Any]
