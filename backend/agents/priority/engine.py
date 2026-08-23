from datetime import datetime, timezone
from typing import Optional
from agents.priority.constants import PRIORITY_THRESHOLDS, PriorityEngineConfig
from agents.priority.schemas import (
    PriorityInput,
    PriorityOutput,
    FactorBreakdown,
    ConfidenceMetadata,
)
from agents.priority.factors import (
    calc_severity,
    calc_public_impact,
    calc_duplicate_growth,
    calc_aging,
    calc_critical_infrastructure,
    calc_citizen_signals,
    calc_visual_severity,
)


class PriorityEngine:
    def __init__(self, config: Optional[PriorityEngineConfig] = None):
        self.config = config or PriorityEngineConfig()

    def calculate(self, input_data: PriorityInput, now: Optional[datetime] = None) -> PriorityOutput:
        current_time = now or datetime.now(timezone.utc)

        # Evaluate all 7 Scored Factors
        fb_severity = calc_severity(input_data.severity_evidence, self.config)
        fb_public_impact = calc_public_impact(input_data.public_impact_evidence, self.config)
        fb_duplicate_growth = calc_duplicate_growth(input_data.duplicate_growth_evidence, self.config)
        fb_aging = calc_aging(input_data.created_at, input_data.category, current_time, self.config)
        fb_infra = calc_critical_infrastructure(input_data.infrastructure_evidence, self.config)
        fb_signals = calc_citizen_signals(input_data.citizen_signals_evidence, self.config)
        fb_visual = calc_visual_severity(input_data.visual_severity_evidence, self.config)

        factors = [
            fb_severity,
            fb_public_impact,
            fb_duplicate_growth,
            fb_aging,
            fb_infra,
            fb_signals,
            fb_visual,
        ]

        # Apply explicitly configured factor weights only.
        # No fallback, no equal-weight averaging, no invented weighting.
        weights_configured = self.config.factor_weights is not None

        if weights_configured:
            weights = self.config.factor_weights
            final_score = 0.0
            for f in factors:
                w = weights.get(f.factor_name, 0.0)
                f.weighted_contribution = f.raw_score * w
                final_score += f.weighted_contribution
        else:
            # Weights not configured — do not invent weights.
            # Raw scores are preserved in factor_breakdown for transparency.
            final_score = 0.0
            for f in factors:
                f.weighted_contribution = 0.0

        final_score = min(100.0, max(0.0, final_score))

        # Map score to Priority Level using PRD thresholds
        priority_level = "LOW"
        for min_val, max_val, level in PRIORITY_THRESHOLDS:
            if min_val <= final_score <= max_val:
                priority_level = level
                break

        # Confidence Metadata (informational only — never affects final_score or priority_level)
        nlp_conf = input_data.nlp_confidence
        cv_conf = input_data.cv_confidence

        conf_summary_parts = []
        if nlp_conf is not None:
            conf_summary_parts.append(f"NLP confidence: {nlp_conf:.2f}")
        if cv_conf is not None:
            conf_summary_parts.append(f"CV confidence: {cv_conf:.2f}")

        conf_summary = ", ".join(conf_summary_parts) if conf_summary_parts else "No NLP/CV confidence metadata supplied"

        confidence_meta = ConfidenceMetadata(
            nlp_confidence=nlp_conf,
            cv_confidence=cv_conf,
            summary=conf_summary,
        )

        evidence_snapshot = {
            "incident_id": str(input_data.incident_id),
            "category": input_data.category,
            "created_at": input_data.created_at.isoformat() if input_data.created_at else None,
            "severity_evidence": input_data.severity_evidence,
            "public_impact_evidence": input_data.public_impact_evidence,
            "duplicate_growth_evidence": input_data.duplicate_growth_evidence,
            "infrastructure_evidence": input_data.infrastructure_evidence,
            "citizen_signals_evidence": input_data.citizen_signals_evidence,
            "visual_severity_evidence": input_data.visual_severity_evidence,
            "nlp_confidence": input_data.nlp_confidence,
            "cv_confidence": input_data.cv_confidence,
        }

        return PriorityOutput(
            final_score=round(final_score, 2),
            priority_level=priority_level,
            weights_configured=weights_configured,
            confidence_metadata=confidence_meta,
            factor_breakdown=factors,
            evidence_snapshot=evidence_snapshot,
        )
