# Sathark — Incident Engine & Priority Engine Developer Handoff

## 1. Implemented APIs

All endpoints are mounted under `/api/v1/incidents`:

| HTTP Method | Endpoint | Request Payload / Params | Response Data | Description |
|---|---|---|---|---|
| `POST` | `/api/v1/incidents` | `IncidentCreate` | `SuccessResponse[IncidentResponse]` | Create new incident from complaint + `evidence_data`. Calculates initial priority. |
| `POST` | `/api/v1/incidents/merge` | `IncidentMergeRequest` | `SuccessResponse[IncidentResponse]` | Attach complaint to incident, merge new `evidence_data`, recalculate priority. |
| `POST` | `/api/v1/incidents/priority` | `RecalculatePriorityRequest` | `SuccessResponse[PriorityOutput]` | Recalculate priority for existing incident. |
| `GET` | `/api/v1/incidents` | None | `SuccessResponse[list[IncidentResponse]]` | List all incidents ordered by `created_at` desc with dynamic `age_hours`. |
| `GET` | `/api/v1/incidents/{id}` | `incident_id: UUID` | `SuccessResponse[IncidentDetail]` | Get incident detail including append-only timeline & priority history audit log. |

---

## 2. Incident Data Model

ORM Model (`modules/incidents/models.py` / `incidents` table):

| Field | Type | Default | Description |
|---|---|---|---|
| `id` | `VARCHAR(36)` | UUID v4 | Primary key |
| `title` | `VARCHAR(255)` | Required | Short title |
| `description` | `TEXT` | `None` | Detailed description |
| `category` | `VARCHAR(100)` | `None` | Civic category (e.g. `"Roads"`, `"Water Leakage"`) |
| `status` | `VARCHAR(50)` | `"OPEN"` | Lifecycle: `OPEN`, `UNDER_REVIEW`, `IN_PROGRESS`, `RESOLVED`, `CLOSED` |
| `priority_score` | `FLOAT` | `None` | Priority score (0.0 – 100.0) |
| `priority_level` | `VARCHAR(20)` | `None` | Priority level (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) |
| `location_lat` | `FLOAT` | `None` | Latitude |
| `location_lng` | `FLOAT` | `None` | Longitude |
| `address` | `VARCHAR(255)` | `None` | Physical address |
| `ward` | `VARCHAR(100)` | `None` | Municipal ward |
| `complaint_count` | `INTEGER` | `1` | Total attached complaints |
| `complaint_ids` | `JSON` | `[]` | List of attached complaint ID strings |
| `evidence_data` | `JSON` | `{}` | Upstream evidence dictionary stored verbatim |
| `created_at` | `DATETIME` | UTC now | Incident creation timestamp |
| `updated_at` | `DATETIME` | UTC now | Last update timestamp |

---

## 3. `evidence_data` Contract Currently Consumed

Dictionary stored under `Incident.evidence_data` and populated via `IncidentCreate` or `IncidentMergeRequest`:

| Key | Expected Type | Description |
|---|---|---|
| `severity_evidence` | `str` | Stored severity level (`"CRITICAL"`, `"HIGH"`, `"MEDIUM"`, `"LOW"`) |
| `public_impact_evidence` | `dict` | `{"score": float}` (0–100) or `{"impact_level": str}` |
| `duplicate_growth_evidence` | `dict` | `{"growth_score": float}`, `{"growth_rate": float}`, or `{"previous_count": int, "current_count": int}` |
| `infrastructure_evidence` | `list[str]` | List of matched critical infrastructure entities (e.g. `["City Hospital"]`) |
| `citizen_signals_evidence` | `list[str]` | List of matched PRD severity signals (e.g. `["Emergency", "Accident"]`) |
| `visual_severity_evidence` | `float \| str \| dict` | Direct score (`85.0`), label string (`"HIGH"`), or CV output dict (`{"visual_severity": 85.0}`) |
| `nlp_confidence` | `float` | Upstream NLP confidence metadata (0.0 – 1.0) |
| `cv_confidence` | `float` | Upstream CV confidence metadata (0.0 – 1.0) |

---

## 4. `PriorityInput` Contract

Pydantic DTO passed to `PriorityEngine.calculate()` (`agents/priority/schemas.py`):

```python
class PriorityInput(BaseModel):
    incident_id: UUID
    category: Optional[str] = None
    created_at: datetime
    severity_evidence: Optional[str] = None
    public_impact_evidence: Optional[dict[str, Any]] = None
    duplicate_growth_evidence: Optional[dict[str, Any]] = None
    infrastructure_evidence: Optional[list[str]] = None
    citizen_signals_evidence: Optional[list[str]] = None
    visual_severity_evidence: Optional[Union[float, int, str, dict[str, Any]]] = None
    nlp_confidence: Optional[float] = None
    cv_confidence: Optional[float] = None
```

Extracted directly from `Incident` via `_build_priority_input` without value transformation or default injection.

---

## 5. The 7 Scored Factors

| Factor Name | Evidence Input Field | Evaluated Logic | Behavior when Evidence/Config Missing |
|---|---|---|---|
| `severity` | `severity_evidence` | Maps level via `config.severity_score_map` | `raw_score=0.0`, `has_evidence=False`, `"insufficient evidence"` |
| `public_impact` | `public_impact_evidence` | Consumes `score` directly or maps `impact_level` via `config.public_impact_score_map` | `raw_score=0.0`, `has_evidence=False`, `"insufficient evidence"` |
| `duplicate_growth` | `duplicate_growth_evidence` | Evaluates `growth_score`, `growth_rate * scale`, or `(current - previous) * scale` | `raw_score=0.0`, `has_evidence=False`, `"insufficient evidence"` |
| `aging` | `created_at`, `category` | `(now - created_at) / max_hours * 100` dynamically | `raw_score=0.0`, `has_evidence=False`, `"insufficient evidence"` |
| `critical_infrastructure` | `infrastructure_evidence` | Matches items against PRD High (`hospital`, `school`) / Medium (`railway station`, `main road`) tiers mapped via `config.infrastructure_tier_scores` | `raw_score=0.0`, `has_evidence=False`, `"insufficient evidence"` |
| `citizen_signals` | `citizen_signals_evidence` | Matches items against PRD signals (`accident`, `dangerous`, `emergency`, `overflowing`, `children`, `ambulance`) * `config.citizen_signal_score_per_signal` | `raw_score=0.0`, `has_evidence=False`, `"insufficient evidence"` |
| `visual_severity` | `visual_severity_evidence` | Consumes numeric score directly, string label via `config.severity_score_map`, or score from CV dict | `raw_score=0.0`, `has_evidence=False`, `"insufficient evidence"` |

---

## 6. Confidence Metadata Behavior

* `nlp_confidence` and `cv_confidence` are extracted from `evidence_data` and attached to `PriorityOutput.confidence_metadata`.
* They provide informational transparency via `ConfidenceMetadata(summary=...)`.
* **Zero Score Impact**: Confidence values never modify `final_score`, factor raw scores, factor weights, or `priority_level`.

---

## 7. Configurable Parameters (`PriorityEngineConfig`)

Passed via `PriorityEngineConfig` in `agents/priority/constants.py`:

```python
@dataclass
class PriorityEngineConfig:
    factor_weights: Optional[Dict[str, float]] = None
    severity_score_map: Optional[Dict[str, float]] = None
    public_impact_score_map: Optional[Dict[str, float]] = None
    infrastructure_tier_scores: Optional[Dict[str, float]] = None
    category_aging_max_hours: Optional[Dict[str, float]] = None
    default_aging_max_hours: Optional[float] = None
    duplicate_growth_scale: Optional[float] = None
    citizen_signal_score_per_signal: Optional[float] = None
```

* **No invented defaults**: If `factor_weights` is `None`, the engine returns `final_score=0.0`, `priority_level="LOW"`, `weights_configured=False`. Raw factor scores are still computed for transparency.

---

## 8. Priority Level Thresholds

Defined by PRD in `agents/priority/constants.py`:

```python
PRIORITY_THRESHOLDS = [
    (86.0, 100.0, "CRITICAL"),
    (61.0, 85.0, "HIGH"),
    (31.0, 60.0, "MEDIUM"),
    (0.0, 30.0, "LOW"),
]
```

---

## 9. Timeline Events

Append-only audit trail stored in `incident_timeline` table (`modules/timeline/`):

* `INCIDENT_CREATED`: Recorded on `create_incident`.
* `COMPLAINT_MERGED`: Recorded on `merge_complaint`.
* `PRIORITY_CALCULATED`: Recorded when priority is computed initially.
* `PRIORITY_CHANGED`: Recorded when priority is recalculated and changes.

---

## 10. Priority History

Audit trail stored in `priority_history` table (`modules/incidents/priority_history.py`):

Stores `incident_id`, `old_score`, `new_score`, `old_priority`, `new_priority`, `factor_breakdown` (full 7 factor JSON list), `evidence_snapshot` (full evidence dict at calculation time), `trigger`, and `created_at`.

---

## 11. Upstream Integration Points & TBD Contracts

When upstream producers are implemented, Triage Agent must map upstream outputs into `Incident.evidence_data` top-level keys:

| Upstream Producer | Upstream Spec (`ARCHITECTURE_REPORT.md`) | Consumed `evidence_data` Key | Contract Status |
|---|---|---|---|
| **NLP Agent** | `NLPOutput(severity, entities, landmarks, keywords, summary, confidence)` | `severity_evidence`, `infrastructure_evidence`, `citizen_signals_evidence`, `nlp_confidence` | **TBD** (Field name translation from `landmarks`→`infrastructure_evidence` & `keywords`→`citizen_signals_evidence` to be implemented by Triage) |
| **CV Agent** | `CVOutput(detected_object, confidence, visual_severity)` | `visual_severity_evidence`, `cv_confidence` | **Supported** (Dict `{"visual_severity": val}` or direct values handled) |
| **Duplicate Agent** | `DuplicateOutput(is_duplicate, matched_incident_id, similarity_score)` | `duplicate_growth_evidence` | **TBD** (Single-complaint `similarity_score` aggregation into incident growth metrics `growth_score`/`growth_rate`/counts to be implemented by Triage) |
| **Triage Agent** | `TriageOutput(...)` | `public_impact_evidence` (`{"score": float}` / `{"impact_level": str}`) | **TBD** (Public impact producer schema not defined in upstream specs) |
