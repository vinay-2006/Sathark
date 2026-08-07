import uuid
import pytest
from datetime import datetime, timedelta, timezone

from agents.priority.engine import PriorityEngine
from agents.priority.constants import PriorityEngineConfig
from agents.priority.schemas import PriorityInput


def _severity_only_config() -> PriorityEngineConfig:
    """Config with all weight on severity — used when testing severity-only inputs."""
    return PriorityEngineConfig(
        factor_weights={
            "severity": 1.0,
            "public_impact": 0.0,
            "duplicate_growth": 0.0,
            "aging": 0.0,
            "critical_infrastructure": 0.0,
            "citizen_signals": 0.0,
            "visual_severity": 0.0,
        },
        severity_score_map={"CRITICAL": 100.0, "HIGH": 75.0, "MEDIUM": 50.0, "LOW": 25.0},
    )


def _full_test_config() -> PriorityEngineConfig:
    """Fully explicit config for multi-factor tests."""
    return PriorityEngineConfig(
        factor_weights={
            "severity": 1.0,
            "public_impact": 1.0,
            "duplicate_growth": 1.0,
            "aging": 1.0,
            "critical_infrastructure": 1.0,
            "citizen_signals": 1.0,
            "visual_severity": 1.0,
        },
        severity_score_map={"CRITICAL": 100.0, "HIGH": 75.0, "MEDIUM": 50.0, "LOW": 25.0},
        public_impact_score_map={"HIGH": 100.0, "MEDIUM": 50.0, "LOW": 25.0},
        infrastructure_tier_scores={"HIGH": 100.0, "MEDIUM": 50.0},
        default_aging_max_hours=24.0,
        duplicate_growth_scale=10.0,
        citizen_signal_score_per_signal=25.0,
    )


# ── Missing evidence / unconfigured ──────────────────────────────────────────

def test_missing_evidence_all_factors():
    """Missing evidence must contribute 0 and state 'insufficient evidence'."""
    engine = PriorityEngine(config=PriorityEngineConfig())
    now = datetime.now(timezone.utc)
    p_input = PriorityInput(
        incident_id=uuid.uuid4(),
        category="Roads",
        created_at=now,
    )

    output = engine.calculate(p_input, now=now)

    assert output.final_score == 0.0
    assert output.priority_level == "LOW"
    assert output.weights_configured is False

    for fb in output.factor_breakdown:
        assert fb.raw_score == 0.0
        assert fb.weighted_contribution == 0.0
        assert fb.has_evidence is False
        assert "insufficient evidence" in fb.reason.lower()


def test_unconfigured_weights_never_trigger_equal_weighting():
    """When factor_weights is None, final_score must be 0 regardless of evidence.
    No equal-weight fallback is allowed."""
    config = PriorityEngineConfig(
        severity_score_map={"CRITICAL": 100.0, "HIGH": 75.0, "MEDIUM": 50.0, "LOW": 25.0},
        # factor_weights intentionally omitted
    )
    engine = PriorityEngine(config=config)
    now = datetime.now(timezone.utc)
    p_input = PriorityInput(
        incident_id=uuid.uuid4(),
        created_at=now,
        severity_evidence="CRITICAL",
        visual_severity_evidence=90.0,
    )
    output = engine.calculate(p_input, now=now)

    # Factors evaluated raw scores but NO weighted contribution
    fb_sev = next(f for f in output.factor_breakdown if f.factor_name == "severity")
    assert fb_sev.raw_score == 100.0
    assert fb_sev.weighted_contribution == 0.0

    fb_vis = next(f for f in output.factor_breakdown if f.factor_name == "visual_severity")
    assert fb_vis.raw_score == 90.0
    assert fb_vis.weighted_contribution == 0.0

    assert output.final_score == 0.0
    assert output.priority_level == "LOW"
    assert output.weights_configured is False


def test_unconfigured_numeric_rules_do_not_invent_scores():
    """Factors with evidence but no configured scoring parameters return 0."""
    config = PriorityEngineConfig(
        factor_weights={
            "severity": 1.0,
            "public_impact": 1.0,
            "duplicate_growth": 1.0,
            "aging": 1.0,
            "critical_infrastructure": 1.0,
            "citizen_signals": 1.0,
            "visual_severity": 1.0,
        },
        # All score maps / scales intentionally omitted
    )
    engine = PriorityEngine(config=config)
    now = datetime.now(timezone.utc)
    p_input = PriorityInput(
        incident_id=uuid.uuid4(),
        created_at=now - timedelta(hours=5),
        severity_evidence="CRITICAL",
        infrastructure_evidence=["City Hospital"],
        citizen_signals_evidence=["Accident"],
    )
    output = engine.calculate(p_input, now=now)
    assert output.final_score == 0.0
    for fb in output.factor_breakdown:
        assert fb.raw_score == 0.0
        assert fb.has_evidence is False
        assert "insufficient evidence" in fb.reason.lower()


# ── Individual factor tests ──────────────────────────────────────────────────

def test_severity_factor():
    """Severity factor uses stored NLP/CV severity evidence."""
    engine = PriorityEngine(config=_severity_only_config())
    now = datetime.now(timezone.utc)

    for level, expected_score in [("CRITICAL", 100.0), ("HIGH", 75.0), ("MEDIUM", 50.0), ("LOW", 25.0)]:
        p_input = PriorityInput(incident_id=uuid.uuid4(), created_at=now, severity_evidence=level)
        output = engine.calculate(p_input, now=now)
        fb = next(f for f in output.factor_breakdown if f.factor_name == "severity")
        assert fb.raw_score == expected_score
        assert fb.has_evidence is True
        assert output.weights_configured is True


def test_structured_public_impact_factor():
    """Public impact consumes structured Triage evidence only."""
    config = PriorityEngineConfig(
        factor_weights={"severity": 0.0, "public_impact": 1.0, "duplicate_growth": 0.0,
                        "aging": 0.0, "critical_infrastructure": 0.0, "citizen_signals": 0.0,
                        "visual_severity": 0.0},
        public_impact_score_map={"HIGH": 100.0, "MEDIUM": 50.0, "LOW": 25.0},
    )
    engine = PriorityEngine(config=config)
    now = datetime.now(timezone.utc)

    # Numeric score in evidence
    p_input = PriorityInput(
        incident_id=uuid.uuid4(), created_at=now,
        public_impact_evidence={"score": 90.0},
    )
    output = engine.calculate(p_input, now=now)
    fb = next(f for f in output.factor_breakdown if f.factor_name == "public_impact")
    assert fb.raw_score == 90.0
    assert fb.has_evidence is True

    # Impact level string using public_impact_score_map
    p_input.public_impact_evidence = {"impact_level": "HIGH"}
    output = engine.calculate(p_input, now=now)
    fb = next(f for f in output.factor_breakdown if f.factor_name == "public_impact")
    assert fb.raw_score == 100.0

    # Missing
    p_input.public_impact_evidence = None
    output = engine.calculate(p_input, now=now)
    fb = next(f for f in output.factor_breakdown if f.factor_name == "public_impact")
    assert fb.raw_score == 0.0
    assert fb.has_evidence is False


def test_public_impact_does_not_use_severity_map():
    """Public impact with impact_level must NOT fall back to severity_score_map."""
    config = PriorityEngineConfig(
        factor_weights={"severity": 0.0, "public_impact": 1.0, "duplicate_growth": 0.0,
                        "aging": 0.0, "critical_infrastructure": 0.0, "citizen_signals": 0.0,
                        "visual_severity": 0.0},
        severity_score_map={"HIGH": 75.0, "MEDIUM": 50.0, "LOW": 25.0},
        # public_impact_score_map intentionally omitted
    )
    engine = PriorityEngine(config=config)
    now = datetime.now(timezone.utc)
    p_input = PriorityInput(
        incident_id=uuid.uuid4(), created_at=now,
        public_impact_evidence={"impact_level": "HIGH"},
    )
    output = engine.calculate(p_input, now=now)
    fb = next(f for f in output.factor_breakdown if f.factor_name == "public_impact")

    # Must NOT resolve via severity_score_map
    assert fb.raw_score == 0.0
    assert fb.has_evidence is False
    assert "insufficient evidence" in fb.reason.lower()


def test_duplicate_growth_factor():
    """Duplicate growth consumes stored growth evidence. complaint_count alone is insufficient."""
    config = PriorityEngineConfig(
        factor_weights={"severity": 0.0, "public_impact": 0.0, "duplicate_growth": 1.0,
                        "aging": 0.0, "critical_infrastructure": 0.0, "citizen_signals": 0.0,
                        "visual_severity": 0.0},
        duplicate_growth_scale=10.0,
    )
    engine = PriorityEngine(config=config)
    now = datetime.now(timezone.utc)

    p_input = PriorityInput(
        incident_id=uuid.uuid4(), created_at=now,
        duplicate_growth_evidence={"growth_rate": 5.0, "previous_count": 2, "current_count": 7},
    )
    output = engine.calculate(p_input, now=now)
    fb = next(f for f in output.factor_breakdown if f.factor_name == "duplicate_growth")
    assert fb.raw_score == 50.0
    assert fb.has_evidence is True

    # Missing
    p_input.duplicate_growth_evidence = None
    output = engine.calculate(p_input, now=now)
    fb = next(f for f in output.factor_breakdown if f.factor_name == "duplicate_growth")
    assert fb.raw_score == 0.0
    assert fb.has_evidence is False


def test_dynamic_aging_factor():
    """Aging is calculated dynamically from now - created_at with configurable parameters."""
    config = PriorityEngineConfig(
        factor_weights={"severity": 0.0, "public_impact": 0.0, "duplicate_growth": 0.0,
                        "aging": 1.0, "critical_infrastructure": 0.0, "citizen_signals": 0.0,
                        "visual_severity": 0.0},
        default_aging_max_hours=24.0,
    )
    engine = PriorityEngine(config=config)
    now = datetime.now(timezone.utc)
    created_at = now - timedelta(hours=12)

    p_input = PriorityInput(incident_id=uuid.uuid4(), category="Roads", created_at=created_at)
    output = engine.calculate(p_input, now=now)
    fb = next(f for f in output.factor_breakdown if f.factor_name == "aging")
    assert fb.raw_score == pytest.approx(50.0, abs=0.1)
    assert fb.has_evidence is True


def test_critical_infrastructure_tiers():
    """Hospital/School = HIGH tier; Railway Station/Main Road = MEDIUM tier."""
    config = PriorityEngineConfig(
        factor_weights={"severity": 0.0, "public_impact": 0.0, "duplicate_growth": 0.0,
                        "aging": 0.0, "critical_infrastructure": 1.0, "citizen_signals": 0.0,
                        "visual_severity": 0.0},
        infrastructure_tier_scores={"HIGH": 100.0, "MEDIUM": 50.0},
    )
    engine = PriorityEngine(config=config)
    now = datetime.now(timezone.utc)

    for entity, expected in [("City Hospital", 100.0), ("St. Jude School", 100.0),
                              ("Central Railway Station", 50.0), ("MG Main Road", 50.0)]:
        p_input = PriorityInput(incident_id=uuid.uuid4(), created_at=now, infrastructure_evidence=[entity])
        output = engine.calculate(p_input, now=now)
        fb = next(f for f in output.factor_breakdown if f.factor_name == "critical_infrastructure")
        assert fb.raw_score == expected, f"Failed for {entity}"
        assert fb.has_evidence is True


def test_citizen_signals_factor():
    """Consumes stored structured signals."""
    config = PriorityEngineConfig(
        factor_weights={"severity": 0.0, "public_impact": 0.0, "duplicate_growth": 0.0,
                        "aging": 0.0, "critical_infrastructure": 0.0, "citizen_signals": 1.0,
                        "visual_severity": 0.0},
        citizen_signal_score_per_signal=25.0,
    )
    engine = PriorityEngine(config=config)
    now = datetime.now(timezone.utc)

    p_input = PriorityInput(
        incident_id=uuid.uuid4(), created_at=now,
        citizen_signals_evidence=["Accident", "Emergency"],
    )
    output = engine.calculate(p_input, now=now)
    fb = next(f for f in output.factor_breakdown if f.factor_name == "citizen_signals")
    assert fb.raw_score == 50.0
    assert fb.has_evidence is True


def test_visual_severity_cv_schema_variants():
    """Consumes stored CV output (numeric score, label string, output dict)."""
    config = PriorityEngineConfig(
        factor_weights={"severity": 0.0, "public_impact": 0.0, "duplicate_growth": 0.0,
                        "aging": 0.0, "critical_infrastructure": 0.0, "citizen_signals": 0.0,
                        "visual_severity": 1.0},
        severity_score_map={"HIGH": 75.0, "CRITICAL": 100.0, "MEDIUM": 50.0, "LOW": 25.0},
    )
    engine = PriorityEngine(config=config)
    now = datetime.now(timezone.utc)

    # Numeric float
    p_input = PriorityInput(incident_id=uuid.uuid4(), created_at=now, visual_severity_evidence=85.0)
    fb = next(f for f in engine.calculate(p_input, now=now).factor_breakdown if f.factor_name == "visual_severity")
    assert fb.raw_score == 85.0

    # String label
    p_input.visual_severity_evidence = "HIGH"
    fb = next(f for f in engine.calculate(p_input, now=now).factor_breakdown if f.factor_name == "visual_severity")
    assert fb.raw_score == 75.0

    # Dict CV schema
    p_input.visual_severity_evidence = {"visual_severity": 95.0}
    fb = next(f for f in engine.calculate(p_input, now=now).factor_breakdown if f.factor_name == "visual_severity")
    assert fb.raw_score == 95.0


# ── Confidence neutrality ────────────────────────────────────────────────────

def test_confidence_neutrality():
    """Evidence confidence is informational metadata and NEVER modifies score or priority."""
    engine = PriorityEngine(config=_severity_only_config())
    now = datetime.now(timezone.utc)

    base = PriorityInput(incident_id=uuid.uuid4(), created_at=now, severity_evidence="HIGH")

    out1 = engine.calculate(base, now=now)

    base.nlp_confidence = 0.1
    base.cv_confidence = 0.1
    out2 = engine.calculate(base, now=now)

    base.nlp_confidence = 0.99
    base.cv_confidence = 0.99
    out3 = engine.calculate(base, now=now)

    assert out1.final_score == out2.final_score == out3.final_score == 75.0
    assert out1.priority_level == out2.priority_level == out3.priority_level == "HIGH"
    assert out3.confidence_metadata.nlp_confidence == 0.99
    assert out3.confidence_metadata.cv_confidence == 0.99


# ── PRD thresholds ───────────────────────────────────────────────────────────

def test_priority_thresholds_boundaries():
    """0-30 LOW, 31-60 MEDIUM, 61-85 HIGH, 86-100 CRITICAL."""
    engine = PriorityEngine(config=_severity_only_config())
    now = datetime.now(timezone.utc)
    p_input = PriorityInput(incident_id=uuid.uuid4(), created_at=now)

    for level, expected_priority in [("LOW", "LOW"), ("MEDIUM", "MEDIUM"),
                                      ("HIGH", "HIGH"), ("CRITICAL", "CRITICAL")]:
        p_input.severity_evidence = level
        assert engine.calculate(p_input, now=now).priority_level == expected_priority
