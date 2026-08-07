from datetime import datetime, timezone
from typing import Optional, Any, Union
from agents.priority.constants import (
    INFRASTRUCTURE_HIGH_TIER,
    INFRASTRUCTURE_MEDIUM_TIER,
    CITIZEN_SIGNALS_PRD,
    PriorityEngineConfig,
)
from agents.priority.schemas import FactorBreakdown


def calc_severity(
    severity_evidence: Optional[str],
    config: PriorityEngineConfig,
) -> FactorBreakdown:
    if not severity_evidence or not config.severity_score_map:
        reason = (
            "insufficient evidence: severity score mapping not configured"
            if severity_evidence
            else "insufficient evidence: no severity evidence stored"
        )
        return FactorBreakdown(
            factor_name="severity",
            raw_score=0.0,
            weighted_contribution=0.0,
            evidence_used=severity_evidence,
            reason=reason,
            has_evidence=False,
        )

    sev_upper = severity_evidence.upper().strip()
    if sev_upper in config.severity_score_map:
        score = float(config.severity_score_map[sev_upper])
        return FactorBreakdown(
            factor_name="severity",
            raw_score=score,
            weighted_contribution=0.0,
            evidence_used=severity_evidence,
            reason=f"Stored severity level '{sev_upper}' mapped to score {score}",
            has_evidence=True,
        )

    return FactorBreakdown(
        factor_name="severity",
        raw_score=0.0,
        weighted_contribution=0.0,
        evidence_used=severity_evidence,
        reason=f"insufficient evidence: unknown severity value '{severity_evidence}'",
        has_evidence=False,
    )


def calc_public_impact(
    public_impact_evidence: Optional[dict[str, Any]],
    config: PriorityEngineConfig,
) -> FactorBreakdown:
    if not public_impact_evidence:
        return FactorBreakdown(
            factor_name="public_impact",
            raw_score=0.0,
            weighted_contribution=0.0,
            evidence_used=None,
            reason="insufficient evidence: no structured public impact evidence stored",
            has_evidence=False,
        )

    # Consume structured Triage evidence only (never infer from category or text)
    if "score" in public_impact_evidence and public_impact_evidence["score"] is not None:
        score = float(public_impact_evidence["score"])
        return FactorBreakdown(
            factor_name="public_impact",
            raw_score=min(100.0, max(0.0, score)),
            weighted_contribution=0.0,
            evidence_used=str(public_impact_evidence),
            reason=f"Structured public impact score of {score} extracted from evidence",
            has_evidence=True,
        )
    elif "impact_level" in public_impact_evidence and public_impact_evidence["impact_level"]:
        level = str(public_impact_evidence["impact_level"]).upper().strip()
        score_map = config.public_impact_score_map
        if score_map and level in score_map:
            score = float(score_map[level])
            return FactorBreakdown(
                factor_name="public_impact",
                raw_score=score,
                weighted_contribution=0.0,
                evidence_used=str(public_impact_evidence),
                reason=f"Structured public impact level '{level}' mapped to score {score}",
                has_evidence=True,
            )

    return FactorBreakdown(
        factor_name="public_impact",
        raw_score=0.0,
        weighted_contribution=0.0,
        evidence_used=str(public_impact_evidence),
        reason="insufficient evidence: structured public impact evidence incomplete or unconfigured",
        has_evidence=False,
    )


def calc_duplicate_growth(
    duplicate_growth_evidence: Optional[dict[str, Any]],
    config: PriorityEngineConfig,
) -> FactorBreakdown:
    if not duplicate_growth_evidence:
        return FactorBreakdown(
            factor_name="duplicate_growth",
            raw_score=0.0,
            weighted_contribution=0.0,
            evidence_used=None,
            reason="insufficient evidence: no duplicate growth evidence stored",
            has_evidence=False,
        )

    # Must use stored growth evidence (previous_count, current_count, time window/rate/growth score)
    # complaint_count alone is insufficient.
    if "growth_score" in duplicate_growth_evidence and duplicate_growth_evidence["growth_score"] is not None:
        score = float(duplicate_growth_evidence["growth_score"])
        return FactorBreakdown(
            factor_name="duplicate_growth",
            raw_score=min(100.0, max(0.0, score)),
            weighted_contribution=0.0,
            evidence_used=str(duplicate_growth_evidence),
            reason=f"Stored duplicate growth score {score} extracted from evidence",
            has_evidence=True,
        )
    elif "growth_rate" in duplicate_growth_evidence and duplicate_growth_evidence["growth_rate"] is not None:
        if config.duplicate_growth_scale is not None:
            rate = float(duplicate_growth_evidence["growth_rate"])
            score = min(100.0, max(0.0, rate * config.duplicate_growth_scale))
            return FactorBreakdown(
                factor_name="duplicate_growth",
                raw_score=score,
                weighted_contribution=0.0,
                evidence_used=str(duplicate_growth_evidence),
                reason=f"Stored duplicate growth rate {rate} evaluated to score {score}",
                has_evidence=True,
            )
    elif "previous_count" in duplicate_growth_evidence and "current_count" in duplicate_growth_evidence:
        if config.duplicate_growth_scale is not None:
            prev = int(duplicate_growth_evidence["previous_count"])
            curr = int(duplicate_growth_evidence["current_count"])
            diff = curr - prev
            if diff > 0:
                score = min(100.0, diff * config.duplicate_growth_scale)
                return FactorBreakdown(
                    factor_name="duplicate_growth",
                    raw_score=score,
                    weighted_contribution=0.0,
                    evidence_used=str(duplicate_growth_evidence),
                    reason=f"Duplicate count increase of {diff} evaluated to score {score}",
                    has_evidence=True,
                )

    return FactorBreakdown(
        factor_name="duplicate_growth",
        raw_score=0.0,
        weighted_contribution=0.0,
        evidence_used=str(duplicate_growth_evidence),
        reason="insufficient evidence: duplicate growth metrics missing or unconfigured",
        has_evidence=False,
    )


def calc_aging(
    created_at: Optional[datetime],
    category: Optional[str],
    now: datetime,
    config: PriorityEngineConfig,
) -> FactorBreakdown:
    if not created_at:
        return FactorBreakdown(
            factor_name="aging",
            raw_score=0.0,
            weighted_contribution=0.0,
            evidence_used=None,
            reason="insufficient evidence: no creation timestamp stored",
            has_evidence=False,
        )

    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)

    age_hours = (now - created_at).total_seconds() / 3600.0
    if age_hours < 0:
        age_hours = 0.0

    max_hours = None
    if config.category_aging_max_hours and category in config.category_aging_max_hours:
        max_hours = config.category_aging_max_hours[category]
    elif config.default_aging_max_hours is not None:
        max_hours = config.default_aging_max_hours

    if max_hours is not None and max_hours > 0:
        score = min(100.0, (age_hours / max_hours) * 100.0)
        return FactorBreakdown(
            factor_name="aging",
            raw_score=score,
            weighted_contribution=0.0,
            evidence_used=f"created_at={created_at.isoformat()}, age={age_hours:.2f}h, max_hours={max_hours}",
            reason=f"Dynamic incident age of {age_hours:.2f}h evaluated against max {max_hours}h to score {score:.2f}",
            has_evidence=True,
        )

    return FactorBreakdown(
        factor_name="aging",
        raw_score=0.0,
        weighted_contribution=0.0,
        evidence_used=f"created_at={created_at.isoformat()}, age={age_hours:.2f}h",
        reason="insufficient evidence: category aging parameters not configured",
        has_evidence=False,
    )


def calc_critical_infrastructure(
    infrastructure_evidence: Optional[list[str]],
    config: PriorityEngineConfig,
) -> FactorBreakdown:
    if not infrastructure_evidence or not config.infrastructure_tier_scores:
        reason = (
            "insufficient evidence: infrastructure tier scores not configured"
            if infrastructure_evidence
            else "insufficient evidence: no critical infrastructure evidence stored"
        )
        return FactorBreakdown(
            factor_name="critical_infrastructure",
            raw_score=0.0,
            weighted_contribution=0.0,
            evidence_used=str(infrastructure_evidence) if infrastructure_evidence else None,
            reason=reason,
            has_evidence=False,
        )

    matched_tier = None
    matched_item = None

    for item in infrastructure_evidence:
        item_clean = item.strip().lower()
        if any(h in item_clean for h in INFRASTRUCTURE_HIGH_TIER):
            matched_tier = "HIGH"
            matched_item = item
            break
        elif any(m in item_clean for m in INFRASTRUCTURE_MEDIUM_TIER) and matched_tier != "HIGH":
            matched_tier = "MEDIUM"
            matched_item = item

    if matched_tier and matched_tier in config.infrastructure_tier_scores:
        score = float(config.infrastructure_tier_scores[matched_tier])
        return FactorBreakdown(
            factor_name="critical_infrastructure",
            raw_score=score,
            weighted_contribution=0.0,
            evidence_used=f"Matched entity '{matched_item}'",
            reason=f"Stored evidence matched PRD {matched_tier} tier infrastructure '{matched_item}' (score {score})",
            has_evidence=True,
        )

    return FactorBreakdown(
        factor_name="critical_infrastructure",
        raw_score=0.0,
        weighted_contribution=0.0,
        evidence_used=str(infrastructure_evidence),
        reason="insufficient evidence: no matching PRD critical infrastructure found in stored evidence",
        has_evidence=False,
    )


def calc_citizen_signals(
    citizen_signals_evidence: Optional[list[str]],
    config: PriorityEngineConfig,
) -> FactorBreakdown:
    if not citizen_signals_evidence or config.citizen_signal_score_per_signal is None:
        reason = (
            "insufficient evidence: citizen signal scoring parameter not configured"
            if citizen_signals_evidence
            else "insufficient evidence: no structured citizen signals evidence stored"
        )
        return FactorBreakdown(
            factor_name="citizen_signals",
            raw_score=0.0,
            weighted_contribution=0.0,
            evidence_used=str(citizen_signals_evidence) if citizen_signals_evidence else None,
            reason=reason,
            has_evidence=False,
        )

    # Consume structured signals only (no raw text keyword NLP)
    matched = [
        sig for sig in citizen_signals_evidence
        if sig.strip().lower() in CITIZEN_SIGNALS_PRD
    ]

    if not matched:
        return FactorBreakdown(
            factor_name="citizen_signals",
            raw_score=0.0,
            weighted_contribution=0.0,
            evidence_used=str(citizen_signals_evidence),
            reason="insufficient evidence: no matching PRD citizen signals found in stored signals",
            has_evidence=False,
        )

    score = min(100.0, len(matched) * float(config.citizen_signal_score_per_signal))
    return FactorBreakdown(
        factor_name="citizen_signals",
        raw_score=score,
        weighted_contribution=0.0,
        evidence_used=", ".join(matched),
        reason=f"Matched {len(matched)} PRD citizen signals ({', '.join(matched)}) to score {score}",
        has_evidence=True,
    )


def calc_visual_severity(
    visual_severity_evidence: Optional[Union[float, int, str, dict[str, Any]]],
    config: PriorityEngineConfig,
) -> FactorBreakdown:
    """
    Consumes stored CV visual severity output directly.
    Handles numeric score, severity label string, or structured CV output dict.
    Never executes CV/YOLO.
    """
    if visual_severity_evidence is None:
        return FactorBreakdown(
            factor_name="visual_severity",
            raw_score=0.0,
            weighted_contribution=0.0,
            evidence_used=None,
            reason="insufficient evidence: no stored CV visual severity output",
            has_evidence=False,
        )

    # 1. Numeric value directly (e.g. 85.0)
    if isinstance(visual_severity_evidence, (int, float)):
        score = min(100.0, max(0.0, float(visual_severity_evidence)))
        return FactorBreakdown(
            factor_name="visual_severity",
            raw_score=score,
            weighted_contribution=0.0,
            evidence_used=f"cv_visual_severity={score}",
            reason=f"Stored CV visual severity numeric score of {score} consumed directly",
            has_evidence=True,
        )

    # 2. String label (e.g. "HIGH", "CRITICAL")
    if isinstance(visual_severity_evidence, str):
        label = visual_severity_evidence.upper().strip()
        score_map = config.severity_score_map
        if score_map and label in score_map:
            score = float(score_map[label])
            return FactorBreakdown(
                factor_name="visual_severity",
                raw_score=score,
                weighted_contribution=0.0,
                evidence_used=f"cv_visual_severity_label='{label}'",
                reason=f"Stored CV visual severity label '{label}' mapped to score {score}",
                has_evidence=True,
            )

    # 3. Dict CV schema (e.g. {"visual_severity": 85.0} or {"visual_severity": "HIGH"} or {"score": 85.0})
    if isinstance(visual_severity_evidence, dict):
        val = (
            visual_severity_evidence.get("visual_severity")
            or visual_severity_evidence.get("score")
            or visual_severity_evidence.get("severity")
        )
        if isinstance(val, (int, float)):
            score = min(100.0, max(0.0, float(val)))
            return FactorBreakdown(
                factor_name="visual_severity",
                raw_score=score,
                weighted_contribution=0.0,
                evidence_used=str(visual_severity_evidence),
                reason=f"Stored CV output score {score} extracted from CV schema",
                has_evidence=True,
            )
        elif isinstance(val, str):
            label = val.upper().strip()
            score_map = config.severity_score_map
            if score_map and label in score_map:
                score = float(score_map[label])
                return FactorBreakdown(
                    factor_name="visual_severity",
                    raw_score=score,
                    weighted_contribution=0.0,
                    evidence_used=str(visual_severity_evidence),
                    reason=f"Stored CV output label '{label}' mapped to score {score}",
                    has_evidence=True,
                )

    return FactorBreakdown(
        factor_name="visual_severity",
        raw_score=0.0,
        weighted_contribution=0.0,
        evidence_used=str(visual_severity_evidence),
        reason="insufficient evidence: CV visual severity evidence unparseable or unconfigured",
        has_evidence=False,
    )
