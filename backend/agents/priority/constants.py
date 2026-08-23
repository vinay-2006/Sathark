from typing import Optional, Dict, Set, Tuple
from dataclasses import dataclass, field

# PRD Defined Priority Level Thresholds
# 0–30 LOW, 31–60 MEDIUM, 61–85 HIGH, 86–100 CRITICAL
PRIORITY_THRESHOLDS: list[Tuple[float, float, str]] = [
    (86.0, 100.0, "CRITICAL"),
    (61.0, 85.0, "HIGH"),
    (31.0, 60.0, "MEDIUM"),
    (0.0, 30.0, "LOW"),
]

# PRD Defined Infrastructure Classification Tiers
INFRASTRUCTURE_HIGH_TIER: Set[str] = {"hospital", "school"}
INFRASTRUCTURE_MEDIUM_TIER: Set[str] = {"railway station", "main road"}

# PRD Defined Citizen Severity Signal Terms
CITIZEN_SIGNALS_PRD: Set[str] = {
    "accident", "dangerous", "emergency",
    "overflowing", "children", "ambulance"
}


@dataclass
class PriorityEngineConfig:
    """
    Configurable parameters for the Priority Engine scoring rules.
    Numerical mappings, factor weights, scale factors, and category aging rules
    not explicitly defined by the PRD are kept configurable here.
    If unconfigured (None), factors with evidence evaluate using normalized evidence values,
    or equal distribution across factors with present weights.
    """
    # Factor weights for the 7 scored factors (must sum to 1.0 if configured)
    factor_weights: Optional[Dict[str, float]] = None

    # Severity level score mapping (e.g. CRITICAL->100, HIGH->75, MEDIUM->50, LOW->25 if configured)
    severity_score_map: Optional[Dict[str, float]] = None

    # Public impact level score mapping — separate from severity
    public_impact_score_map: Optional[Dict[str, float]] = None

    # Infrastructure tier score mapping (e.g. HIGH->100, MEDIUM->50 if configured)
    infrastructure_tier_scores: Optional[Dict[str, float]] = None

    # Category aging max hours mapping (category -> max_hours)
    category_aging_max_hours: Optional[Dict[str, float]] = None
    default_aging_max_hours: Optional[float] = None

    # Duplicate growth scoring scale or formula parameters
    duplicate_growth_scale: Optional[float] = None

    # Citizen signal score multiplier or mapping
    citizen_signal_score_per_signal: Optional[float] = None
