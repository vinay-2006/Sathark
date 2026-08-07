from typing import Optional, Any, Union
from uuid import UUID
from pydantic import BaseModel, Field


# -------------------------------------------------------------------
# Upstream Confirmed DTO Input / Output Schemas
# -------------------------------------------------------------------

class NLPInput(BaseModel):
    """Documented NLP Agent Input Contract."""
    text: str
    category: Optional[str] = None


class NLPOutput(BaseModel):
    """Documented NLP Agent Output Contract."""
    severity: str
    entities: list[str] = Field(default_factory=list)
    landmarks: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    summary: str = ""
    confidence: float


class CVInput(BaseModel):
    """Documented CV Agent Input Contract."""
    image_path: str
    category: Optional[str] = None


class CVOutput(BaseModel):
    """Documented CV Agent Output Contract."""
    detected_object: str
    confidence: float
    visual_severity: Union[float, str]


class DuplicateInput(BaseModel):
    """Documented Duplicate Agent Input Contract."""
    complaint_id: UUID
    location_lat: float
    location_lng: float
    category: str
    text_embedding: list[float] = Field(default_factory=list)


class DuplicateOutput(BaseModel):
    """Documented Duplicate Agent Output Contract."""
    is_duplicate: bool = False
    matched_incident_id: Optional[UUID] = None
    similarity_score: Optional[float] = None


# Alias classes for backwards compatibility
UpstreamNLPOutput = NLPOutput
UpstreamCVOutput = CVOutput
UpstreamDuplicateOutput = DuplicateOutput


# -------------------------------------------------------------------
# Upstream Output Adapter Functions
# -------------------------------------------------------------------

def adapt_nlp_output(nlp_output: NLPOutput) -> dict[str, Any]:
    """
    Map documented NLP output into Incident.evidence_data contract keys:
      severity -> severity_evidence
      landmarks/entities -> infrastructure_evidence
      keywords -> citizen_signals_evidence
      confidence -> nlp_confidence
    Summary is not mapped as no downstream Priority factor consumes summary text.
    """
    evidence: dict[str, Any] = {}
    if nlp_output.severity:
        evidence["severity_evidence"] = nlp_output.severity
    if nlp_output.landmarks or nlp_output.entities:
        evidence["infrastructure_evidence"] = list(set((nlp_output.landmarks or []) + (nlp_output.entities or [])))
    if nlp_output.keywords:
        evidence["citizen_signals_evidence"] = nlp_output.keywords
    if nlp_output.confidence is not None:
        evidence["nlp_confidence"] = nlp_output.confidence
    return evidence


def adapt_cv_output(cv_output: CVOutput) -> dict[str, Any]:
    """
    Map documented CV output into Incident.evidence_data contract keys:
      visual_severity -> visual_severity_evidence (supports float & str)
      confidence -> cv_confidence
    """
    evidence: dict[str, Any] = {}
    if cv_output.visual_severity is not None:
        evidence["visual_severity_evidence"] = cv_output.visual_severity
    if cv_output.confidence is not None:
        evidence["cv_confidence"] = cv_output.confidence
    return evidence


def adapt_duplicate_output(dup_output: DuplicateOutput) -> dict[str, Any]:
    """
    Map documented Duplicate Detection output into Incident.evidence_data contract keys:
      is_duplicate -> duplicate decision info
      matched_incident_id -> target incident when present
      similarity_score -> preserved as raw upstream data without converting to growth score/rate/count deltas.
    Note: Mapping single-complaint similarity_score -> aggregate duplicate_growth_evidence is explicitly TBD.
    """
    evidence: dict[str, Any] = {}
    if dup_output.similarity_score is not None:
        evidence["raw_similarity_score"] = dup_output.similarity_score
    return evidence
