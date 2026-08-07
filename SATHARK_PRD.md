<div align="center">

# 🛡️ SATHARK

### **AI-Powered Civic Incident Intelligence Platform**

---

**Product Requirements Document (PRD)**

| | |
|---|---|
| **Version** | 1.2 |
| **Team** | VYOM |
| **Document Type** | Product Requirements Document |
| **Prepared For** | Hackathon Submission |
| **Status** | ✅ Final (Hackathon MVP) |

</div>

---

## 📑 Table of Contents

| # | Section | # | Section |
|---|---------|---|---------|
| 1 | [Executive Summary](#1-executive-summary) | 15 | [Priority Intelligence Engine](#15-priority-agent) |
| 2 | [Problem Statement](#2-problem-statement) | 16 | [AI Summarization Agent](#16-ai-summarization-agent) |
| 3 | [Existing System](#3-existing-system) | 17 | [NLP Pipeline](#17-nlp-pipeline) |
| 4 | [Proposed Solution](#4-proposed-solution) | 18 | [Computer Vision Pipeline](#18-computer-vision-pipeline) |
| 5 | [Project Objectives](#5-project-objectives) | 19 | [Explainable AI](#19-explainable-ai) |
| 6 | [Project Scope](#6-project-scope) | 20 | [Database Design](#20-database-design) |
| 7 | [System Overview](#7-system-overview) | 21 | [Technology Stack](#21-technology-stack) |
| 8 | [User Roles](#8-user-roles) | 22 | [Mutagent Integration](#22-mutagent-integration) |
| 9 | [Functional Requirements](#9-functional-requirements) | 23 | [Evaluation Strategy](#23-evaluation-strategy) |
| 10 | [Complaint Lifecycle](#10-complaint-lifecycle) | 24 | [Security](#24-security) |
| 11 | [AI Architecture](#11-ai-architecture) | 25 | [Development Roadmap](#25-development-roadmap) |
| 12 | [AI Agent Overview](#12-ai-agent-overview) | 26 | [Team Responsibilities](#26-team-responsibilities) |
| 13 | [Speech Intake Agent](#13-speech-intake-agent) | 27 | [Future Scope](#27-future-scope) |
| 14 | [Triage Agent](#14-triage-agent) | | |

---

# 1. Executive Summary

## Project Name

**Sathark** — *meaning* **Alert**, **Aware**, and **Vigilant**

> Reflecting the platform's goal of enabling proactive and intelligent civic governance.

---

## Vision

Sathark is an **AI-powered Civic Incident Intelligence Platform** that transforms unstructured citizen complaints into structured incidents, continuously evaluates their urgency, and assists government authorities in resolving the most impactful civic issues efficiently.

Unlike traditional grievance portals that treat every complaint as an independent ticket, Sathark intelligently **groups duplicate complaints into a single real-world incident** and **dynamically prioritizes** them using Artificial Intelligence.

The platform combines:

- 🎤 **Speech Understanding & Multilingual Intake**
- 🧠 **Natural Language Processing (NLP)**
- 👁️ **Computer Vision**
- 🔍 **Semantic Search**
- ⚡ **Dynamic Priority Reasoning**
- 📝 **AI-generated Summaries**

to provide a **decision-support layer** for government officers.

---

# 2. Problem Statement

Government grievance portals have simplified complaint registration but still rely heavily on manual processing. Every complaint is treated as an individual ticket regardless of whether multiple citizens are reporting the same issue.

### Core Challenges

```mermaid
mindmap
  root((Grievance System<br>Challenges))
    Duplicate Overload
      Duplicate complaints increase workload
      Officers manually identify related complaints
    Hidden Critical Issues
      Critical incidents remain buried among routine requests
      Prioritization lacks contextual understanding
    Resource Inefficiency
      Limited resources not allocated efficiently
      Long-pending incidents receive no automatic escalation
    Scalability
      Growing complaint volumes
      Reduced responsiveness
```

> [!WARNING]
> As complaint volumes grow, these limitations **reduce the responsiveness and effectiveness** of public service delivery.

---

# 3. Existing System

Current grievance management systems follow a linear, ticket-based workflow:

```mermaid
flowchart LR
    A["👤 Citizen"] --> B["📝 Complaint"]
    B --> C["🎫 Ticket Created"]
    C --> D["👮 Officer Review"]
    D --> E["✅ Issue Resolution"]
```

### The Duplication Problem

Each complaint is processed **independently**, even when multiple citizens report the same issue:

```mermaid
flowchart TD
    subgraph Citizens
        CA["Citizen A<br>Reports Pothole"]
        CB["Citizen B<br>Reports Same Pothole"]
        CC["Citizen C<br>Reports Same Pothole"]
    end

    subgraph Current_System["Current System"]
        CA --> T1["🎫 Ticket 101"]
        CB --> T2["🎫 Ticket 102"]
        CC --> T3["🎫 Ticket 103"]
    end

    T1 --> OFF["👮 Officer handles<br>3 separate tickets"]
    T2 --> OFF
    T3 --> OFF

    style T1 fill:#e74c3c,color:#fff
    style T2 fill:#e74c3c,color:#fff
    style T3 fill:#e74c3c,color:#fff
```

> [!CAUTION]
> Although all three complaints refer to the **same physical issue**, they are handled separately. This increases manual effort and slows resolution.

---

# 4. Proposed Solution

Sathark introduces an **AI intelligence layer** between complaint registration and government action. Instead of managing complaints individually, the platform converts them into **incidents**.

```mermaid
flowchart TD
    subgraph Citizen_Complaints["Citizen Complaints"]
        CA["📝 Complaint A"]
        CB["📝 Complaint B"]
        CC["📝 Complaint C"]
        CD["📝 Complaint D"]
    end

    CA --> AI["🤖 AI Analysis Layer"]
    CB --> AI
    CC --> AI
    CD --> AI

    AI --> INC["🔶 Incident #45<br>Priority: HIGH"]

    INC --> OFF["👮 Government Officer"]

    style AI fill:#6c5ce7,color:#fff
    style INC fill:#fdcb6e,color:#2d3436
```

### How It Works

Multiple complaints become **evidence** supporting **one incident**. The AI continuously updates the incident's priority as:

| Trigger | Effect |
|---------|--------|
| New complaints arrive | Complaint count increases → priority may rise |
| Evidence increases | Visual/NLP confidence improves |
| Time passes | Incident aging raises urgency |
| Public impact changes | Context-aware reprioritization |

> [!IMPORTANT]
> Government officers focus on resolving **incidents** instead of individual **complaints**.

---

# 5. Project Objectives

```mermaid
flowchart LR
    O1["🎯 Objective 1<br>Reduce Duplicates"] --> O2["🎯 Objective 2<br>Auto-Verify Evidence"]
    O2 --> O3["🎯 Objective 3<br>Dynamic Priority"]
    O3 --> O4["🎯 Objective 4<br>AI Summaries"]
    O4 --> O5["🎯 Objective 5<br>Explainable AI"]
    O5 --> O6["🎯 Objective 6<br>Improve Efficiency"]

    style O1 fill:#0984e3,color:#fff
    style O2 fill:#00b894,color:#fff
    style O3 fill:#6c5ce7,color:#fff
    style O4 fill:#e17055,color:#fff
    style O5 fill:#fdcb6e,color:#2d3436
    style O6 fill:#d63031,color:#fff
```

| # | Objective | Description |
|---|-----------|-------------|
| 1 | **Reduce Duplicates** | Cluster similar complaints into a single incident |
| 2 | **Auto-Verify Evidence** | Validate visual evidence using Computer Vision for supported categories |
| 3 | **Dynamic Priority** | Prioritize based on multiple contextual factors, not static rules |
| 4 | **AI Summaries** | Generate concise summaries to reduce officer reading time |
| 5 | **Explainable AI** | Provide transparent, justifiable AI decisions |
| 6 | **Improve Efficiency** | Enhance response without replacing existing systems |

---

# 6. Project Scope

## ✅ Included in Hackathon MVP

### Supported Complaint Categories

| Category | NLP Support | Computer Vision |
|----------|:-----------:|:---------------:|
| Road Issues | ✅ | ✅ (Potholes) |
| Flood | ✅ | ✅ |
| Garbage | ✅ | ✅ |
| Electricity | ✅ | ❌ |
| Other Services | ✅ | ❌ |

> [!NOTE]
> Computer Vision is limited to **Road**, **Flood**, and **Garbage** because reliable datasets are available and they effectively demonstrate multimodal capabilities.

### AI Features

- ✅ Speech-to-Text Intake (Voice Complaints)
- ✅ Multilingual Speech Detection & Translation
- ✅ Complaint Understanding
- ✅ Duplicate Detection
- ✅ Incident Creation
- ✅ Dynamic Priority
- ✅ AI Summarization
- ✅ Explainable Reasoning

### User Roles

- 👤 Citizen
- 👮 Government Officer
- 🔧 Administrator

### Core Features

- 📝 Complaint Registration (Text or Voice)
- 📊 Incident Tracking
- 📅 Status Timeline
- 🔔 Notifications
- ⚡ AI Prioritization
- 📋 AI Summaries
- 🔗 Duplicate Complaint Detection

---

## ❌ Out of Scope (Future Work)

| Feature | Reason |
|---------|--------|
| Multiple government departments | Complexity |
| Multi-city deployment | Scale |
| Resource allocation recommendations | Beyond MVP |
| Predictive maintenance | Requires historical data |
| Drone/satellite imagery | Hardware dependency |
| IoT sensor integration | Infrastructure |
| Advanced admin analytics | Time constraints |

> These are identified as future enhancements to maintain a **focused and achievable MVP**.

---

# 7. System Overview

The overall system consists of three major components:

```mermaid
flowchart TD
    subgraph CL["📱 Complaint Processing Layer"]
        CIT["👤 Citizen"] --> CS["📝 Complaint Submission<br>Text or Voice"]
    end

    subgraph AIL["🤖 AI Intelligence Layer"]
        CS --> API["⚙️ FastAPI Backend"]
        API --> SIA["🎤 SPEECH INTAKE AGENT"]
        SIA --> TA["🔍 TRIAGE AGENT"]
        TA --> DB["🗄️ Incident Database"]
        DB --> PA["⚡ PRIORITY AGENT"]
        PA --> SA["📋 AI SUMMARIZATION"]
    end

    subgraph GD["🖥️ Government Dashboard"]
        SA --> OD["👮 Officer Dashboard"]
        OD --> RES["✅ Resolution"]
        RES --> NOT["🔔 Citizen Notification"]
    end

    style CL fill:#dfe6e9,color:#2d3436
    style AIL fill:#a29bfe,color:#2d3436
    style GD fill:#55efc4,color:#2d3436
    style SIA fill:#e84393,color:#fff
    style TA fill:#6c5ce7,color:#fff
    style PA fill:#e17055,color:#fff
    style SA fill:#00b894,color:#fff
```

> [!IMPORTANT]
> The platform is designed around the concept that **complaints are evidence**, while **incidents are the entities managed by government authorities**.

---

# 8. User Roles

## 8.1 👤 Citizen

### Purpose

The citizen is the **primary source of information** in the system. Citizens report civic issues and monitor the progress of their complaints.

> The citizen does **not** interact directly with incidents. They only interact with their own complaints.

### Responsibilities

```mermaid
mindmap
  root((Citizen))
    Account
      Register / Login
      Profile Management
    Complaints
      Submit Complaints
      Text or Voice Input
      View History
      Track Status
    Feedback
      Verify Resolution
      Receive Notifications
```

---

### Citizen Dashboard

```
┌──────────────────────────────────────────────┐
│                  🛡️ SATHARK                   │
├──────────────────────────────────────────────┤
│                                              │
│  Welcome, Vinay                              │
│                                              │
│  ┌──────────────────────────────────────┐    │
│  │     [ + Register Complaint ]         │    │
│  └──────────────────────────────────────┘    │
│                                              │
│  📋 My Complaints                            │
│  ├── 🟢 Active                               │
│  ├── 🔵 In Progress                          │
│  └── ✅ Resolved                              │
│                                              │
│  🔔 Notifications                            │
│  ├── SAT-0102 Under Review                   │
│  └── SAT-0051 Resolved                       │
│                                              │
│  👤 Profile    🚪 Logout                      │
└──────────────────────────────────────────────┘
```

---

### Complaint Registration Flow

```mermaid
flowchart TD
    S1["📂 Step 1<br>Choose Category"] --> S2["🎤 Step 2<br>Choose Input Mode<br>Text or Voice"]
    S2 --> S2A["📝 Text Input<br>Write Description"]
    S2 --> S2B["🎙️ Voice Input<br>Record Complaint"]
    S2A --> S3["⏱️ Step 3<br>Expected Resolution<br>-Optional-"]
    S2B --> S3
    S3 --> S4["📍 Step 4<br>Provide Location"]
    S4 --> S5["📷 Step 5<br>Upload Image"]
    S5 --> S6["✅ Complaint Submitted<br>SAT-2026-00152"]

    style S1 fill:#0984e3,color:#fff
    style S2 fill:#e84393,color:#fff
    style S2A fill:#0984e3,color:#fff
    style S2B fill:#0984e3,color:#fff
    style S3 fill:#74b9ff,color:#2d3436
    style S4 fill:#0984e3,color:#fff
    style S5 fill:#0984e3,color:#fff
    style S6 fill:#00b894,color:#fff
```

#### Step 1 – Choose Category

| Category | CV Support |
|----------|:----------:|
| Road | ✅ |
| Flood | ✅ |
| Garbage | ✅ |
| Electricity | ❌ |
| Other Services | ❌ |

#### Step 2 – Choose Input Mode

The citizen selects how to describe their complaint:

| Mode | Description |
|------|-------------|
| 📝 **Text Input** | Citizen types the complaint in natural language |
| 🎙️ **Voice Input** | Citizen records a voice message describing the issue |

> **Text Example:** *"Large pothole near CBIT main gate. Two bikes have already slipped because of it."*

> **Voice Example:** Citizen records a voice message in any supported language. The Speech Intake Agent transcribes and translates it automatically.

Voice complaints are automatically transcribed by the **Speech Intake Agent** before entering the AI pipeline.

#### Step 3 – Expected Resolution Time (Optional)

| Option | Note |
|--------|------|
| 3 Days | |
| 7 Days | |
| 15 Days | |
| 30 Days | |
| Custom | |

> [!NOTE]
> This value is stored only as **citizen expectation**. It is **not** used for priority calculation.

#### Step 4 – Location

The citizen can provide location using any of:
- 📍 GPS Location
- 📌 Pin on Map
- 🏠 Address

Coordinates become one of the inputs for **duplicate detection**.

#### Step 5 – Image Upload

For unsupported categories, the system displays:

> *"Image verification for this category is currently unavailable. Support will be added in future versions."*

---

### Complaint History and Filters

| Filter | Description |
|--------|-------------|
| All | Show all complaints |
| Open | Newly submitted |
| Under Review | AI processed |
| In Progress | Work started |
| Resolved | Officer resolved |
| Closed | Citizen verified |

Each complaint card displays: **Complaint ID**, **Category**, **Current Status**, **Input Type (Text/Voice)**, **Created Date**, **Last Updated**

---

### Complaint Status Timeline

```mermaid
flowchart TD
    A["📝 Complaint Submitted"] --> B["🔍 Under Review"]
    B --> C["🔧 In Progress"]
    C --> D["✅ Resolved"]
    D --> E["👤 Verified by Citizen"]
    E --> F["🔒 Closed"]

    style A fill:#74b9ff,color:#2d3436
    style B fill:#a29bfe,color:#fff
    style C fill:#ffeaa7,color:#2d3436
    style D fill:#55efc4,color:#2d3436
    style E fill:#00b894,color:#fff
    style F fill:#636e72,color:#fff
```

---

### Citizen Resolution Verification

```mermaid
flowchart TD
    RES["✅ Officer Marks Resolved"] --> Q{"Is your issue<br>resolved?"}
    Q -->|YES| CLOSED["🔒 Complaint Closed"]
    Q -->|NO| REVIEW["🔍 Back to Under Review"]

    style Q fill:#fdcb6e,color:#2d3436
    style CLOSED fill:#00b894,color:#fff
    style REVIEW fill:#e17055,color:#fff
```

---

## 8.2 👮 Government Officer

### Purpose

The officer resolves **incidents** generated by the AI system. Unlike the citizen, the officer works primarily with incidents while still having access to the underlying complaints for evidence.

### Responsibilities

```mermaid
mindmap
  root((Officer))
    Incident Management
      View Incident Queue
      Apply Filters
      Review Details
    AI Insights
      Read AI Summaries
      View Priority Explanation
      View Original Transcript
      View English Translation
    Actions
      Update Status
      Upload Resolution Proof
      Mark Resolved
    Evidence
      View Complaint Evidence
      Review Images
```

---

### Officer Dashboard

```
┌──────────────────────────────────────────────────────┐
│                 👮 Officer Dashboard                  │
├──────────────────────────────────────────────────────┤
│                                                      │
│  📊 Today's Overview                                 │
│  ┌────────┬────────────┬────────────┬──────────┐    │
│  │ Open   │ Under      │ In         │ Resolved │    │
│  │ 12     │ Review: 8  │ Progress: 5│ Today: 3 │    │
│  └────────┴────────────┴────────────┴──────────┘    │
│                                                      │
│  🔽 Filters                                         │
│  ┌─────────────┬──────────────┬──────────────┐      │
│  │ Category    │ Priority     │ Status       │      │
│  │ • All       │ • Critical   │ • All        │      │
│  │ • Road      │ • High       │ • Open       │      │
│  │ • Flood     │ • Medium     │ • Under Rev  │      │
│  │ • Garbage   │ • Low        │ • In Prog    │      │
│  │ • Electric  │              │ • Resolved   │      │
│  │ • Other     │              │              │      │
│  └─────────────┴──────────────┴──────────────┘      │
│                                                      │
│  📋 Incident List (sorted by priority)               │
│  ┌──────────────────────────────────────────────┐   │
│  │ 🔴 INC-0045 │ Road │ HIGH (91) │ 14 reports │   │
│  │ 🔴 INC-0038 │ Flood│ HIGH (87) │ 9 reports  │   │
│  │ 🟡 INC-0051 │ Garb │ MED  (62) │ 5 reports  │   │
│  │ 🟢 INC-0049 │ Road │ LOW  (31) │ 2 reports  │   │
│  └──────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────┘
```

---

### Incident Detail View

#### AI Summary Example

> *"Fourteen complaints have been received regarding a severe pothole near CBIT Main Gate. Citizens report multiple bike skidding incidents. Image analysis confirms significant road damage occupying approximately one lane. The issue has remained unresolved for nine days."*

#### Multilingual Display

The Officer Dashboard displays the following for voice-submitted complaints:

| Field | Description |
|-------|-------------|
| **Original Transcript** | The citizen's complaint in the detected language |
| **English Translation** | Automatically translated version |
| **AI Summary** | Generated summary of the incident |

#### AI Priority Explanation

```
┌─────────────────────────────────────────┐
│  Priority: HIGH (91/100)                │
│                                         │
│  Reason Breakdown                       │
│  ├── Visual Severity .......... +28     │
│  ├── Near School .............. +20     │
│  ├── Incident Aging ........... +15     │
│  ├── Duplicate Growth ......... +14     │
│  ├── Strong Evidence .......... +8      │
│  └── High Severity Language ... +6      │
└─────────────────────────────────────────┘
```

#### Officer Action Flow

```mermaid
flowchart LR
    UR["🔍 Under Review"] --> SW["🔧 Start Work"]
    SW --> IP["⚙️ In Progress"]
    IP --> UP["📷 Upload Resolution Image"]
    UP --> RES["✅ Resolved"]

    style UR fill:#a29bfe,color:#fff
    style SW fill:#74b9ff,color:#2d3436
    style IP fill:#ffeaa7,color:#2d3436
    style UP fill:#fab1a0,color:#2d3436
    style RES fill:#00b894,color:#fff
```

---

## 8.3 🔧 Administrator

### Purpose

The Administrator is responsible for **overall system management** only.

### Responsibilities

- Manage users
- Manage officer accounts
- View overall complaint statistics
- View incident statistics
- Monitor platform activity

### Admin Dashboard Metrics

| Metric | Description |
|--------|-------------|
| Total Citizens | Registered users |
| Total Complaints | All submitted complaints |
| Open Incidents | Currently unresolved |
| Resolved Incidents | Successfully closed |
| Avg Resolution Time | Mean time to resolve |

> [!NOTE]
> The MVP intentionally avoids advanced analytics.

---

# 9. Functional Requirements

### Citizen Module

| Feature | Description |
|---------|-------------|
| Registration and Login | Email/password-based auth |
| Complaint Registration | Category, text or voice description, location, image |
| Input Mode Selection | Text input or voice recording |
| Location Input | GPS / Map / Address |
| Image Upload | For supported categories |
| Complaint History | Filterable list |
| Complaint Tracking | Real-time status |
| Resolution Verification | Yes/No feedback |
| Notifications | Status change alerts |

### Officer Module

| Feature | Description |
|---------|-------------|
| Incident Dashboard | Prioritized queue |
| Category Filters | Filter by complaint type |
| Priority Filters | Critical / High / Medium / Low |
| Status Filters | Open / Under Review / In Progress / Resolved |
| Incident Details | Full incident view |
| AI Summary | Auto-generated overview |
| Priority Explanation | Factor-by-factor breakdown |
| Complaint Evidence | Linked complaints and images |
| Original Transcript | Voice complaint transcript in detected language |
| English Translation | Translated version for multilingual complaints |
| Resolution Upload | Proof of resolution |
| Status Updates | Progress tracking |

### Admin Module

| Feature | Description |
|---------|-------------|
| User Management | CRUD for users |
| Complaint Statistics | Aggregate metrics |
| Incident Statistics | Resolution analytics |
| Officer Management | Account administration |

### AI Features

| Feature | Description |
|---------|-------------|
| Speech-to-Text Intake | Voice complaint transcription and language detection |
| Multilingual Translation | Internal translation to English for NLP pipeline |
| NLP Complaint Understanding | Severity, entities, summary extraction |
| Computer Vision Validation | Object detection and confidence |
| Duplicate Detection | Semantic + location + category matching |
| Complaint-to-Incident Conversion | Automatic grouping |
| Dynamic Priority Calculation | Multi-factor scoring |
| Explainable Reasoning | Factor breakdown |
| AI-generated Summaries | Incident overview generation |

---

# 10. Complaint Lifecycle

```mermaid
flowchart TD
    A["👤 Citizen Registers Complaint<br>Text or Voice"] --> B["📝 Complaint Submitted"]
    B --> SIA["🎤 Speech Intake Agent<br>Transcribe if Voice"]
    SIA --> C["🤖 AI Processing"]
    C --> D["🔶 Incident Created / Updated"]
    D --> E["🔍 Under Review"]
    E --> F["⚙️ In Progress"]
    F --> G["✅ Resolved"]
    G --> H{"👤 Citizen Verification"}
    H -->|Confirmed| I["🔒 Closed"]
    H -->|Rejected| E

    style A fill:#74b9ff,color:#2d3436
    style SIA fill:#e84393,color:#fff
    style C fill:#a29bfe,color:#fff
    style D fill:#fdcb6e,color:#2d3436
    style G fill:#55efc4,color:#2d3436
    style H fill:#ffeaa7,color:#2d3436
    style I fill:#636e72,color:#fff
```

---

# 11. AI Architecture

The AI layer is the **core** of Sathark. It consists of **four specialized agents**, each responsible for a specific stage of the complaint lifecycle.

```mermaid
flowchart TD
    COMP["👤 Citizen Complaint"] --> INPUT_CHECK{"Input Type?"}

    INPUT_CHECK -->|"Text"| TEXT_PATH["📝 Text Input"]
    INPUT_CHECK -->|"Voice"| VOICE_PATH["🎙️ Voice Input"]

    TEXT_PATH --> SIA
    VOICE_PATH --> SIA

    subgraph SIA_BOX["🎤 SPEECH INTAKE AGENT\n(Groq Whisper)"]
        SIA["Speech Recognition + Language Detection + Transcript Generation"]
    end

    SIA --> TA

    subgraph TA_BOX["🔍 TRIAGE AGENT\n(Groq Llama)"]
        TA["Understand + Validate + Detect Duplicates"]
    end

    TA --> INC["🔶 Incident Created/Updated"]

    INC --> PA

    subgraph PA_BOX["⚡ PRIORITY AGENT\n(Rule-Based)"]
        PA["Dynamic Priority Calculation"]
    end

    PA --> SCORE["📊 Priority Score + Explanation"]

    SCORE --> SA

    subgraph SA_BOX["📋 SUMMARIZATION AGENT\n(Groq Llama)"]
        SA["Generate Incident Summary"]
    end

    SA --> DASH["🖥️ Officer Dashboard"]

    style SIA_BOX fill:#e84393,color:#fff
    style TA_BOX fill:#6c5ce7,color:#fff
    style PA_BOX fill:#e17055,color:#fff
    style SA_BOX fill:#00b894,color:#fff
    style DASH fill:#dfe6e9,color:#2d3436
    style TEXT_PATH fill:#74b9ff,color:#2d3436
    style VOICE_PATH fill:#74b9ff,color:#2d3436
```

> [!IMPORTANT]
> Each agent has a clearly defined responsibility, ensuring **modularity**, **explainability**, and **maintainability**.

---

# 12. AI Agent Overview

| Agent | Model | Responsibility | Output |
|-------|-------|---------------|--------|
| 🎤 **Speech Intake Agent** | Whisper-large-v3 | Speech recognition, language detection, transcript generation, translation to English | Clean transcript (text) |
| 🔍 **Triage Agent** | Llama-3.1-8B-Instant | Understand complaint, validate evidence, detect duplicates, create/update incident | Structured Incident |
| ⚡ **Priority Agent** | Rule-based Explainable Engine | Evaluate urgency and assign dynamic priority | Priority Score + Explanation |
| 📋 **Summarization Agent** | Llama-3.1-8B-Instant | Summarize incidents for officers | Natural Language Summary |

---

# 13. SPEECH INTAKE AGENT

## Purpose

The Speech Intake Agent is the **first stage** of the AI pipeline. It handles voice-based complaint submissions by converting speech to text, detecting the spoken language, and generating a clean transcript. For text-based submissions, it passes the input through unchanged.

## Responsibilities

| Responsibility | Description |
|---------------|-------------|
| 🎤 **Speech Recognition** | Convert voice recordings to text using Groq Whisper-large-v3 API (cloud inference) |
| 🌐 **Language Detection** | Automatically detect the spoken language |
| 📝 **Transcript Generation** | Generate a clean, structured transcript |
| 🔄 **Translation** | Translate non-English transcripts to English internally |
| 📊 **Confidence Score** | Return a confidence score for the transcription |

## What the Speech Intake Agent Does NOT Do

The Speech Intake Agent has a **strictly limited scope**:

- ❌ Does NOT perform duplicate detection
- ❌ Does NOT classify complaints
- ❌ Does NOT calculate priority
- ❌ Does NOT generate summaries

> Its only responsibility is **speech understanding**.

## Input

**Voice Input:**
```json
{
    "input_type": "VOICE",
    "audio_file": "recording.wav",
    "category": "Road"
}
```

**Text Input:**
```json
{
    "input_type": "TEXT",
    "description": "Huge pothole near CBIT Main Gate.",
    "category": "Road"
}
```

## Output

```json
{
    "transcript": "Huge pothole near CBIT Main Gate. Two bikes have already slipped.",
    "detected_language": "hi",
    "english_translation": "Huge pothole near CBIT Main Gate. Two bikes have already slipped.",
    "confidence": 0.92,
    "input_type": "VOICE"
}
```

## Multilingual Support

The Speech Intake Agent supports multilingual complaints while keeping implementation simple:

| Step | Action |
|------|--------|
| 1 | Detect spoken language from audio |
| 2 | Generate transcript in the detected language |
| 3 | Translate internally to English before passing to the Triage Agent |
| 4 | Store: original transcript, detected language, English translation |

> [!NOTE]
> Translation is handled **within** the Speech Intake Agent. There is no separate translation agent. This keeps the architecture simple and the implementation realistic for a hackathon.

## Processing Flow

```mermaid
flowchart TD
    INPUT{"Input Type?"} -->|Voice| GROQ_API["☁️ Groq API"]
    INPUT -->|Text| PASS["📝 Pass Through"]

    GROQ_API --> ASR["🎤 Whisper-large-v3<br>Speech-to-Text"]
    ASR --> LANG["🌐 Automatic Language Detection"]
    LANG --> TRANSCRIPT["📝 Generate Transcript<br>+ Confidence Score"]
    TRANSCRIPT --> TRANSLATE{"Non-English?"}
    TRANSLATE -->|Yes| TRANS["🔄 Translate to English"]
    TRANSLATE -->|No| CLEAN["✅ Clean Transcript"]
    TRANS --> CLEAN
    PASS --> CLEAN

    CLEAN --> TRIAGE["🔍 Pass to Triage Agent"]

    style GROQ_API fill:#d63031,color:#fff
    style ASR fill:#e84393,color:#fff
    style LANG fill:#a29bfe,color:#fff
    style TRANS fill:#fdcb6e,color:#2d3436
    style CLEAN fill:#00b894,color:#fff
    style TRIAGE fill:#6c5ce7,color:#fff
```

> [!NOTE]
> Speech-to-text is performed via the **Groq Cloud API** using the **Whisper-large-v3** model. No local ASR execution is required. The API handles language detection, transcription, and returns a confidence score automatically.

---

# 14. TRIAGE AGENT

## Purpose

The Triage Agent is the **second stage** of the AI pipeline. It converts an unstructured citizen complaint (now in English text, courtesy of the Speech Intake Agent) into a structured incident by combining:

- 🧠 NLP
- 👁️ Computer Vision
- 🔍 Semantic Search
- 🔗 Duplicate Detection

## Input

```json
{
    "category": "Road",
    "description": "Huge pothole near CBIT Main Gate.",
    "location": {
        "lat": 17.392,
        "lng": 78.319
    },
    "image": "image.jpg"
}
```

---

### 14.1 Complaint Understanding (NLP)

The citizen already selects the complaint category. Therefore, NLP **does not classify the category**. Instead, NLP **enriches** the complaint by extracting:

- **Severity** level
- **Important keywords**
- **Landmarks**
- **Entities**
- **Short summary**

All NLP tasks are performed using a **single Groq Llama-3.1-8B-Instant** inference call, which handles complaint understanding, entity extraction, severity extraction, landmark extraction, keyword extraction, and structured JSON generation in one request. This avoids redundant API calls and minimises latency.

> [!IMPORTANT]
> The Triage Agent performs **one Groq Llama inference per complaint**. The returned structured JSON feeds the Priority Agent, Duplicate Detection, Incident Creation, and Officer Dashboard. The Summarization Agent only regenerates summaries when incident context changes (e.g., new complaints merged).

**Example:**

> **Input:** *"Huge pothole near CBIT Main Gate. Two bikes have already slipped."*

```json
{
    "severity": "High",
    "entities": ["CBIT Main Gate"],
    "landmarks": ["CBIT Main Gate"],
    "keywords": ["pothole", "bikes", "slipped"],
    "summary": "Large pothole near CBIT Main Gate causing bike accidents."
}
```

---

### 14.2 Computer Vision Validation

```mermaid
flowchart TD
    IMG["📷 Uploaded Image"] --> CHECK{"Category Supported?"}

    CHECK -->|"Road / Flood / Garbage"| CV["🤖 YOLOv8 Detection"]
    CHECK -->|"Electricity / Other"| NLP_ONLY["🧠 NLP Only Processing"]

    CV --> RESULT["Detection Result"]

    RESULT --> MATCH{"Category<br>Matches?"}
    MATCH -->|Yes| PROCEED["✅ Proceed"]
    MATCH -->|No| WARN["⚠️ Warning:<br>Please verify category"]

    WARN --> CITIZEN{"Citizen<br>Confirms?"}
    CITIZEN -->|Yes| PROCEED
    CITIZEN -->|No| EDIT["📝 Edit Category"]

    style CV fill:#6c5ce7,color:#fff
    style WARN fill:#fdcb6e,color:#2d3436
    style PROCEED fill:#00b894,color:#fff
```

**CV Output:**
```json
{
    "detected_object": "Pothole",
    "confidence": 0.95,
    "visual_severity": "High"
}
```

---

### 14.3 Duplicate Detection

Duplicate detection prevents multiple incidents from being created for the same real-world problem. It combines **three checks**:

```mermaid
flowchart TD
    COMP["📝 New Complaint"] --> LOC["📍 Location Filter<br>Find open incidents within ~50m"]
    LOC --> CAT{"Same Category?"}
    CAT -->|No| NEW["🆕 Create New Incident"]
    CAT -->|Yes| SEM["🔍 Semantic Similarity<br>BGE-M3<br>Cosine Similarity"]
    SEM --> DUP{"Similarity ><br>Threshold?"}
    DUP -->|Yes| ATTACH["🔗 Attach to<br>Existing Incident"]
    DUP -->|No| NEW

    style COMP fill:#74b9ff,color:#2d3436
    style SEM fill:#a29bfe,color:#fff
    style ATTACH fill:#00b894,color:#fff
    style NEW fill:#fdcb6e,color:#2d3436
```

> [!NOTE]
> **BGE-M3** is used for semantic similarity instead of bge-small-en-v1.5 because the project now supports multilingual complaints. BGE-M3 provides multilingual embeddings, ensuring accurate duplicate detection even when complaints are submitted in different languages.

### Triage Agent Output

The Triage Agent either:
- ✅ **Creates a new Incident**, OR
- 🔗 **Attaches the complaint to an existing Incident**

---

# 15. PRIORITY AGENT

## Purpose

The Priority Agent is the **core intelligence** of Sathark. Instead of assigning a fixed priority at registration, it **continuously re-evaluates** incidents as new information becomes available.

> **Priority is DYNAMIC rather than static.**

## Input

```json
{
    "incident_id": "INC-0012",
    "complaint_count": 18,
    "incident_age_days": 12,
    "visual_severity": "High",
    "severity": "High",
    "confidence": 0.94
}
```

## When Priority Recalculates

```mermaid
flowchart LR
    T1["📝 New Complaint<br>Merged"] --> RECALC["⚡ Priority<br>Recalculation"]
    T2["📷 New Visual<br>Evidence Added"] --> RECALC
    T3["⏰ Time Passes<br>Incident Aging"] --> RECALC
    T4["🔄 Status<br>Changes"] --> RECALC

    RECALC --> SCORE["📊 Updated Score<br>+ Explanation"]

    style RECALC fill:#e17055,color:#fff
    style SCORE fill:#fdcb6e,color:#2d3436
```

---

## Priority Factors

### Factor 1: Incident Severity

Derived from NLP severity + Computer Vision severity.

| Scenario | Severity |
|----------|----------|
| Small pothole | Medium |
| Large pothole causing accidents | High |

### Factor 2: Public Impact

Measures how many people are likely to be affected.

| Location | Impact |
|----------|--------|
| Residential street | Low |
| Highway entrance | High |

### Factor 3: Duplicate Growth

```mermaid
flowchart LR
    A["2 complaints"] --> B["20 complaints<br>in 1 hour"]
    B --> C["📈 Rapid Growth"]
    C --> D["⬆️ Priority Increases"]

    style C fill:#e17055,color:#fff
    style D fill:#d63031,color:#fff
```

### Factor 4: Incident Aging

One of Sathark's **distinguishing features**. Instead of ignoring unresolved issues, the system gradually increases urgency.

```mermaid
flowchart LR
    D2["🗑️ Garbage<br>Day 2<br>MEDIUM"] --> D20["🗑️ Garbage<br>Day 20<br>HIGH"]
    D20 --> D45["🗑️ Garbage<br>Day 45<br>CRITICAL"]

    style D2 fill:#fdcb6e,color:#2d3436
    style D20 fill:#e17055,color:#fff
    style D45 fill:#d63031,color:#fff
```

> [!NOTE]
> Different categories use **different aging curves**. Floods escalate faster than garbage.

### Factor 5: Evidence Confidence

| Source | Purpose |
|--------|---------|
| CV Confidence | How certain is the visual detection |
| NLP Confidence | How certain is the text analysis |

> Confidence does **not reduce** priority. It indicates how certain the AI is about its recommendation.

### Factor 6: Critical Infrastructure

Incidents near critical public infrastructure receive **additional priority**:

| Infrastructure | Bonus |
|---------------|-------|
| 🏥 Hospital | +High |
| 🏫 School | +High |
| 🚉 Railway Station | +Medium |
| 🛣️ Main Road | +Medium |

### Factor 7: Citizen Severity Signals

NLP detects urgency language:

| Signal Words | Effect |
|-------------|--------|
| Accident, Dangerous, Emergency | ⬆️ Increase |
| Overflowing, Children, Ambulance | ⬆️ Increase |

### Factor 8: Visual Severity

| Category | Measures |
|----------|----------|
| Road | Pothole size, road coverage |
| Garbage | Pile size |
| Flood | Water coverage, road obstruction |

---

## Priority Explanation

Instead of simply displaying "HIGH", the system provides a **detailed breakdown**:

```
┌─────────────────────────────────────────────┐
│  Priority: HIGH (91/100)                    │
│                                             │
│  Reason Breakdown                           │
│  ├── Visual Severity ............... +28    │
│  ├── Incident Aging ................ +18    │
│  ├── Duplicate Growth .............. +15    │
│  ├── Hospital Nearby ............... +14    │
│  ├── High Severity Language ........ +9     │
│  └── Evidence Confidence ........... 94%    │
└─────────────────────────────────────────────┘
```

---

## Hybrid Reasoning

```mermaid
flowchart TD
    EF["📊 Extract Features"] --> SR{"🛡️ Safety Rules<br>Hard Rules Check"}
    SR -->|"Live Wire = CRITICAL"| HARD["🔴 Minimum Priority = Critical"]
    SR -->|"No Hard Rule"| CE["🔍 Context Evaluation"]
    CE --> PD["⚡ Priority Decision"]
    PD --> GE["📝 Generate Explanation"]

    style SR fill:#d63031,color:#fff
    style HARD fill:#d63031,color:#fff
    style CE fill:#6c5ce7,color:#fff
    style GE fill:#00b894,color:#fff
```

---

# 16. AI SUMMARIZATION AGENT

## Purpose

Government officers often receive many complaints for the same incident. Reading every complaint individually is inefficient. The Summarization Agent generates **concise summaries** using **Groq Llama-3.1-8B-Instant**.

> [!IMPORTANT]
> The Summarization Agent does **not** run on every individual complaint. It only regenerates incident summaries when the incident context changes — for example, when new complaints are merged, new visual evidence is added, or the incident status changes. Initial complaint understanding and short summary extraction are performed by the Triage Agent's single Llama inference.

## Input to Output

```mermaid
flowchart LR
    subgraph Input
        C1["Complaint 1"]
        C2["Complaint 2"]
        C3["..."]
        CN["Complaint N"]
    end

    C1 --> SA["📋 Summarization<br>Agent"]
    C2 --> SA
    C3 --> SA
    CN --> SA

    SA --> OUT["📝 Concise Summary"]

    style SA fill:#00b894,color:#fff
```

**Example Output:**

> *"Fifteen complaints have been received regarding a severe pothole near CBIT Main Gate over the last nine days. Citizens report multiple bike accidents and traffic disruption. Computer Vision confirms significant road damage with high confidence."*

> [!NOTE]
> The summary **updates automatically** whenever new complaints are merged.

---

# 17. NLP Pipeline

## Responsibilities

```mermaid
flowchart TD
    DESC["📝 Complaint Description<br>English Text"] --> CLEAN["🧹 Text Cleaning"]
    CLEAN --> GROQ["☁️ Groq API"]
    GROQ --> LLM["🧠 Llama-3.1-8B-Instant<br>Single Inference"]
    LLM --> JSON["📦 Structured JSON"]
    JSON --> SEV["⚠️ Severity"]
    JSON --> ENT["🏷️ Entities"]
    JSON --> LAND["📍 Landmarks"]
    JSON --> KW["🔑 Keywords"]
    JSON --> SUM["📋 Summary"]
    SUM --> EMB["🔢 Embedding Generation<br>BGE-M3"]
    EMB --> DUP["🔗 Duplicate Detection"]

    style DESC fill:#74b9ff,color:#2d3436
    style GROQ fill:#d63031,color:#fff
    style LLM fill:#e84393,color:#fff
    style JSON fill:#ffeaa7,color:#2d3436
    style EMB fill:#a29bfe,color:#fff
    style SEV fill:#fdcb6e,color:#2d3436
    style ENT fill:#fab1a0,color:#2d3436
    style LAND fill:#fab1a0,color:#2d3436
    style KW fill:#fab1a0,color:#2d3436
    style SUM fill:#55efc4,color:#2d3436
    style DUP fill:#6c5ce7,color:#fff
```

### NLP Model

| Property | Value |
|----------|-------|
| **Model** | Groq Llama-3.1-8B-Instant |
| **Purpose** | Complaint understanding, severity extraction, entity extraction, landmark extraction, keyword extraction, structured JSON generation, summarization |
| **Advantages** | Cloud hosted, low latency, large free-tier quota, no local GPU required, fast inference |

### Embedding Model

| Property | Value |
|----------|-------|
| **Model** | BGE-M3 |
| **Dimension** | 1024 |
| **Purpose** | Semantic similarity and duplicate detection |
| **Advantage** | Multilingual embeddings for cross-language duplicate detection |
| **Storage** | Embeddings stored to avoid repeated computation |

---

# 18. Computer Vision Pipeline

### Supported Categories

| Category | Detection Target |
|----------|-----------------| 
| 🛣️ Road | Potholes, road damage |
| 🌊 Flood | Water coverage |
| 🗑️ Garbage | Garbage piles |

### Pipeline

```mermaid
flowchart TD
    IMG["📷 Uploaded Image"] --> YOLO["🤖 YOLOv8 Detection"]
    YOLO --> CLASS["🏷️ Object Classification"]
    CLASS --> CONF["📊 Confidence Score"]
    CONF --> VSEV["⚠️ Visual Severity"]
    VSEV --> REASON["🧠 Vision Reasoning<br>Gemini Flash / Qwen2.5-VL"]
    REASON --> OUT["📤 Result to Triage Agent"]

    style YOLO fill:#6c5ce7,color:#fff
    style CONF fill:#fdcb6e,color:#2d3436
    style VSEV fill:#e17055,color:#fff
    style REASON fill:#e84393,color:#fff
```

### Vision Reasoning

| Property | Value |
|----------|-------|
| **Object Detection** | YOLOv8 |
| **Vision Reasoning (Primary)** | Gemini Flash (Free Tier) |
| **Vision Reasoning (Fallback)** | Qwen2.5-VL |

> [!NOTE]
> The fallback model (Qwen2.5-VL) is automatically used if the primary model (Gemini Flash) is unavailable or its free-tier quota is exceeded. This ensures uninterrupted operation during the hackathon demo.

### Output

```json
{
    "object": "Pothole",
    "confidence": 0.96,
    "visual_severity": "High"
}
```

---

# 19. Explainable AI

Every AI decision in Sathark is **explainable**. The system never returns a priority without justification.

Each AI decision includes:

| Component | Description |
|-----------|-------------|
| 📊 **Confidence** | How certain the AI is |
| 🧠 **Reasoning** | Why the decision was made |
| 📎 **Evidence** | What data supported it |
| ⏰ **Timestamp** | When the decision occurred |

> [!IMPORTANT]
> This improves **transparency** and makes it easier for officers to understand why an incident has been prioritized.

---

# 20. Database Design

> **Core Principle:** *Store facts, not AI decisions.*

Citizen complaints are **permanent records**. AI analyzes those complaints to generate incidents, priorities, and summaries. Everything else is generated dynamically.

## Database Architecture

```mermaid
erDiagram
    USERS ||--o{ COMPLAINTS : submits
    USERS ||--o{ NOTIFICATIONS : receives
    COMPLAINTS }o--|| INCIDENTS : "belongs to"
    INCIDENTS ||--o{ INCIDENT_TIMELINE : has
    INCIDENTS ||--o{ AI_LOGS : generates
    COMPLAINTS ||--o{ AI_LOGS : generates

    USERS {
        uuid id PK
        string full_name
        string email UK
        string phone
        string password_hash
        enum role
        timestamp created_at
        timestamp updated_at
        boolean is_active
    }

    COMPLAINTS {
        uuid id PK
        string complaint_number
        uuid citizen_id FK
        uuid incident_id FK
        string category
        text description
        enum input_type
        text voice_transcript
        string detected_language
        int expected_resolution_days
        float latitude
        float longitude
        string address
        string image_path
        vector embedding
        enum status
        timestamp created_at
        timestamp updated_at
    }

    INCIDENTS {
        uuid id PK
        string incident_number
        string category
        text summary
        enum priority
        int priority_score
        float confidence
        int complaint_count
        enum status
        timestamp created_at
        timestamp updated_at
    }

    INCIDENT_TIMELINE {
        uuid id PK
        uuid incident_id FK
        string event
        text description
        uuid created_by
        timestamp timestamp
    }

    NOTIFICATIONS {
        uuid id PK
        uuid user_id FK
        string title
        text message
        boolean is_read
        timestamp created_at
    }

    AI_LOGS {
        uuid id PK
        uuid complaint_id FK
        uuid incident_id FK
        string agent
        jsonb output_json
        timestamp created_at
    }
```

---

### 20.1 Users Table

```sql
CREATE TABLE users (
    id              UUID PRIMARY KEY,
    full_name       VARCHAR(255) NOT NULL,
    email           VARCHAR(255) UNIQUE NOT NULL,
    phone           VARCHAR(20),
    password_hash   TEXT NOT NULL,
    role            VARCHAR(20) CHECK (role IN ('CITIZEN', 'OFFICER', 'ADMIN')),
    created_at      TIMESTAMP DEFAULT NOW(),
    updated_at      TIMESTAMP DEFAULT NOW(),
    is_active       BOOLEAN DEFAULT TRUE
);
```

### 20.2 Complaints Table

```sql
CREATE TABLE complaints (
    id                        UUID PRIMARY KEY,
    complaint_number          VARCHAR(50) UNIQUE NOT NULL,
    citizen_id                UUID REFERENCES users(id),
    incident_id               UUID REFERENCES incidents(id),
    category                  VARCHAR(50) NOT NULL,
    description               TEXT NOT NULL,
    input_type                VARCHAR(10) CHECK (input_type IN ('TEXT', 'VOICE')) DEFAULT 'TEXT',
    voice_transcript          TEXT NULL,
    detected_language         VARCHAR(20) NULL,
    expected_resolution_days  INT,
    latitude                  FLOAT,
    longitude                 FLOAT,
    address                   TEXT,
    image_path                TEXT,
    embedding                 VECTOR(1024),
    status                    VARCHAR(20) CHECK (status IN ('SUBMITTED','UNDER_REVIEW','IN_PROGRESS','RESOLVED','VERIFIED','CLOSED')),
    created_at                TIMESTAMP DEFAULT NOW(),
    updated_at                TIMESTAMP DEFAULT NOW()
);
```

**Complaint Status Lifecycle:**

| Status | Description |
|--------|-------------|
| SUBMITTED | Citizen registered |
| UNDER_REVIEW | AI processed |
| IN_PROGRESS | Officer working |
| RESOLVED | Officer resolved |
| VERIFIED | Citizen confirmed |
| CLOSED | Final state |

**New Columns:**

| Column | Type | Description |
|--------|------|-------------|
| `input_type` | ENUM('TEXT','VOICE') | Whether the complaint was submitted as text or voice |
| `voice_transcript` | TEXT NULL | Original transcript from voice input in detected language |
| `detected_language` | VARCHAR(20) NULL | Language code detected from voice input (e.g., 'hi', 'te', 'en') |

### 20.3 Incidents Table

**Incident Status Lifecycle:**

| Status | Description |
|--------|-------------|
| OPEN | Newly created |
| UNDER_REVIEW | Officer reviewing |
| IN_PROGRESS | Work started |
| RESOLVED | Work completed |
| CLOSED | All complaints verified |

> [!NOTE]
> **Incident Aging** is **not stored**. It is calculated dynamically: `Incident Age = Current Time - Created Time`. This avoids stale data.

### 20.4 Incident Timeline

The timeline is **append-only**. Every event includes an exact timestamp.

### 20.5 Notifications Table

Example notifications:
- Complaint Registered
- Complaint Under Review
- Complaint Resolved
- Please Verify Resolution

### 20.6 AI Logs

Stores outputs produced by every AI agent:

**Speech Intake Agent Log:**
```json
{
  "agent": "SPEECH_INTAKE",
  "model": "whisper-large-v3",
  "transcript": "Road par bada gaddha hai CBIT ke paas",
  "detected_language": "hi",
  "english_translation": "There is a big pothole on the road near CBIT",
  "confidence": 0.91
}
```

**Triage Agent Log:**
```json
{
  "agent": "TRIAGE",
  "model": "llama-3.1-8b-instant",
  "severity": "High",
  "entities": ["CBIT Main Gate"],
  "landmarks": ["CBIT Main Gate"],
  "keywords": ["pothole", "bikes", "slipped"],
  "summary": "Large pothole near CBIT Main Gate causing bike accidents.",
  "duplicate": true
}
```

**Priority Agent Log:**
```json
{
  "agent": "PRIORITY",
  "priority": "HIGH",
  "confidence": 0.93
}
```

**Summarization Agent Log:**
```json
{
  "agent": "SUMMARIZATION",
  "model": "llama-3.1-8b-instant",
  "summary": "Fifteen complaints have been received regarding a severe pothole near CBIT Main Gate over the last nine days.",
  "trigger": "new_complaint_merged",
  "incident_id": "INC-0045"
}
```

---

### Database Indexes

```sql
CREATE INDEX idx_category    ON complaints(category);
CREATE INDEX idx_status      ON complaints(status);
CREATE INDEX idx_created     ON complaints(created_at);
CREATE INDEX idx_location    ON complaints(latitude, longitude);
CREATE INDEX idx_incident    ON complaints(incident_id);
CREATE INDEX idx_input_type  ON complaints(input_type);
```

**Embedding Search:**

| Method | Type |
|--------|------|
| pgvector | VECTOR(1024) column |
| FAISS | External index with reference |

---

# 21. Technology Stack

```mermaid
flowchart TB
    subgraph Frontend["🖥️ Frontend"]
        REACT["React + Vite"]
        TW["TailwindCSS + shadcn/ui"]
        LEAFLET["Leaflet + OpenStreetMap"]
        CHARTS["Recharts"]
    end

    subgraph Backend["⚙️ Backend"]
        FAST["FastAPI - Python"]
        JWT["JWT Authentication"]
        MINIO["MinIO / Local Filesystem"]
    end

    subgraph AILayer["🤖 AI Layer"]
        MUTAGENT["Mutagent Framework"]
        subgraph GROQ_BOX["☁️ Groq API"]
            WHISPER["Whisper-large-v3"]
            LLAMA["Llama-3.1-8B-Instant"]
        end
        BGEM3["BGE-M3 Embeddings"]
        YOLO["YOLOv8"]
        GEMINI["Gemini Flash / Qwen2.5-VL"]
    end

    subgraph Data["🗄️ Data Layer"]
        PG["PostgreSQL"]
        FAISS_DB["FAISS / pgvector"]
    end

    Frontend --> Backend
    Backend --> AILayer
    Backend --> Data
    AILayer --> Data

    style Frontend fill:#74b9ff,color:#2d3436
    style Backend fill:#a29bfe,color:#fff
    style AILayer fill:#6c5ce7,color:#fff
    style GROQ_BOX fill:#d63031,color:#fff
    style Data fill:#55efc4,color:#2d3436
```

### Full Stack Table

| Layer | Technology |
|-------|-----------| 
| **Backend** | FastAPI (Python) |
| **Agent Framework** | Mutagent |
| **Frontend** | React + Vite |
| **UI** | TailwindCSS + shadcn/ui |
| **Database** | PostgreSQL |
| **Vector Search** | FAISS / pgvector |
| **Speech-to-Text** | Groq API — Whisper-large-v3 |
| **NLP** | Groq API — Llama-3.1-8B-Instant |
| **Embeddings** | BGE-M3 |
| **Summarization** | Groq API — Llama-3.1-8B-Instant |
| **Object Detection** | YOLOv8 |
| **Vision Reasoning** | Gemini Flash (Free Tier), Fallback: Qwen2.5-VL |
| **Priority** | Rule-based Explainable Engine |
| **Maps** | Leaflet + OpenStreetMap |
| **Authentication** | JWT |
| **Storage** | MinIO / Local Filesystem |
| **Charts** | Recharts |

### API-First Cloud Architecture

Sathark follows an **API-first cloud AI architecture**. All AI inference is performed through managed cloud APIs rather than locally hosted language models. This eliminates the need for local GPUs and ensures consistent performance during the hackathon demo.

```mermaid
flowchart TD
    CIT["👤 Citizen Request"] --> FAST["⚙️ FastAPI Backend"]
    FAST --> GROQ["☁️ Groq API<br>Whisper / Llama"]
    FAST --> GEMINI["☁️ Gemini Flash<br>Vision Reasoning"]
    GROQ --> RESP["📤 Structured Response"]
    GEMINI --> RESP
    RESP --> FAST
    FAST --> DASH["🖥️ Dashboard"]

    style GROQ fill:#d63031,color:#fff
    style GEMINI fill:#e84393,color:#fff
    style FAST fill:#a29bfe,color:#fff
    style RESP fill:#00b894,color:#fff
```

| Component | Inference Method |
|-----------|------------------|
| Speech-to-Text | Groq Cloud API (Whisper-large-v3) |
| NLP / Complaint Understanding | Groq Cloud API (Llama-3.1-8B-Instant) |
| Incident Summarization | Groq Cloud API (Llama-3.1-8B-Instant) |
| Vision Reasoning | Google Cloud API (Gemini Flash), Fallback: Qwen2.5-VL |
| Embeddings | BGE-M3 (local or API) |
| Object Detection | YOLOv8 (local) |
| Priority | Rule-based engine (local) |

> [!NOTE]
> The backend communicates with cloud AI services through a **Groq Client** abstraction layer. This ensures that provider changes (e.g., switching from Groq to another LLM provider) require minimal code changes.

---

# 22. Mutagent Integration

Mutagent orchestrates the development lifecycle of each AI agent. Each of the four agents follows the same workflow:

```mermaid
flowchart LR
    SPEC["📋 *spec"] --> BUILD["🔨 *build"]
    BUILD --> EVAL["📊 *evaluate"]
    EVAL --> DIAG["🔍 *diagnose"]
    DIAG --> OPT["⚡ *optimize"]

    style SPEC fill:#74b9ff,color:#2d3436
    style BUILD fill:#a29bfe,color:#fff
    style EVAL fill:#fdcb6e,color:#2d3436
    style DIAG fill:#e17055,color:#fff
    style OPT fill:#00b894,color:#fff
```

### Per-Agent Evaluation

| Agent | Evaluated On |
|-------|-------------|
| 🎤 **Speech Intake Agent** | Speech recognition accuracy, Language detection accuracy, Translation quality, Transcript generation |
| 🔍 **Triage Agent** | Duplicate detection accuracy, Complaint understanding, Incident creation |
| ⚡ **Priority Agent** | Priority correctness, Explainability, Dynamic reprioritization |
| 📋 **Summarization Agent** | Summary quality, Information preservation, Readability |

### Evaluation Outputs

Each evaluation produces:
- 📊 Evaluation Report
- 🔍 Diagnostics
- ⚡ Optimization Suggestions
- 📁 Trace Files
- 📝 Session Transcripts

> These become part of the **hackathon submission**.

---

# 23. Evaluation Strategy

The AI system will be evaluated using **manually curated test cases** with a minimum of **20+ realistic complaint scenarios**.

### Speech Intake Metrics

| Metric | Measures |
|--------|----------|
| Speech Recognition Accuracy | Correct transcription from voice input |
| Language Detection Accuracy | Correct identification of spoken language |
| Translation Quality | Accuracy and coherence of English translation |
| End-to-end Voice Complaint Accuracy | Correct processing from voice input to structured complaint |

### NLP Metrics

| Metric | Measures |
|--------|----------|
| Duplicate Detection Accuracy | Correct duplicate identification |
| Severity Extraction Accuracy | Correct severity level |
| Entity Extraction Accuracy | Correct landmark/entity detection |
| Summary Quality | Coherence, completeness |

### Computer Vision Metrics

| Metric | Measures |
|--------|----------|
| Detection Accuracy | Correct object detection |
| Precision | True positives / (True + False positives) |
| Recall | True positives / (True + False negatives) |
| mAP | Mean Average Precision |

### Priority Agent Metrics

| Metric | Measures |
|--------|----------|
| Correct Priority Level | Matches expected priority |
| Correct Reasoning | Logical explanation |
| Dynamic Re-ranking | Proper adjustment over time |
| Explainability | Clear, understandable factors |

### End-to-End Metrics

| Metric | Target |
|--------|--------|
| Duplicate Reduction | Significant decrease in redundant incidents |
| Avg Processing Time | Fast complaint-to-incident pipeline |
| AI Response Latency | Sub-second for NLP, seconds for CV |
| Officer Workload Reduction | Fewer items to review |

### Cloud API Performance Metrics

| Metric | Measures |
|--------|----------|
| Average API Latency | Round-trip time for each Groq/Gemini API call |
| API Success Rate | Percentage of successful API responses (non-error) |
| Average Response Time | End-to-end time from complaint submission to structured output |
| Inference Time | Time spent in model inference (as reported by the API) |
| Fallback Invocation Rate | How often the fallback model (Qwen2.5-VL) is triggered |

---

# 24. Security

```mermaid
flowchart TD
    AUTH["🔐 Authentication<br>JWT Tokens"] --> HASH["🔒 Password Hashing<br>BCrypt"]
    HASH --> RBAC["👥 Role-Based Access Control"]

    RBAC --> CIT["👤 Citizen<br>Own complaints only"]
    RBAC --> OFF["👮 Officer<br>Incident management"]
    RBAC --> ADM["🔧 Admin<br>System management"]

    style AUTH fill:#d63031,color:#fff
    style HASH fill:#e17055,color:#fff
    style RBAC fill:#6c5ce7,color:#fff
```

| Layer | Technology |
|-------|-----------| 
| **Authentication** | JWT |
| **Passwords** | BCrypt |
| **Authorization** | Role-based (Citizen / Officer / Admin) |

## 24.1 Environment Variables

All sensitive configuration is managed through environment variables. These must be set before running the application.

```env
# AI Services
GROQ_API_KEY=
GEMINI_API_KEY=

# Database
SUPABASE_URL=
SUPABASE_KEY=

# Authentication
JWT_SECRET=
```

> [!CAUTION]
> Never commit API keys to version control. Use `.env` files locally and environment injection in production.

## 24.2 Risks and Mitigations

| Risk | Mitigation |
|------|------------|
| Internet unavailable | Graceful retry and error handling |
| API quota exhausted | Fallback model / cached response |
| Temporary API outage | Automatic retry and user notification |
| High latency | Request timeout and retry policy |

---

# 25. Development Roadmap

```mermaid
gantt
    title Sathark Development Roadmap
    dateFormat  YYYY-MM-DD
    axisFormat  %b %d

    section Phase 1 - Foundation
    Database and Auth          :p1, 2026-08-05, 2d
    FastAPI and React Setup    :p1b, after p1, 1d

    section Phase 2 - Citizen Module
    Complaint Registration   :p2, after p1b, 2d
    Voice Input and Speech Intake :p2v, after p2, 1d
    History and Notifications  :p2b, after p2v, 1d

    section Phase 3 - AI Layer
    NLP Pipeline             :p3, after p2b, 2d
    Computer Vision          :p3b, after p3, 2d
    Duplicate Detection      :p3c, after p3b, 1d

    section Phase 4 - Priority Engine
    Dynamic Priority         :p4, after p3c, 2d
    Explainability           :p4b, after p4, 1d

    section Phase 5 - Officer Dashboard
    Incident Queue and Filters :p5, after p4b, 2d
    Timeline and AI Summary    :p5b, after p5, 1d

    section Phase 6 - Mutagent
    Spec Build Evaluate    :p6, after p5b, 2d
    Diagnose and Optimize      :p6b, after p6, 1d

    section Phase 7 - Polish
    Testing and Bug Fixes      :p7, after p6b, 2d
    Demo Preparation         :p7b, after p7, 1d
```

### Phase Summary

| Phase | Focus | Key Deliverables |
|-------|-------|-----------------|
| **Phase 1** | Foundation | Database, Authentication, FastAPI, React |
| **Phase 2** | Citizen Module | Complaint Registration, Voice Input, Speech Intake Agent, History, Notifications |
| **Phase 3** | AI Layer | NLP (Groq Llama-3.1-8B-Instant), Computer Vision, Duplicate Detection (BGE-M3) |
| **Phase 4** | Priority Engine | Dynamic Priority, Explainability, Incident Aging |
| **Phase 5** | Officer Dashboard | Incident Queue, Filters, Timeline, AI Summary, Multilingual Display |
| **Phase 6** | Mutagent | spec, build, evaluate, diagnose, optimize (all 4 agents) |
| **Phase 7** | Testing | Bug Fixes, UI Polish, Demo Preparation |

---

# 26. Team Responsibilities

| Member | Role | Responsibility |
|--------|------|---------------|
| **Member 1** | AI Engineer | Speech Intake Agent (ASR, Language Detection, Translation) + Triage Agent (NLP, CV, Duplicate Detection) |
| **Member 2** | AI Engineer | Priority Agent (Priority Engine, Explainability, Incident Aging) |
| **Member 3** | Full Stack | AI Summarization + Officer Dashboard + Citizen Dashboard + Voice Input UI |
| **Member 4** | ML Ops | Mutagent Lifecycle, Evaluation Dataset, Diagnostics, Traces, Submission |
| **Member 5** | Backend | Backend Integration, PostgreSQL, APIs, Authentication, Deployment |

---

# 27. Future Scope

The following features are intentionally excluded from the MVP but can be incorporated in future versions:

| Feature | Category |
|---------|----------|
| Multi-department officer assignment | Operations |
| Multi-city deployment | Scale |
| Additional Computer Vision categories | AI |
| Extended multilingual support (additional languages) | NLP |
| Resource recommendation engine | Intelligence |
| Predictive maintenance analytics | Analytics |
| IoT and smart-city sensor integration | Infrastructure |
| Drone and satellite image support | Data |
| Advanced administrative analytics | Dashboard |
| Automated SLA monitoring | Operations |

---

# 28. Conclusion

Sathark is designed to shift civic grievance management from a **ticket-based workflow** to an **AI-driven incident intelligence system**.

```mermaid
flowchart LR
    OLD["🎫 Traditional<br>Ticket System"] -->|"Sathark<br>Transforms"| NEW["🤖 AI-Driven<br>Incident Intelligence"]

    subgraph Capabilities
        SI["🎤 Speech Intake Agent"]
        T["🔍 Triage Agent"]
        P["⚡ Priority Agent"]
        S["📋 Summarization Agent"]
    end

    NEW --> Capabilities

    style OLD fill:#e74c3c,color:#fff
    style NEW fill:#00b894,color:#fff
    style Capabilities fill:#dfe6e9,color:#2d3436
```

Instead of treating every complaint independently, the platform:

1. **Accepts** complaints via text or voice in multiple languages
2. **Consolidates** related complaints into a single incident
3. **Continuously reassesses** urgency using multimodal AI
4. **Provides** government officers with concise, explainable insights

The hackathon MVP focuses on **four high-impact AI capabilities**:

| Agent | Impact |
|-------|--------|
| 🎤 **Speech Intake Agent** | Voice complaint transcription, multilingual support, language detection |
| 🔍 **Triage Agent** | Complaint understanding, duplicate detection, incident creation |
| ⚡ **Priority Agent** | Dynamic, explainable prioritization using contextual reasoning |
| 📋 **Summarization Agent** | Reducing information overload with concise summaries |

By limiting Computer Vision to **Road**, **Flood**, and **Garbage** while allowing NLP to process all categories, the system remains **practical**, **achievable**, and **extensible**.

### Hackathon Constraints

All modifications in this PRD satisfy:

| Constraint | Status |
|-----------|--------|
| Implementable in approximately one week | ✅ |
| Uses free-tier models only | ✅ |
| No paid APIs required (free-tier cloud APIs) | ✅ |
| No enterprise infrastructure | ✅ |
| No unnecessary microservices | ✅ |
| Simple deployment | ✅ |

---

<div align="center">

### PRD Status

| Property | Value |
|----------|-------|
| **Document Version** | 1.2 |
| **Status** | ✅ Final (Hackathon MVP) |
| **Architecture** | 🔒 Locked |
| **Tech Stack** | 🔒 Locked |
| **Scope** | 🔒 Locked |
| **Ready for Implementation** | ✅ |

---

**Team VYOM** · Hackathon Submission · 2026

</div>
