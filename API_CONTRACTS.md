# 🛡️ SATHARK — API Contracts

> Every endpoint the frontend calls, with request/response shapes, status codes, auth requirements, page mappings, and developer ownership.
>
> **This document is the single source of truth for integration.** Both frontend and backend developers implement against these contracts. Any change requires agreement from both sides.

---

## Conventions

| Convention | Value |
|-----------|-------|
| Base URL | `/api/v1` |
| Content-Type | `application/json` (except file uploads: `multipart/form-data`) |
| Auth header | `Authorization: Bearer <jwt>` |
| Date format | ISO 8601 (`2026-08-06T12:00:00.000Z`) |
| Error shape | `{ "error": true, "message": "...", "code": "ERROR_CODE" }` |
| Pagination | `?page=1&per_page=20` → `{ "data": [...], "total": N, "page": 1, "per_page": 20 }` |
| ID format | `uuid4` string |

---

## Shared Enums (Frozen)

> **Owner**: Dev 3. No one else edits these. Backend: `core/constants.py`. Frontend: `lib/types.ts`.

| Enum | Values |
|------|--------|
| **Role** | `citizen`, `officer`, `admin` |
| **ComplaintStatus** | `NEW`, `UNDER_REVIEW`, `ASSIGNED`, `IN_PROGRESS`, `RESOLVED`, `CLOSED` |
| **Priority** | `LOW`, `MEDIUM`, `HIGH`, `CRITICAL` |
| **Category** | `Roads`, `Garbage`, `Drainage`, `Water Supply`, `Electricity`, `Water Leakage`, `Streetlights`, `Public Safety`, `Flood`, `Fire`, `Fallen Trees`, `Disaster`, `Others` |
| **EmergencyType** | `Fire`, `Flood`, `Accident`, `Building Collapse`, `Electrical Hazard` |
| **NotificationKind** | `status`, `emergency`, `assignment`, `system`, `ai` |
| **AuditAction** | `LOGIN`, `COMPLAINT_SUBMITTED`, `STATUS_UPDATED`, `ASSIGNMENT`, `INCIDENT_MERGE`, `RESOLUTION`, `USER_UPDATED`, `SETTINGS_CHANGED`, `EXPORT` |
| **TimelineStatus** | All `ComplaintStatus` values + `REMARK`, `ASSIGNMENT`, `MERGE`, `ESCALATION` |

---

## Table of Contents

| # | Group | Endpoints |
|---|-------|-----------|
| 1 | [Authentication](#1-authentication) | `POST /auth/login`, `POST /auth/register` |
| 2 | [Complaints](#2-complaints) | `POST /complaints`, `GET /complaints`, `GET /complaints/:id`, `PATCH /complaints/:id/status`, `POST /complaints/:id/remarks`, `PATCH /complaints/:id/assign`, `POST /complaints/:id/merge` |
| 3 | [Incidents](#3-incidents) | `GET /incidents`, `GET /incidents/:id`, `PATCH /incidents/:id/status` |
| 4 | [AI Inference](#4-ai-inference) | `POST /ai/categorize`, `POST /ai/duplicate-check`, `POST /ai/vision`, `POST /ai/translate`, `POST /ai/transcribe` |
| 5 | [Pipeline](#5-pipeline) | `POST /pipeline/:complaint_id/run` |
| 6 | [Users](#6-users) | `GET /users`, `PATCH /users/:id`, `PATCH /users/:id/toggle-status` |
| 7 | [Departments](#7-departments) | `GET /departments`, `PUT /departments/:id` |
| 8 | [Notifications](#8-notifications) | `GET /notifications`, `PATCH /notifications/:id/read`, `PATCH /notifications/read-all` |
| 9 | [Audit Logs](#9-audit-logs) | `GET /audit-logs` |
| 10 | [Analytics](#10-analytics) | `GET /analytics/dashboard` |
| 11 | [Health](#11-health) | `GET /health` |

---

# 1. Authentication

## `POST /api/v1/auth/login`

| | |
|---|---|
| **Auth** | ❌ None |
| **Frontend page** | `login.tsx` |
| **Backend module** | `modules/users/` |
| **Developer** | Dev 3 (P1) |

### Request

```json
{
  "email": "user@sathark.in",
  "password": "User@123"
}
```

| Field | Type | Required | Validation |
|-------|------|----------|-----------|
| `email` | `string` | ✅ | Valid email format |
| `password` | `string` | ✅ | Non-empty |

### Response — `200 OK`

```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJjaXQtMSIsImVtYWlsIjoiYW5hbnlhLnNoYXJtYUBnbWFpbC5jb20iLCJyb2xlIjoiY2l0aXplbiIsImlzcyI6InNhdGhhcmsiLCJleHAiOjk5OTk5OTk5OTl9.signature",
  "user": {
    "id": "cit-1",
    "name": "Ananya Sharma",
    "email": "user@sathark.in",
    "phone": "+91 98765 43210",
    "role": "citizen",
    "address": "Flat 4B, Road No. 12, Banjara Hills",
    "ward": "Ward 12 · Banjara Hills",
    "status": "active",
    "joinedAt": "2025-11-20T05:30:00.000Z",
    "avatarSeed": "Ananya Sharma"
  }
}
```

### Error — `401 Unauthorized`

```json
{
  "error": true,
  "message": "Invalid credentials.",
  "code": "INVALID_CREDENTIALS"
}
```

### JWT Payload

```json
{
  "sub": "cit-1",
  "email": "user@sathark.in",
  "role": "citizen",
  "iss": "sathark",
  "exp": 1723123456
}
```

---

## `POST /api/v1/auth/register`

| | |
|---|---|
| **Auth** | ❌ None |
| **Frontend page** | `register.tsx` |
| **Backend module** | `modules/users/` |
| **Developer** | Dev 3 (P1) |

### Request

```json
{
  "name": "Ananya Sharma",
  "email": "ananya@example.com",
  "password": "Secure@123",
  "phone": "+91 98765 43210",
  "address": "Flat 4B, Road No. 12, Banjara Hills, Hyderabad"
}
```

| Field | Type | Required | Validation |
|-------|------|----------|-----------|
| `name` | `string` | ✅ | Non-empty |
| `email` | `string` | ✅ | Valid email, unique |
| `password` | `string` | ✅ | Min 8 characters |
| `phone` | `string` | ✅ | 10-digit Indian mobile |
| `address` | `string` | ✅ | Non-empty |

### Response — `201 Created`

Same shape as login response: `{ token, user }`.

The user is always created with `role: "citizen"`.

### Errors

| Status | Code | When |
|--------|------|------|
| `409` | `EMAIL_ALREADY_EXISTS` | Email already registered |
| `422` | `VALIDATION_ERROR` | Invalid phone, short password |

---

# 2. Complaints

## `POST /api/v1/complaints`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`citizen`, `admin`) |
| **Frontend page** | `app.complaints.new.tsx` |
| **Backend module** | `modules/complaints/` |
| **Developer** | Dev 3 (P1) |

### Request — `multipart/form-data`

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `title` | `string` | ✅ | Max 200 chars |
| `description` | `string` | ✅ | Max 2000 chars |
| `category` | `Category` | ✅ | From shared enum |
| `originalLanguage` | `string` | ✅ | Language code: `en`, `hi`, `te`, `ta`, `kn`, `ml`, `mr`, `bn` |
| `address` | `string` | ✅ | Free-text address |
| `ward` | `string` | ✅ | Ward identifier |
| `lat` | `number` | ✅ | Latitude (-90 to 90) |
| `lng` | `number` | ✅ | Longitude (-180 to 180) |
| `isEmergency` | `boolean` | ❌ | Default: `false` |
| `emergencyType` | `EmergencyType` | ❌ | Required if `isEmergency=true` |
| `images` | `File[]` | ❌ | Max 4 images, max 10MB each, JPEG/PNG/WebP |
| `voiceNote` | `File` | ❌ | WAV/WebM/MP3, max 30MB |
| `aiCategoryConfidence` | `number` | ❌ | Frontend sends the AI result if user ran categorisation |
| `aiPriority` | `Priority` | ❌ | Frontend's AI-suggested priority |

### Response — `201 Created`

Returns the full `Complaint` object (see [Complaint schema](#complaint-object-schema) below).

### Errors

| Status | Code | When |
|--------|------|------|
| `401` | `UNAUTHORIZED` | Missing or invalid token |
| `403` | `FORBIDDEN` | Officer role cannot create complaints |
| `422` | `VALIDATION_ERROR` | Missing required fields |

---

## `GET /api/v1/complaints`

| | |
|---|---|
| **Auth** | ✅ Bearer token (all roles) |
| **Frontend page** | `app.complaints.index.tsx`, `app.dashboard.tsx` |
| **Backend module** | `modules/complaints/` |
| **Developer** | Dev 3 (P1) |

### Query Parameters

| Param | Type | Default | Notes |
|-------|------|---------|-------|
| `status` | `ComplaintStatus` | — | Filter by status |
| `category` | `Category` | — | Filter by category |
| `priority` | `Priority` | — | Filter by priority |
| `search` | `string` | — | Search in reference, title, description, address, ward |
| `page` | `int` | `1` | Page number |
| `per_page` | `int` | `20` | Items per page (max 100) |
| `sort` | `string` | `createdAt` | Sort field |
| `order` | `asc\|desc` | `desc` | Sort direction |

### Response — `200 OK`

```json
{
  "data": [ /* Complaint[] */ ],
  "total": 142,
  "page": 1,
  "per_page": 20
}
```

### Visibility Rules (enforced server-side)

| Role | Sees |
|------|------|
| `citizen` | Only their own complaints (`citizenId = current_user.id`) |
| `officer` | Complaints assigned to them OR in their department |
| `admin` | All complaints |

---

## `GET /api/v1/complaints/:id`

| | |
|---|---|
| **Auth** | ✅ Bearer token (all roles) |
| **Frontend page** | `app.complaints.$id.tsx` |
| **Backend module** | `modules/complaints/` |
| **Developer** | Dev 3 (P1) |

### Response — `200 OK`

Returns full `Complaint` object including `timeline[]`, `remarks[]`, `aiFactors[]`, `visionDetections[]`.

### Error — `404 Not Found`

```json
{ "error": true, "message": "Complaint not found.", "code": "COMPLAINT_NOT_FOUND" }
```

---

## `PATCH /api/v1/complaints/:id/status`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`officer`, `admin`) |
| **Frontend page** | `app.complaints.$id.tsx` |
| **Backend module** | `modules/complaints/` |
| **Developer** | Dev 3 (P1) |

### Request

```json
{
  "status": "IN_PROGRESS",
  "note": "Field team dispatched to location."
}
```

| Field | Type | Required | Validation |
|-------|------|----------|-----------|
| `status` | `ComplaintStatus` | ✅ | Must be a valid forward transition |
| `note` | `string` | ❌ | Max 500 chars |

### Response — `200 OK`

Returns updated `Complaint` object.

### Side Effects

- Appends a `TimelineEvent` with `status`, `title`, `note`, `actor`
- Creates a `Notification` to the citizen
- Logs an `AuditLog` entry (`STATUS_UPDATED` or `RESOLUTION`)

---

## `POST /api/v1/complaints/:id/remarks`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`officer`, `admin`) |
| **Frontend page** | `app.complaints.$id.tsx` |
| **Backend module** | `modules/complaints/` |
| **Developer** | Dev 3 (P1) |

### Request

```json
{
  "text": "Inspected site. Pothole is approximately 2ft deep."
}
```

### Response — `201 Created`

```json
{
  "id": "rem-uuid",
  "author": "Suresh Reddy",
  "at": "2026-08-06T14:30:00.000Z",
  "text": "Inspected site. Pothole is approximately 2ft deep."
}
```

---

## `PATCH /api/v1/complaints/:id/assign`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`admin`) |
| **Frontend page** | `app.complaints.$id.tsx` |
| **Backend module** | `modules/complaints/` |
| **Developer** | Dev 3 (P1) |

### Request

```json
{
  "officerId": "off-2"
}
```

### Response — `200 OK`

Returns updated `Complaint` object with `officerId` set and status moved to `ASSIGNED`.

### Side Effects

- Appends `ASSIGNMENT` `TimelineEvent`
- Sends `Notification` to the officer (`kind: "assignment"`)
- Logs `AuditLog` entry (`ASSIGNMENT`)

---

## `POST /api/v1/complaints/:id/merge`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`officer`, `admin`) |
| **Frontend page** | `app.complaints.$id.tsx` |
| **Backend module** | `modules/complaints/` |
| **Developer** | Dev 3 (P1) |

### Request

```json
{
  "intoId": "cmp-existing-123"
}
```

### Response — `200 OK`

Returns updated complaint with `status: "CLOSED"`, `duplicateOf: "cmp-existing-123"`.

---

## Complaint Object Schema

```json
{
  "id": "cmp-uuid",
  "reference": "SAT-2026-0142",
  "title": "Large pothole near Jubilee Hills check post",
  "description": "Deep pothole on Road No. 36...",
  "originalLanguage": "en",
  "translated": false,
  "category": "Roads",
  "aiCategoryConfidence": 0.91,
  "priority": "HIGH",
  "status": "ASSIGNED",
  "isEmergency": false,
  "emergencyType": null,
  "departmentId": "dept-1",
  "officerId": "off-2",
  "citizenId": "cit-1",
  "citizenName": "Ananya Sharma",
  "ward": "Ward 12 · Banjara Hills",
  "address": "Road No. 36, Jubilee Hills",
  "lat": 17.4239,
  "lng": 78.4138,
  "createdAt": "2026-08-05T04:30:00.000Z",
  "updatedAt": "2026-08-06T10:15:00.000Z",
  "slaDueAt": "2026-08-08T04:30:00.000Z",
  "resolvedAt": null,
  "images": ["/uploads/images/cmp-uuid-1.jpg"],
  "hasVoiceNote": false,
  "voiceTranscript": null,
  "aiSummary": "Citizen-reported road issue at Jubilee Hills. AI priority HIGH based on severity language and location sensitivity.",
  "aiFactors": [
    { "label": "Severity language", "weight": 0.34, "detail": "Signals: pothole, dangerous" },
    { "label": "Category risk profile", "weight": 0.28, "detail": "Roads issues average 72h SLA" },
    { "label": "Location sensitivity", "weight": 0.22, "detail": "Ward 12 density and prior report history" },
    { "label": "Evidence quality", "weight": 0.16, "detail": "1 image analysed by vision model" }
  ],
  "visionDetections": [
    { "label": "Pothole", "confidence": 0.93 },
    { "label": "Waterlogging", "confidence": 0.41 }
  ],
  "duplicateOf": null,
  "duplicateScore": null,
  "upvotes": 12,
  "timeline": [
    {
      "id": "tl-uuid",
      "at": "2026-08-05T04:30:00.000Z",
      "status": "NEW",
      "title": "Complaint registered",
      "note": "Auto-routed to Roads & Infrastructure with AI category Roads (91% confidence).",
      "actor": "Ananya Sharma"
    }
  ],
  "remarks": [
    {
      "id": "rem-uuid",
      "author": "Suresh Reddy",
      "at": "2026-08-06T10:15:00.000Z",
      "text": "Inspected site. Pothole is approximately 2ft deep."
    }
  ]
}
```

---

# 3. Incidents

## `GET /api/v1/incidents`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`officer`, `admin`) |
| **Frontend page** | `app.incidents.tsx` |
| **Backend module** | `modules/incidents/` |
| **Developer** | Dev 3 (P3) |

### Query Parameters

Same pagination/filter pattern as complaints: `status`, `priority`, `category`, `search`, `page`, `per_page`, `sort`, `order`.

### Response — `200 OK`

```json
{
  "data": [
    {
      "id": "inc-uuid",
      "title": "Recurring pothole cluster — Road No. 36",
      "category": "Roads",
      "priority": "HIGH",
      "priorityScore": 78,
      "status": "OPEN",
      "linkedComplaintIds": ["cmp-1", "cmp-5", "cmp-12"],
      "linkedComplaintCount": 3,
      "departmentId": "dept-1",
      "assignedOfficerId": "off-2",
      "lat": 17.4239,
      "lng": 78.4138,
      "ward": "Ward 12 · Banjara Hills",
      "aiSummary": "Three separate citizen reports of potholes within 50m radius...",
      "createdAt": "2026-08-05T04:30:00.000Z",
      "updatedAt": "2026-08-06T10:15:00.000Z"
    }
  ],
  "total": 42,
  "page": 1,
  "per_page": 20
}
```

---

## `GET /api/v1/incidents/:id`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`officer`, `admin`) |
| **Frontend page** | `app.incidents.tsx` (detail modal/view) |
| **Backend module** | `modules/incidents/` |
| **Developer** | Dev 3 (P3) |

### Response — `200 OK`

Full incident object with `linkedComplaints: Complaint[]`, `priorityExplanation: AiFactor[]`, `timeline: TimelineEvent[]`.

---

## `PATCH /api/v1/incidents/:id/status`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`officer`, `admin`) |
| **Frontend page** | `app.incidents.tsx` |
| **Backend module** | `modules/incidents/` |
| **Developer** | Dev 3 (P3) |

### Request

```json
{
  "status": "RESOLVED",
  "note": "All potholes filled with hot-mix asphalt."
}
```

---

# 4. AI Inference

> These endpoints are called **during complaint creation** (before pipeline). They enable the multi-step AI-assisted form.

## `POST /api/v1/ai/categorize`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`citizen`, `admin`) |
| **Frontend page** | `app.complaints.new.tsx` |
| **Backend module** | `agents/nlp/` via `api/v1/ai.py` |
| **Developer** | Dev 1 (P2) |

### Request

```json
{
  "text": "There is a massive pothole on Road No. 36 near the check post. Several accidents have occurred."
}
```

### Response — `200 OK`

```json
{
  "category": "Roads",
  "confidence": 0.87,
  "alternatives": [
    { "category": "Public Safety", "confidence": 0.62 },
    { "category": "Drainage", "confidence": 0.44 }
  ],
  "priority": "HIGH",
  "emergency": false,
  "keywords": ["pothole", "road", "accident"]
}
```

| Field | Type | Description |
|-------|------|-------------|
| `category` | `Category` | Primary AI-predicted category |
| `confidence` | `float` | 0.0 – 1.0 confidence score |
| `alternatives` | `{category, confidence}[]` | Up to 3 alternative categories |
| `priority` | `Priority` | AI-suggested priority level |
| `emergency` | `boolean` | Whether emergency keywords detected |
| `keywords` | `string[]` | Matched signal words (max 6) |

---

## `POST /api/v1/ai/duplicate-check`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`citizen`, `admin`) |
| **Frontend page** | `app.complaints.new.tsx` |
| **Backend module** | `agents/duplicate/` via `api/v1/ai.py` |
| **Developer** | Dev 1 (P2) |

### Request

```json
{
  "text": "Pothole on Road No. 36 near Jubilee Hills check post",
  "category": "Roads"
}
```

### Response — `200 OK`

```json
[
  {
    "complaint": { /* Complaint summary object */ },
    "score": 0.87
  },
  {
    "complaint": { /* ... */ },
    "score": 0.72
  }
]
```

Returns the top 3 most similar existing complaints. Frontend filters `score > 0.55`.

The `complaint` object in the response is a **summary** (not full): `id`, `reference`, `title`, `description`, `category`, `status`, `address`, `createdAt`.

---

## `POST /api/v1/ai/vision`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`citizen`, `admin`) |
| **Frontend page** | `app.complaints.new.tsx` |
| **Backend module** | `agents/cv/` via `api/v1/ai.py` |
| **Developer** | Dev 4 (P4) |

### Request — `multipart/form-data`

| Field | Type | Required |
|-------|------|----------|
| `image` | `File` | ✅ |

### Response — `200 OK`

```json
{
  "detections": [
    { "label": "Pothole", "confidence": 0.93 },
    { "label": "Waterlogging", "confidence": 0.41 }
  ],
  "caption": "Frame shows pothole occupying an estimated 38% of the roadway surface."
}
```

| Field | Type | Description |
|-------|------|-------------|
| `detections` | `{label, confidence}[]` | YOLOv8 detection results |
| `caption` | `string` | Vision reasoning description |

---

## `POST /api/v1/ai/translate`

| | |
|---|---|
| **Auth** | ✅ Bearer token (all roles) |
| **Frontend page** | `app.complaints.new.tsx`, `app.complaints.$id.tsx` |
| **Backend module** | `agents/speech/` via `api/v1/ai.py` |
| **Developer** | Dev 1 (P2) |

### Request

```json
{
  "text": "सड़क पर एक बड़ा गड्ढा है और कई दुर्घटनाएँ हो चुकी हैं।"
}
```

### Response — `200 OK`

```json
{
  "translated": "There is a large pothole on the road and several accidents have occurred.",
  "detectedLanguage": "hi",
  "note": "Translated to English by the SATHARK multilingual pipeline (IndicTrans2 compatible)."
}
```

---

## `POST /api/v1/ai/transcribe`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`citizen`, `admin`) |
| **Frontend page** | `app.complaints.new.tsx` |
| **Backend module** | `agents/speech/` via `api/v1/ai.py` |
| **Developer** | Dev 1 (P2) |

### Request — `multipart/form-data`

| Field | Type | Required |
|-------|------|----------|
| `audio` | `File` | ✅ |
| `language` | `string` | ❌ (auto-detect if omitted) |

### Response — `200 OK`

```json
{
  "transcript": "There is a serious problem in our lane and nobody from the department has visited despite several calls. Please take action immediately.",
  "detectedLanguage": "en",
  "confidence": 0.94
}
```

---

# 5. Pipeline

## `POST /api/v1/pipeline/:complaint_id/run`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`admin`, or system trigger) |
| **Frontend page** | Called after complaint creation (not directly by a page) |
| **Backend module** | `pipeline/` |
| **Developer** | Dev 3 (P3) |

### Request

No body. The complaint ID is in the URL.

### Response — `200 OK`

```json
{
  "complaintId": "cmp-uuid",
  "incidentId": "inc-uuid",
  "action": "CREATED_NEW_INCIDENT",
  "stages": {
    "speech": { "status": "SKIPPED", "durationMs": 0 },
    "nlp": { "status": "SUCCESS", "durationMs": 340, "category": "Roads", "severity": "high" },
    "cv": { "status": "SUCCESS", "durationMs": 1200, "detections": 2 },
    "duplicate": { "status": "SUCCESS", "durationMs": 280, "isDuplicate": false },
    "priority": { "status": "SUCCESS", "durationMs": 12, "score": 78, "level": "HIGH" },
    "summarization": { "status": "SUCCESS", "durationMs": 520, "summaryLength": 142 }
  },
  "totalDurationMs": 2352
}
```

| `action` value | Meaning |
|----------------|---------|
| `CREATED_NEW_INCIDENT` | New incident created from this complaint |
| `ATTACHED_TO_INCIDENT` | Complaint linked to existing incident as duplicate |

### Error — `404 Not Found`

```json
{ "error": true, "message": "Complaint not found.", "code": "COMPLAINT_NOT_FOUND" }
```

### Error — `422 Pipeline Failure`

```json
{
  "error": true,
  "message": "NLP agent failed: Groq API rate limit exceeded.",
  "code": "PIPELINE_STAGE_FAILED",
  "failedStage": "nlp"
}
```

---

# 6. Users

## `GET /api/v1/users`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`admin`) |
| **Frontend page** | `app.users.tsx`, `app.officers.tsx`, `app.complaints.$id.tsx` (officer picker) |
| **Backend module** | `modules/users/` |
| **Developer** | Dev 3 (P1) |

### Query Parameters

| Param | Type | Notes |
|-------|------|-------|
| `role` | `Role` | Filter by role |
| `status` | `active\|disabled` | Filter by account status |
| `search` | `string` | Search name, email |
| `page`, `per_page` | `int` | Pagination |

### Response — `200 OK`

```json
{
  "data": [
    {
      "id": "off-2",
      "name": "Suresh Reddy",
      "email": "officer@sathark.in",
      "phone": "+91 80123 45678",
      "role": "officer",
      "departmentId": "dept-1",
      "designation": "Ward Engineer",
      "ward": "Ward 12 · Banjara Hills",
      "status": "active",
      "joinedAt": "2025-06-15T05:30:00.000Z",
      "avatarSeed": "Suresh Reddy",
      "resolved": 87,
      "assigned": 14,
      "avgResponseHours": 18.4,
      "rating": 4.3
    }
  ],
  "total": 35,
  "page": 1,
  "per_page": 20
}
```

---

## `PATCH /api/v1/users/:id`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`admin`, or self for profile update) |
| **Frontend page** | `app.users.tsx`, `app.profile.tsx` |
| **Backend module** | `modules/users/` |
| **Developer** | Dev 3 (P1) |

### Request

```json
{
  "name": "Suresh Reddy",
  "phone": "+91 80123 45678",
  "designation": "Senior Ward Engineer",
  "departmentId": "dept-1",
  "ward": "Ward 12 · Banjara Hills"
}
```

All fields are optional — partial update.

### Response — `200 OK`

Returns updated `AppUser` object.

---

## `PATCH /api/v1/users/:id/toggle-status`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`admin`) |
| **Frontend page** | `app.users.tsx` |
| **Backend module** | `modules/users/` |
| **Developer** | Dev 3 (P1) |

### Request

No body. Toggles between `active` and `disabled`.

### Response — `200 OK`

```json
{ "id": "off-2", "status": "disabled" }
```

---

# 7. Departments

## `GET /api/v1/departments`

| | |
|---|---|
| **Auth** | ✅ Bearer token (all roles) |
| **Frontend page** | `app.departments.tsx`, `app.dashboard.tsx`, `app.complaints.new.tsx` |
| **Backend module** | `modules/departments/` |
| **Developer** | Dev 3 (P3) |

### Response — `200 OK`

```json
[
  {
    "id": "dept-1",
    "name": "Roads & Infrastructure",
    "code": "RDS",
    "head": "K. Ramesh Babu",
    "email": "rds@sathark.gov.in",
    "phone": "+91 40 21234567",
    "categories": ["Roads", "Fallen Trees"],
    "officers": 8,
    "slaHours": 72,
    "active": true
  }
]
```

No pagination — full list returned (expected < 15 departments).

---

## `PUT /api/v1/departments/:id`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`admin`) |
| **Frontend page** | `app.departments.tsx` |
| **Backend module** | `modules/departments/` |
| **Developer** | Dev 3 (P3) |

### Request

Full `Department` object (upsert).

### Response — `200 OK`

Returns updated `Department` object.

---

# 8. Notifications

## `GET /api/v1/notifications`

| | |
|---|---|
| **Auth** | ✅ Bearer token (all roles) |
| **Frontend page** | `Topbar.tsx`, `app.notifications.tsx` |
| **Backend module** | `modules/notifications/` |
| **Developer** | Dev 3 (P1) |

### Response — `200 OK`

```json
[
  {
    "id": "ntf-uuid",
    "userId": "cit-1",
    "audience": "citizen",
    "title": "SAT-2026-0142 registered",
    "body": "Your roads complaint is queued for AI triage and departmental routing.",
    "at": "2026-08-06T12:00:00.000Z",
    "read": false,
    "kind": "status",
    "complaintId": "cmp-uuid"
  }
]
```

### Visibility Rules

- Returns notifications where `audience` matches the user's role OR `audience = "all"`

---

## `PATCH /api/v1/notifications/:id/read`

| | |
|---|---|
| **Auth** | ✅ Bearer token (all roles) |
| **Frontend page** | `app.notifications.tsx` |
| **Backend module** | `modules/notifications/` |
| **Developer** | Dev 3 (P1) |

### Request

```json
{ "read": true }
```

### Response — `200 OK`

```json
{ "id": "ntf-uuid", "read": true }
```

---

## `PATCH /api/v1/notifications/read-all`

| | |
|---|---|
| **Auth** | ✅ Bearer token (all roles) |
| **Frontend page** | `Topbar.tsx` |
| **Backend module** | `modules/notifications/` |
| **Developer** | Dev 3 (P1) |

### Request

No body.

### Response — `200 OK`

```json
{ "updated": 5 }
```

---

# 9. Audit Logs

## `GET /api/v1/audit-logs`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`admin`) |
| **Frontend page** | `app.audit-logs.tsx` |
| **Backend module** | `ai_logs/` + system audit |
| **Developer** | Dev 2 (P2) for AI logs, Dev 3 (P3) for system audit |

### Query Parameters

| Param | Type | Notes |
|-------|------|-------|
| `action` | `AuditAction` | Filter by action type |
| `actor` | `string` | Filter by actor name |
| `search` | `string` | Search target and detail |
| `page`, `per_page` | `int` | Pagination |

### Response — `200 OK`

```json
{
  "data": [
    {
      "id": "log-uuid",
      "at": "2026-08-06T12:00:00.000Z",
      "actor": "Ananya Sharma",
      "actorRole": "citizen",
      "action": "COMPLAINT_SUBMITTED",
      "target": "SAT-2026-0142",
      "ip": "10.12.4.87",
      "detail": "Complaint SAT-2026-0142 created with AI category Roads"
    }
  ],
  "total": 234,
  "page": 1,
  "per_page": 20
}
```

---

# 10. Analytics

## `GET /api/v1/analytics/dashboard`

| | |
|---|---|
| **Auth** | ✅ Bearer token (`officer`, `admin`) |
| **Frontend page** | `app.dashboard.tsx`, `app.analytics.tsx` |
| **Backend module** | `modules/complaints/` + `modules/incidents/` |
| **Developer** | Dev 3 (P3) |

### Response — `200 OK`

```json
{
  "kpis": {
    "total": 142,
    "open": 67,
    "resolved": 75,
    "emergency": 8,
    "critical": 5,
    "resolutionRate": 53,
    "avgResolutionHours": 42.3,
    "slaBreached": 12
  },
  "monthlyTrend": [
    { "label": "Sep", "registered": 8, "resolved": 5, "emergency": 1 },
    { "label": "Oct", "registered": 12, "resolved": 9, "emergency": 0 }
  ],
  "byCategory": [
    { "label": "Roads", "value": 28 },
    { "label": "Garbage", "value": 22 }
  ],
  "byPriority": [
    { "label": "LOW", "value": 35 },
    { "label": "MEDIUM", "value": 52 },
    { "label": "HIGH", "value": 40 },
    { "label": "CRITICAL", "value": 15 }
  ],
  "byStatus": [
    { "label": "NEW", "value": 18 },
    { "label": "UNDER REVIEW", "value": 12 }
  ],
  "departmentPerformance": [
    {
      "id": "dept-1",
      "label": "RDS",
      "name": "Roads & Infrastructure",
      "total": 28,
      "resolved": 15,
      "open": 13,
      "rate": 54,
      "slaHours": 72,
      "officers": 8
    }
  ]
}
```

> [!NOTE]
> The frontend currently computes analytics client-side from the complaint array (`lib/analytics.ts`). When switching to real API, the backend should return pre-computed aggregates to avoid sending all complaints over the wire.

---

# 11. Health

## `GET /api/v1/health`

| | |
|---|---|
| **Auth** | ❌ None |
| **Frontend page** | — (used by Docker/CI health checks) |
| **Backend module** | `api/v1/health.py` |
| **Developer** | Dev 3 (P3) |

### Response — `200 OK`

```json
{
  "status": "healthy",
  "version": "0.1.0",
  "timestamp": "2026-08-06T12:00:00.000Z",
  "services": {
    "database": "connected",
    "redis": "connected"
  }
}
```

---

# Appendix: Error Response Shape

All errors follow a consistent envelope:

```json
{
  "error": true,
  "message": "Human-readable error description.",
  "code": "ERROR_CODE",
  "details": {}
}
```

### Standard Error Codes

| HTTP Status | Code | Description |
|------------|------|-------------|
| `400` | `BAD_REQUEST` | Malformed request |
| `401` | `UNAUTHORIZED` | Missing or expired JWT |
| `403` | `FORBIDDEN` | Insufficient role permissions |
| `404` | `NOT_FOUND` | Resource does not exist |
| `409` | `CONFLICT` | Duplicate resource (e.g., email) |
| `422` | `VALIDATION_ERROR` | Schema validation failure |
| `429` | `RATE_LIMITED` | Too many requests |
| `500` | `INTERNAL_ERROR` | Unexpected server error |
| `502` | `EXTERNAL_SERVICE_ERROR` | AI provider (Groq/Gemini) failure |

### Validation Error Detail

```json
{
  "error": true,
  "message": "Validation failed.",
  "code": "VALIDATION_ERROR",
  "details": {
    "fields": {
      "email": "Invalid email format.",
      "password": "Must be at least 8 characters."
    }
  }
}
```

---

# Appendix: Developer Ownership Cross-Reference

| Endpoint Group | Backend Module | Dev (Architecture) | Dev (Team Suggestion) |
|---------------|----------------|--------------------|-----------------------|
| Auth | `modules/users/` | Dev 3 | P1 |
| Complaints | `modules/complaints/` | Dev 3 | P1 |
| Incidents | `modules/incidents/` | Dev 3 | P3 |
| AI / Categorize | `agents/nlp/` | Dev 1 | P2 |
| AI / Duplicate | `agents/duplicate/` | Dev 1 | P2 |
| AI / Vision | `agents/cv/` | Dev 1 | P4 |
| AI / Translate | `agents/speech/` | Dev 1 | P2 |
| AI / Transcribe | `agents/speech/` | Dev 1 | P2 |
| Pipeline | `pipeline/` | Dev 3 | P3 |
| Users | `modules/users/` | Dev 3 | P1 |
| Departments | `modules/departments/` | Dev 3 | P3 |
| Notifications | `modules/notifications/` | Dev 3 | P1 |
| Audit Logs | `ai_logs/` | Dev 2 | P2/P3 |
| Analytics | computed | Dev 3 | P3 |
| Health | `api/v1/health.py` | Dev 3 | P3 |

---

> **Document Status**: 🔒 Frozen — changes require frontend + backend sign-off
>
> **Team VYOM** · SATHARK API Contracts v1 · August 2026
