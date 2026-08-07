# Sathark — Pre-Incident & Priority Upstream Integration Contracts

This document specifies the exact data contracts, field mappings, and integration points between upstream AI producers (**NLP Agent**, **CV Agent**, **Duplicate Detection Agent**, **Triage Agent**) and the downstream **Incident Engine** and **Priority Engine**.

---

## 1. Producer → Triage → `Incident.evidence_data` → `PriorityInput` Mapping Matrix

| Upstream Producer | Upstream Spec Field (`ARCHITECTURE_REPORT.md` Section 5) | Upstream Type | `Incident.evidence_data` Key | `PriorityInput` Field | Priority Factor Consumed | Contract Status |
|---|---|---|---|---|---|---|
| **NLP Agent** | `severity` | `str` | `severity_evidence` | `severity_evidence` | `severity` | **Mapped via Triage Adapter** |
| **NLP Agent** | `landmarks` / `entities` | `list[str]` | `infrastructure_evidence` | `infrastructure_evidence` | `critical_infrastructure` | **Mapped via Triage Adapter** |
| **NLP Agent** | `keywords` | `list[str]` | `citizen_signals_evidence` | `citizen_signals_evidence` | `citizen_signals` | **Mapped via Triage Adapter** |
| **NLP Agent** | `confidence` | `float` | `nlp_confidence` | `nlp_confidence` | Informational Metadata | **Mapped via Triage Adapter** |
| **CV Agent** | `visual_severity` | `float \| str` | `visual_severity_evidence` | `visual_severity_evidence` | `visual_severity` | **Supported** |
| **CV Agent** | `confidence` | `float` | `cv_confidence` | `cv_confidence` | Informational Metadata | **Mapped via Triage Adapter** |
| **Duplicate Agent** | `similarity_score` | `float` | `duplicate_growth_evidence` | `duplicate_growth_evidence` | `duplicate_growth` | **TBD / Missing Contract** |
| **Triage Agent** | N/A (Structured Input) | `dict \| str` | `public_impact_evidence` | `public_impact_evidence` | `public_impact` | **TBD** (Producer schema not in docs) |
| **Incident Engine** | `created_at` | `datetime` | N/A (Incident column) | `created_at` | `aging` | **Implemented** |

---

## 2. Detailed Contract Specifications

### 2.1 NLP Agent Contract
* **Upstream DTO**: `UpstreamNLPOutput(severity, entities, landmarks, keywords, summary, confidence)`
* **Target `evidence_data` Keys**:
  * `severity_evidence`: `Optional[str]` (e.g. `"CRITICAL"`, `"HIGH"`, `"MEDIUM"`, `"LOW"`)
  * `infrastructure_evidence`: `Optional[list[str]]` (Combines `landmarks` and `entities` into string list)
  * `citizen_signals_evidence`: `Optional[list[str]]` (Passes `keywords` string list)
  * `nlp_confidence`: `Optional[float]` (0.0 – 1.0)
* **Triage Adapter**: `adapt_nlp_output()` in `agents/triage/adapters.py`

### 2.2 CV Agent Contract
* **Upstream DTO**: `UpstreamCVOutput(detected_object, confidence, visual_severity)`
* **Target `evidence_data` Keys**:
  * `visual_severity_evidence`: `Optional[Union[float, int, str]]` (Direct numeric 0–100 score, label string, or dict `{"visual_severity": val}`)
  * `cv_confidence`: `Optional[float]` (0.0 – 1.0)
* **Triage Adapter**: `adapt_cv_output()` in `agents/triage/adapters.py`

### 2.3 Duplicate Detection Agent Contract
* **Upstream DTO**: `UpstreamDuplicateOutput(is_duplicate, matched_incident_id, similarity_score)`
* **Target `evidence_data` Keys**:
  * `target_incident_id`: `Optional[UUID]` (Sets `TriageOutput.action = "MERGE"` and `target_incident_id`)
  * `duplicate_growth_evidence`: `Optional[dict[str, Any]]`
* **Explicit TBD Gap**: The upstream `DuplicateOutput` produces a single-complaint `similarity_score`. The formula for translating single-complaint similarity scores into incident-level `duplicate_growth_evidence` (`growth_score`, `growth_rate`, or count deltas) is **UNDOCUMENTED** in project specifications. To avoid inventing scoring rules, `adapt_duplicate_output` maps `similarity_score * 100.0` into `growth_score` as a direct pass-through, leaving unconfigured scales uninvented.

---

## 3. Strict Layering & Isolation Rules

1. **No Invented Evidence**: If an evidence field is missing or None from upstream outputs, it is **never** inferred or defaulted. Missing evidence evaluates to `has_evidence=False`, contribution `0.0`, and `"insufficient evidence"`.
2. **Confidence Neutrality**: `nlp_confidence` and `cv_confidence` are metadata fields attached to `PriorityOutput.confidence_metadata`. They **never** alter factor raw scores, factor weights, or final priority scores.
3. **No Unconfigured Score Invention**: `PriorityEngine` will return `weights_configured=False` and score `0.0` unless explicit `factor_weights` are passed in `PriorityEngineConfig`.

---

## 4. Upstream Integration Blockers Summary

1. **Missing Model Artifacts**: Trained YOLOv8 `.pt` files (`models/cv/best.pt`) and BGE-M3 text embedding models are not present in the repository.
2. **Missing Credentials**: Groq API keys (`GROQ_API_KEY`) and Vision Reasoning API keys (Gemini Flash / Qwen2.5-VL) are unconfigured.
3. **Duplicate Growth Aggregation Contract**: Aggregate growth formula mapping individual complaint duplicate matches to incident-level growth rates/counts is TBD.
