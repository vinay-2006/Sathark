from typing import Optional, Any
from uuid import UUID
from agents.base import BaseAgent
from agents.triage.schemas import TriageInput, TriageOutput
from agents.triage.adapters import (
    UpstreamNLPOutput,
    UpstreamCVOutput,
    UpstreamDuplicateOutput,
    adapt_nlp_output,
    adapt_cv_output,
    adapt_duplicate_output,
)


class TriageAgent(BaseAgent):
    """
    Triage Orchestration Agent.
    Determines CREATE vs MERGE action based on explicit target incident input/evidence.
    Maps supplied/pre-extracted evidence fields and upstream agent output DTOs into the Incident.evidence_data contract.
    No mock algorithms or invented scoring logic.
    """

    async def process(self, input_data: TriageInput) -> TriageOutput:
        raw_ev = input_data.raw_evidence or {}

        # 1. Determine Action (CREATE vs MERGE)
        target_id: Optional[UUID] = input_data.target_incident_id

        # Support explicit target_incident_id or UpstreamDuplicateOutput match
        if not target_id:
            dup_match = raw_ev.get("duplicate_output") or raw_ev.get("duplicate_match")
            if isinstance(dup_match, UpstreamDuplicateOutput) and dup_match.is_duplicate:
                target_id = dup_match.matched_incident_id
            elif isinstance(dup_match, dict) and dup_match.get("is_duplicate"):
                matched_str = dup_match.get("matched_incident_id")
                if matched_str:
                    try:
                        target_id = UUID(str(matched_str))
                    except (ValueError, TypeError):
                        target_id = None
            elif "target_incident_id" in raw_ev and raw_ev["target_incident_id"]:
                try:
                    target_id = UUID(str(raw_ev["target_incident_id"]))
                except (ValueError, TypeError):
                    target_id = None

        action = "MERGE" if target_id else "CREATE"

        # 2. Map evidence fields into Incident.evidence_data contract keys
        mapped_ev: dict[str, Any] = {}

        # Process strongly-typed upstream objects if present
        if "nlp_output" in raw_ev and isinstance(raw_ev["nlp_output"], UpstreamNLPOutput):
            mapped_ev.update(adapt_nlp_output(raw_ev["nlp_output"]))
        if "cv_output" in raw_ev and isinstance(raw_ev["cv_output"], UpstreamCVOutput):
            mapped_ev.update(adapt_cv_output(raw_ev["cv_output"]))
        if "duplicate_output" in raw_ev and isinstance(raw_ev["duplicate_output"], UpstreamDuplicateOutput):
            mapped_ev.update(adapt_duplicate_output(raw_ev["duplicate_output"]))

        # Severity
        if "severity_evidence" not in mapped_ev:
            if "severity_evidence" in raw_ev:
                mapped_ev["severity_evidence"] = raw_ev["severity_evidence"]
            elif "severity" in raw_ev:
                mapped_ev["severity_evidence"] = raw_ev["severity"]

        # Public Impact
        if "public_impact_evidence" not in mapped_ev:
            if "public_impact_evidence" in raw_ev:
                mapped_ev["public_impact_evidence"] = raw_ev["public_impact_evidence"]
            elif "public_impact" in raw_ev:
                mapped_ev["public_impact_evidence"] = raw_ev["public_impact"]

        # Duplicate Growth
        if "duplicate_growth_evidence" not in mapped_ev:
            if "duplicate_growth_evidence" in raw_ev:
                mapped_ev["duplicate_growth_evidence"] = raw_ev["duplicate_growth_evidence"]
            elif "duplicate_growth" in raw_ev:
                mapped_ev["duplicate_growth_evidence"] = raw_ev["duplicate_growth"]

        # Critical Infrastructure
        if "infrastructure_evidence" not in mapped_ev:
            if "infrastructure_evidence" in raw_ev:
                mapped_ev["infrastructure_evidence"] = raw_ev["infrastructure_evidence"]
            elif "landmarks" in raw_ev:
                mapped_ev["infrastructure_evidence"] = raw_ev["landmarks"]
            elif "entities" in raw_ev:
                mapped_ev["infrastructure_evidence"] = raw_ev["entities"]

        # Citizen Signals
        if "citizen_signals_evidence" not in mapped_ev:
            if "citizen_signals_evidence" in raw_ev:
                mapped_ev["citizen_signals_evidence"] = raw_ev["citizen_signals_evidence"]
            elif "keywords" in raw_ev:
                mapped_ev["citizen_signals_evidence"] = raw_ev["keywords"]
            elif "signals" in raw_ev:
                mapped_ev["citizen_signals_evidence"] = raw_ev["signals"]

        # Visual Severity
        if "visual_severity_evidence" not in mapped_ev:
            if "visual_severity_evidence" in raw_ev:
                mapped_ev["visual_severity_evidence"] = raw_ev["visual_severity_evidence"]
            elif "visual_severity" in raw_ev:
                mapped_ev["visual_severity_evidence"] = raw_ev["visual_severity"]

        # Confidence Metadata
        if "nlp_confidence" not in mapped_ev:
            if "nlp_confidence" in raw_ev:
                mapped_ev["nlp_confidence"] = raw_ev["nlp_confidence"]
            elif "confidence" in raw_ev:
                mapped_ev["nlp_confidence"] = raw_ev["confidence"]

        if "cv_confidence" not in mapped_ev:
            if "cv_confidence" in raw_ev:
                mapped_ev["cv_confidence"] = raw_ev["cv_confidence"]

        # Pass through any remaining keys
        for k, v in raw_ev.items():
            if k not in mapped_ev and k not in ("nlp_output", "cv_output", "duplicate_output") and v is not None:
                mapped_ev[k] = v

        return TriageOutput(
            action=action,
            target_incident_id=target_id,
            mapped_evidence_data=mapped_ev,
        )
