# Triage Test Cases

> 20 manually crafted evaluation cases covering all major PRD categories.
> Each case includes the input (description + category) and the expected output fields.
> These are the baseline dataset for evaluating the triage prompt's quality.

---

## How to Use

1. Send each test case to `POST /api/v1/triage` as `{ "description": "...", "category": "..." }`.
2. Compare the actual output against the expected values.
3. Grade each field:
   - **severity**: Must match exactly.
   - **entities**: Must capture the same entities (order-independent).
   - **landmarks**: Must capture the same locations (order-independent).
   - **keywords**: Must overlap ≥ 60% with expected keywords.
   - **summary**: Must convey the same meaning (human judgement).

---

## Test Case 1 — Road: Pothole near college

| Field | Value |
|-------|-------|
| **Category** | `Roads` |
| **Description** | `Huge pothole near CBIT Main Gate. Two bikes have already slipped.` |

**Expected Output:**

```json
{
  "severity": "High",
  "entities": ["CBIT"],
  "landmarks": ["CBIT Main Gate"],
  "keywords": ["pothole", "bike", "accident"],
  "summary": "Large pothole near CBIT Main Gate causing bike accidents."
}
```

**Rationale:** Accidents reported → High severity. CBIT is both an entity and a landmark anchor.

---

## Test Case 2 — Road: Broken divider

| Field | Value |
|-------|-------|
| **Category** | `Roads` |
| **Description** | `The road divider on NH-65 near Shamshabad is completely broken. Vehicles are crossing over to the wrong side.` |

**Expected Output:**

```json
{
  "severity": "High",
  "entities": [],
  "landmarks": ["NH-65", "Shamshabad"],
  "keywords": ["divider", "broken", "wrong side", "vehicles"],
  "summary": "Broken road divider on NH-65 near Shamshabad causing wrong-side driving."
}
```

**Rationale:** Wrong-side driving is an immediate safety hazard → High.

---

## Test Case 3 — Road: Cave-in after rain

| Field | Value |
|-------|-------|
| **Category** | `Roads` |
| **Description** | `After yesterday's heavy rain, a portion of the road has caved in near Madhapur junction. The hole is about 3 feet deep.` |

**Expected Output:**

```json
{
  "severity": "High",
  "entities": [],
  "landmarks": ["Madhapur junction"],
  "keywords": ["cave-in", "road", "rain", "hole"],
  "summary": "Road cave-in near Madhapur junction after heavy rain, approximately 3 feet deep."
}
```

**Rationale:** 3-foot cave-in is critical infrastructure failure → High.

---

## Test Case 4 — Flood: Waterlogging outside school

| Field | Value |
|-------|-------|
| **Category** | `Flood` |
| **Description** | `Heavy waterlogging outside Kendriya Vidyalaya in Begumpet. Children cannot enter the school. Water is knee-deep.` |

**Expected Output:**

```json
{
  "severity": "High",
  "entities": ["Kendriya Vidyalaya"],
  "landmarks": ["Begumpet"],
  "keywords": ["waterlogging", "school", "children", "knee-deep"],
  "summary": "Knee-deep waterlogging outside Kendriya Vidyalaya in Begumpet blocking school access for children."
}
```

**Rationale:** Children affected + knee-deep water → High.

---

## Test Case 5 — Flood: Flooded underpass

| Field | Value |
|-------|-------|
| **Category** | `Flood` |
| **Description** | `The Punjagutta underpass is completely flooded. Traffic is stuck for hours. GHMC pump is not working.` |

**Expected Output:**

```json
{
  "severity": "High",
  "entities": ["GHMC"],
  "landmarks": ["Punjagutta underpass"],
  "keywords": ["flooded", "underpass", "traffic", "pump"],
  "summary": "Punjagutta underpass completely flooded with non-functional GHMC pump causing major traffic jam."
}
```

**Rationale:** Flooded underpass + blocked traffic + infrastructure failure → High.

---

## Test Case 6 — Flood: Overflowing drain

| Field | Value |
|-------|-------|
| **Category** | `Flood` |
| **Description** | `The storm water drain near our colony in Kukatpally is overflowing. Dirty water is entering our ground floor homes. We have small children.` |

**Expected Output:**

```json
{
  "severity": "High",
  "entities": [],
  "landmarks": ["Kukatpally"],
  "keywords": ["drain", "overflow", "homes", "dirty water"],
  "summary": "Overflowing storm water drain in Kukatpally flooding ground floor homes with dirty water."
}
```

**Rationale:** Homes flooded + contaminated water + children → High.

---

## Test Case 7 — Garbage: Near hospital

| Field | Value |
|-------|-------|
| **Category** | `Garbage` |
| **Description** | `Massive garbage pile has accumulated right next to Gandhi Hospital entrance. Patients and visitors are complaining about the smell. Flies and mosquitoes everywhere.` |

**Expected Output:**

```json
{
  "severity": "High",
  "entities": ["Gandhi Hospital"],
  "landmarks": ["Gandhi Hospital entrance"],
  "keywords": ["garbage", "hospital", "smell", "mosquitoes"],
  "summary": "Massive garbage pile at Gandhi Hospital entrance causing health hazard to patients and visitors."
}
```

**Rationale:** Hospital entrance + health hazard → High.

---

## Test Case 8 — Garbage: Overflowing dustbin

| Field | Value |
|-------|-------|
| **Category** | `Garbage` |
| **Description** | `Community dustbin near Ameerpet metro station is overflowing since three days. Bad smell and mosquitoes everywhere.` |

**Expected Output:**

```json
{
  "severity": "Medium",
  "entities": [],
  "landmarks": ["Ameerpet metro station"],
  "keywords": ["dustbin", "overflow", "mosquitoes", "smell"],
  "summary": "Overflowing community dustbin near Ameerpet metro station causing mosquito breeding and foul smell."
}
```

**Rationale:** Sanitation issue but no immediate danger → Medium.

---

## Test Case 9 — Garbage: Dead animal

| Field | Value |
|-------|-------|
| **Category** | `Garbage` |
| **Description** | `A dead dog is lying on the road near Uppal bus depot since two days. Nobody has removed it. Very bad smell.` |

**Expected Output:**

```json
{
  "severity": "Medium",
  "entities": [],
  "landmarks": ["Uppal bus depot"],
  "keywords": ["dead animal", "road", "smell", "removal"],
  "summary": "Dead animal on road near Uppal bus depot unattended for two days causing foul smell."
}
```

**Rationale:** Sanitation/health concern but not immediate danger → Medium.

---

## Test Case 10 — Electricity: Sparking pole

| Field | Value |
|-------|-------|
| **Category** | `Electricity` |
| **Description** | `Electric pole near my house in Secunderabad is sparking badly. Children play in this area. Very dangerous.` |

**Expected Output:**

```json
{
  "severity": "High",
  "entities": [],
  "landmarks": ["Secunderabad"],
  "keywords": ["electric pole", "sparking", "danger", "children"],
  "summary": "Sparking electric pole in Secunderabad residential area posing danger to children."
}
```

**Rationale:** Electrocution risk + children → High.

---

## Test Case 11 — Electricity: Power outage

| Field | Value |
|-------|-------|
| **Category** | `Electricity` |
| **Description** | `Our entire colony in Malkajgiri has had no electricity for 14 hours. All food in fridges is spoiling. Senior citizens are suffering in the heat.` |

**Expected Output:**

```json
{
  "severity": "Medium",
  "entities": [],
  "landmarks": ["Malkajgiri"],
  "keywords": ["power outage", "colony", "senior citizens", "heat"],
  "summary": "14-hour power outage in Malkajgiri colony affecting senior citizens and causing food spoilage."
}
```

**Rationale:** Prolonged outage, health concern for elderly, but no immediate life-threatening danger → Medium.

---

## Test Case 12 — Others: Broken park bench

| Field | Value |
|-------|-------|
| **Category** | `Others` |
| **Description** | `The bench in KBR National Park near the jogging track is broken. One of the wooden slats is sticking up and someone could get hurt.` |

**Expected Output:**

```json
{
  "severity": "Low",
  "entities": [],
  "landmarks": ["KBR National Park"],
  "keywords": ["bench", "broken", "park", "injury risk"],
  "summary": "Broken bench with protruding wooden slat near KBR National Park jogging track."
}
```

**Rationale:** Minor issue, low injury risk → Low.

---

## Test Case 13 — Others: Leaking public tap

| Field | Value |
|-------|-------|
| **Category** | `Others` |
| **Description** | `Public water tap on Road No. 3 in Banjara Hills is leaking continuously for a week. Water is being wasted.` |

**Expected Output:**

```json
{
  "severity": "Low",
  "entities": [],
  "landmarks": ["Road No. 3", "Banjara Hills"],
  "keywords": ["water tap", "leaking", "waste"],
  "summary": "Continuously leaking public water tap on Road No. 3 in Banjara Hills wasting water for a week."
}
```

**Rationale:** Resource waste but no safety risk → Low.

---

## Test Case 14 — Road: Crack near flyover

| Field | Value |
|-------|-------|
| **Category** | `Roads` |
| **Description** | `Deep crack has appeared on the road near Biodiversity flyover. Crack is getting wider every day. Bikes are struggling to pass.` |

**Expected Output:**

```json
{
  "severity": "High",
  "entities": [],
  "landmarks": ["Biodiversity flyover"],
  "keywords": ["crack", "road", "flyover", "widening"],
  "summary": "Widening road crack near Biodiversity flyover creating hazard for two-wheelers."
}
```

**Rationale:** Structural damage near flyover + worsening → High.

---

## Test Case 15 — Flood: Blocking ambulance

| Field | Value |
|-------|-------|
| **Category** | `Flood` |
| **Description** | `Rainwater has completely blocked the road near NIMS Hospital entrance. Ambulances cannot enter. Patients are being carried on foot.` |

**Expected Output:**

```json
{
  "severity": "High",
  "entities": ["NIMS Hospital"],
  "landmarks": ["NIMS Hospital entrance"],
  "keywords": ["rainwater", "ambulance", "blocked", "hospital"],
  "summary": "Rainwater flooding blocking ambulance access to NIMS Hospital entrance, patients carried on foot."
}
```

**Rationale:** Emergency route blocked + hospital access denied → High.

---

## Test Case 16 — Garbage: Stray animals

| Field | Value |
|-------|-------|
| **Category** | `Garbage` |
| **Description** | `Garbage dump near LB Nagar crossroads is attracting packs of stray dogs. They are aggressive and have chased children.` |

**Expected Output:**

```json
{
  "severity": "High",
  "entities": [],
  "landmarks": ["LB Nagar crossroads"],
  "keywords": ["garbage", "stray dogs", "aggressive", "children"],
  "summary": "Garbage dump near LB Nagar crossroads attracting aggressive stray dogs that have chased children."
}
```

**Rationale:** Aggressive animals + children chased → High.

---

## Test Case 17 — Road: Loose manhole cover

| Field | Value |
|-------|-------|
| **Category** | `Roads` |
| **Description** | `Manhole cover on the main road near Gachibowli IT Park is loose and rattles when vehicles pass. It could flip any time.` |

**Expected Output:**

```json
{
  "severity": "High",
  "entities": [],
  "landmarks": ["Gachibowli IT Park"],
  "keywords": ["manhole", "loose", "road", "danger"],
  "summary": "Loose manhole cover on main road near Gachibowli IT Park at risk of flipping under traffic."
}
```

**Rationale:** Open manhole = life-threatening hazard → High.

---

## Test Case 18 — Others: Damaged bus shelter

| Field | Value |
|-------|-------|
| **Category** | `Others` |
| **Description** | `The bus shelter at Miyapur X Roads has a broken roof. Glass pieces are on the ground. Passengers are avoiding it.` |

**Expected Output:**

```json
{
  "severity": "Medium",
  "entities": [],
  "landmarks": ["Miyapur X Roads"],
  "keywords": ["bus shelter", "broken roof", "glass", "passengers"],
  "summary": "Damaged bus shelter at Miyapur X Roads with broken glass on the ground posing risk to passengers."
}
```

**Rationale:** Glass on ground is a hazard but manageable → Medium.

---

## Test Case 19 — Electricity: Streetlight not working

| Field | Value |
|-------|-------|
| **Category** | `Electricity` |
| **Description** | `Streetlight on the lane behind Charminar has not been working for two weeks. The lane is completely dark at night. Women feel unsafe.` |

**Expected Output:**

```json
{
  "severity": "Medium",
  "entities": [],
  "landmarks": ["Charminar"],
  "keywords": ["streetlight", "dark", "safety", "women"],
  "summary": "Non-functional streetlight near Charminar creating dark and unsafe conditions at night."
}
```

**Rationale:** Safety concern but no active incident → Medium.

---

## Test Case 20 — Road: Pothole near hospital

| Field | Value |
|-------|-------|
| **Category** | `Roads` |
| **Description** | `Large pothole right at the entrance of Osmania General Hospital. An auto-rickshaw got stuck yesterday and an elderly patient had to walk. Very risky.` |

**Expected Output:**

```json
{
  "severity": "High",
  "entities": ["Osmania General Hospital"],
  "landmarks": ["Osmania General Hospital entrance"],
  "keywords": ["pothole", "hospital", "auto-rickshaw", "elderly"],
  "summary": "Large pothole at Osmania General Hospital entrance blocking vehicle access, forcing elderly patients to walk."
}
```

**Rationale:** Hospital entrance + elderly patient affected + vehicle stuck → High.

---

## Summary Table

| # | Category | Severity | Entities | Landmarks | Keywords |
|---|----------|----------|----------|-----------|----------|
| 1 | Roads | High | CBIT | CBIT Main Gate | pothole, bike, accident |
| 2 | Roads | High | — | NH-65, Shamshabad | divider, broken, wrong side, vehicles |
| 3 | Roads | High | — | Madhapur junction | cave-in, road, rain, hole |
| 4 | Flood | High | Kendriya Vidyalaya | Begumpet | waterlogging, school, children, knee-deep |
| 5 | Flood | High | GHMC | Punjagutta underpass | flooded, underpass, traffic, pump |
| 6 | Flood | High | — | Kukatpally | drain, overflow, homes, dirty water |
| 7 | Garbage | High | Gandhi Hospital | Gandhi Hospital entrance | garbage, hospital, smell, mosquitoes |
| 8 | Garbage | Medium | — | Ameerpet metro station | dustbin, overflow, mosquitoes, smell |
| 9 | Garbage | Medium | — | Uppal bus depot | dead animal, road, smell, removal |
| 10 | Electricity | High | — | Secunderabad | electric pole, sparking, danger, children |
| 11 | Electricity | Medium | — | Malkajgiri | power outage, colony, senior citizens, heat |
| 12 | Others | Low | — | KBR National Park | bench, broken, park, injury risk |
| 13 | Others | Low | — | Road No. 3, Banjara Hills | water tap, leaking, waste |
| 14 | Roads | High | — | Biodiversity flyover | crack, road, flyover, widening |
| 15 | Flood | High | NIMS Hospital | NIMS Hospital entrance | rainwater, ambulance, blocked, hospital |
| 16 | Garbage | High | — | LB Nagar crossroads | garbage, stray dogs, aggressive, children |
| 17 | Roads | High | — | Gachibowli IT Park | manhole, loose, road, danger |
| 18 | Others | Medium | — | Miyapur X Roads | bus shelter, broken roof, glass, passengers |
| 19 | Electricity | Medium | — | Charminar | streetlight, dark, safety, women |
| 20 | Roads | High | Osmania General Hospital | Osmania General Hospital entrance | pothole, hospital, auto-rickshaw, elderly |

### Distribution

| Severity | Count |
|----------|-------|
| High | 13 |
| Medium | 5 |
| Low | 2 |

| Category | Count |
|----------|-------|
| Roads | 7 |
| Flood | 4 |
| Garbage | 4 |
| Electricity | 3 |
| Others | 2 |
