# Triage JSON Schema

> Defines the exact shape, types, constraints, and rules for the triage API response.

---

## Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "TriageOutput",
  "description": "Structured triage result from the SATHARK NLP agent (single Groq Llama-3.1-8B-Instant inference).",
  "type": "object",
  "required": ["severity", "entities", "landmarks", "keywords", "summary"],
  "additionalProperties": false,
  "properties": {
    "severity": {
      "type": "string",
      "enum": ["Low", "Medium", "High", "Critical"],
      "description": "Urgency and public safety risk level. Case-sensitive."
    },
    "entities": {
      "type": "array",
      "items": {
        "type": "string",
        "minLength": 1,
        "maxLength": 200
      },
      "uniqueItems": true,
      "maxItems": 10,
      "description": "Named entities (organisations, departments, persons, institutions). Not geographic locations."
    },
    "landmarks": {
      "type": "array",
      "items": {
        "type": "string",
        "minLength": 1,
        "maxLength": 200
      },
      "uniqueItems": true,
      "maxItems": 10,
      "description": "Geographic locations, place names, roads, junctions, and building names used as location markers."
    },
    "keywords": {
      "type": "array",
      "items": {
        "type": "string",
        "minLength": 1,
        "maxLength": 50,
        "pattern": "^[a-z][a-z0-9 -]*$"
      },
      "uniqueItems": true,
      "minItems": 0,
      "maxItems": 10,
      "description": "Lowercase keywords capturing the core issue. No sentences. 1-3 words each."
    },
    "summary": {
      "type": "string",
      "minLength": 10,
      "maxLength": 180,
      "description": "Concise officer-ready summary in a single sentence."
    }
  }
}
```

---

## Field Reference

| Field | Type | Required | Default | Constraints |
|-------|------|----------|---------|-------------|
| `severity` | `string` | ✅ | — | Exactly `"Low"`, `"Medium"`, `"High"`, or `"Critical"` |
| `entities` | `string[]` | ✅ | — | Unique, max 10 items, each 1-200 chars |
| `landmarks` | `string[]` | ✅ | — | Unique, max 10 items, each 1-200 chars |
| `keywords` | `string[]` | ✅ | — | Unique, max 10 items, each 1-50 chars, lowercase, no sentences |
| `summary` | `string` | ✅ | — | 10-180 characters, single sentence |

---

## Allowed Severity Values

| Value | Meaning |
|-------|---------|
| `"Low"` | Minor inconvenience, no safety risk |
| `"Medium"` | Moderate disruption, potential safety concern |
| `"High"` | Immediate danger, accidents reported, critical failure |
| `"Critical"` | Active mass-casualty event — gas explosion, bridge collapse, building collapse, transformer fire |

Only these four values are accepted. Case-sensitive. No `"None"`, no `"Urgent"`.

---

## Empty Array Rules

| Field | Empty `[]` Allowed? | When |
|-------|---------------------|------|
| `entities` | ✅ Yes | No named organisations, departments, or persons mentioned |
| `landmarks` | ✅ Yes | No specific geographic locations mentioned |
| `keywords` | ✅ Yes | Technically allowed but should never happen with a valid complaint |

---

## Example: Minimal Valid Response

```json
{
  "severity": "Low",
  "entities": [],
  "landmarks": [],
  "keywords": ["broken", "bench"],
  "summary": "Broken bench in public park reported by citizen."
}
```

## Example: Fully Populated Response

```json
{
  "severity": "High",
  "entities": ["GHMC", "CBIT"],
  "landmarks": ["CBIT Main Gate", "Road No. 12", "Banjara Hills"],
  "keywords": ["pothole", "accident", "bike", "road damage"],
  "summary": "Large pothole near CBIT Main Gate on Road No. 12 causing bike accidents."
}
```

---

## Invalid Examples

### ❌ Wrong severity value

```json
{ "severity": "Critical" }
```
Rejected — only `"Low"`, `"Medium"`, `"High"` are allowed.

### ❌ Keywords as sentences

```json
{ "keywords": ["There is a large pothole on the road"] }
```
Rejected — keywords must be 1-3 word lowercase terms.

### ❌ Keywords not lowercase

```json
{ "keywords": ["Pothole", "Road Damage"] }
```
Rejected — must be `["pothole", "road damage"]`.

### ❌ Summary too short

```json
{ "summary": "Pothole." }
```
Rejected — minimum 10 characters.

### ❌ Missing field

```json
{
  "severity": "High",
  "keywords": ["pothole"],
  "summary": "Pothole near gate."
}
```
Rejected — `entities` and `landmarks` are required (use `[]` if empty).

### ❌ Extra field

```json
{
  "severity": "High",
  "entities": [],
  "landmarks": [],
  "keywords": ["pothole"],
  "summary": "Pothole near gate.",
  "confidence": 0.95
}
```
Rejected — `additionalProperties: false`.
