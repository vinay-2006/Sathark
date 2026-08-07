# Triage Validation Rules

> Defines every validation check applied to the LLM output before it is returned to the caller.

---

## Overview

The triage API performs validation at two stages:

1. **JSON Parse** — raw LLM text must be valid JSON → HTTP 500 if not
2. **Schema Validation** — parsed JSON must satisfy all field rules → HTTP 422 if not

---

## Stage 1: JSON Parse

| Check | HTTP Code | Error |
|-------|-----------|-------|
| LLM response is not valid JSON | `500` | `"LLM returned invalid JSON."` |
| LLM response is empty string | `500` | `"LLM returned invalid JSON."` |
| LLM response contains markdown fences around JSON | `500` | `"LLM returned invalid JSON."` |

---

## Stage 2: Schema Validation

### severity

| Rule | Value |
|------|-------|
| Required | ✅ Yes |
| Type | `string` |
| Allowed values | `"Low"`, `"Medium"`, `"High"`, `"Critical"` |
| Case sensitive | ✅ Yes — `"high"` is rejected |
| Reject if | Missing, null, not one of the four allowed values |
| HTTP code on failure | `422` |

### entities

| Rule | Value |
|------|-------|
| Required | ✅ Yes |
| Type | `array of strings` |
| Empty array allowed | ✅ Yes |
| Maximum items | `10` |
| Each item: min length | `1` character |
| Each item: max length | `200` characters |
| Unique | ✅ Yes — duplicate entries rejected |
| Reject if | Not an array, contains non-string items, contains empty strings, more than 10 items |
| HTTP code on failure | `422` |

**Content rules (enforced by prompt, not by code):**
- Should contain named organisations, departments, persons, and institutions
- Should NOT contain geographic locations (those go in `landmarks`)
- An institution that is also a landmark (e.g. "CBIT") may appear in both arrays

### landmarks

| Rule | Value |
|------|-------|
| Required | ✅ Yes |
| Type | `array of strings` |
| Empty array allowed | ✅ Yes |
| Maximum items | `10` |
| Each item: min length | `1` character |
| Each item: max length | `200` characters |
| Unique | ✅ Yes — duplicate entries rejected |
| Reject if | Not an array, contains non-string items, contains empty strings, more than 10 items |
| HTTP code on failure | `422` |

**Content rules (enforced by prompt, not by code):**
- Should contain place names, road names, junctions, building/gate names
- Preserve original phrasing from the complaint text

### keywords

| Rule | Value |
|------|-------|
| Required | ✅ Yes |
| Type | `array of strings` |
| Empty array allowed | ✅ Yes (but should not happen for valid complaints) |
| Maximum items | `10` |
| Each item: min length | `1` character |
| Each item: max length | `50` characters |
| Lowercase | ✅ Yes — all characters must be lowercase |
| Unique | ✅ Yes — duplicate entries rejected |
| No sentences | ✅ Yes — max 3 words per keyword |
| Reject if | Not an array, contains non-string items, contains empty strings, more than 10 items |
| HTTP code on failure | `422` |

**Content rules (enforced by prompt, validated by code):**
- Keywords must be lowercase (code normalises to lowercase before validation)
- Keywords should be 1-3 words capturing the problem, affected object, or impact
- Full sentences are rejected

### summary

| Rule | Value |
|------|-------|
| Required | ✅ Yes |
| Type | `string` |
| Min length | `10` characters |
| Max length | `180` characters |
| Single sentence | ✅ Yes |
| Reject if | Missing, null, empty, shorter than 10 chars, longer than 180 chars |
| HTTP code on failure | `422` |

**Content rules (enforced by prompt, not by code):**
- Third-person, objective, factual tone
- Must mention the problem and the location (if given)
- No opinions, emotions, or recommendations
- No meta-framing ("The citizen reports...")

---

## Inference Parameters

| Parameter | Value | Rationale |
|-----------|-------|----------|
| `model` | `llama-3.1-8b-instant` | PRD-specified |
| `temperature` | `0` | Deterministic — same complaint always produces same severity/keywords/summary |
| `max_tokens` | `512` | Sufficient for all 5 fields |
| `response_format` | `json_object` | Forces model to return valid JSON |

---

## Retry Logic

If the LLM returns malformed JSON, the agent attempts recovery before raising an error:

```
1. Try json.loads(raw_response)
2. If fails → strip markdown fences (```json ... ```) → try parse again
3. If still fails → send corrective prompt to Groq: "Return ONLY valid JSON..."
4. Try parse again → strip fences → try parse again
5. If all attempts fail → raise JSONParseError → HTTP 500
```

This handles the common LLM failure mode of wrapping JSON in markdown fences or prepending prose like "Sure! Here is the JSON:".

---

## HTTP Error Code Summary

| Condition | HTTP Code | Body |
|-----------|-----------|------|
| Valid triage result | `200` | `TriageOutput` JSON |
| Empty or missing description in request | `422` | Pydantic validation error |
| Missing category in request | `422` | Pydantic validation error |
| LLM returns unparseable text | `500` | `"LLM returned invalid JSON."` |
| Parsed JSON fails severity check | `422` | `"Triage output validation failed."` |
| Parsed JSON fails any field rule | `422` | `"Triage output validation failed."` |
| Groq API call fails | `502` | `"Groq inference failed."` |
| Prompt template file not found | `500` | `"Failed to load prompt."` |

---

## Validation Pseudocode

```
1.  Parse request body as TriageInput
2.  Reject if description is empty or category is missing → 422
3.  Load system prompt from prompts/templates/triage_prompt.md
4.  Send ONE request to Groq Llama-3.1-8B-Instant with JSON mode
5.  If API call fails → 502
6.  Try json.loads(response_text)
7.  If parse fails → 500
8.  Try TriageOutput.model_validate(parsed_dict)
9.  If validation fails → 422
10. Return validated TriageOutput → 200
```
