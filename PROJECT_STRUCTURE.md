# 🛡️ SATHARK — Project Structure

> Complete folder tree with concise explanations for every directory and file.
> **v2** — Aligned with actual frontend implementation.

---

## Repository Root

```
sathark/
│
├── backend/                        # FastAPI Python application
├── frontend/
│   └── sathark-connect/            # TanStack Start + React 19 application
├── models/                         # Trained ML model weights (gitignored for large files)
│   └── cv/                         # YOLOv8 weights (.pt) and label maps
├── datasets/                       # Evaluation test datasets (gitignored)
│   ├── speech/                     # Audio samples for Speech Intake evaluation
│   ├── nlp/                        # Text complaint test cases for NLP evaluation
│   ├── cv/                         # Image test cases for Computer Vision evaluation
│   └── e2e/                        # End-to-end pipeline test scenarios
├── scripts/                        # Standalone utility scripts
│   ├── seed_db.py                  # Seed database with demo data
│   ├── generate_embeddings.py      # Batch generate BGE-M3 embeddings
│   └── export_eval.py             # Export Mutagent evaluation results
├── docs/                           # Project-level documentation
│   ├── PRD.md                      # Product Requirements Document
│   ├── ARCHITECTURE_REPORT.md      # Architecture report
│   ├── PROJECT_STRUCTURE.md        # This file
│   ├── API_CONTRACTS.md            # Request/response contracts
│   └── DEPLOYMENT.md               # Deployment guide
├── .github/                        # GitHub CI/CD workflows
│   └── workflows/
│       ├── backend-ci.yml          # Lint + pytest on backend PRs
│       └── frontend-ci.yml         # Lint + build on frontend PRs
├── docker/                         # Container configurations
│   ├── backend.Dockerfile
│   ├── frontend.Dockerfile
│   └── docker-compose.yml          # Full stack: PostgreSQL + Redis + backend + frontend
├── SATHARK_PRD.md                  # Master PRD at repo root
├── .gitignore
├── .env.example
├── README.md
└── LICENSE
```

---

## Backend (`backend/`)

```
backend/
│
├── main.py                         # App entry point — create_app() factory + lifespan
├── requirements.txt                # Pinned Python dependencies
├── setup.cfg                       # Tool config (pytest, mypy)
├── conftest.py                     # Root pytest fixtures
├── .env                            # Local environment variables (GITIGNORED)
├── .env.example                    # Environment variable template
├── .gitignore
│
│── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
│   CONFIGURATION
│── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
│
├── config/                         # Application configuration (read-only at runtime)
│   ├── __init__.py                 #   Re-exports: Settings, get_settings, setup_logging
│   ├── settings.py                 #   Pydantic BaseSettings — all env vars validated
│   └── logging.py                  #   Loguru configuration (JSON/text, levels)
│
│── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
│   API LAYER (HTTP Interface)
│── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
│
├── api/                            # HTTP endpoint definitions (thin controllers)
│   ├── __init__.py
│   ├── router.py                   #   Top-level router — mounts all v1 routers
│   ├── dependencies.py             #   Shared API deps: auth guard, DB session
│   └── v1/                         #   Version 1 endpoints
│       ├── __init__.py
│       ├── health.py               #     GET /api/v1/health — liveness probe
│       ├── auth.py                 #     POST /auth/login, /auth/register → {token, user}
│       ├── complaints.py           #     CRUD for citizen complaints
│       ├── incidents.py            #     Incident queries for officers
│       ├── pipeline.py             #     POST /pipeline/{id}/run — trigger AI pipeline
│       ├── ai.py                   #     AI inference: /ai/categorize, /ai/vision,
│       │                           #       /ai/duplicate-check, /ai/transcribe, /ai/translate
│       ├── notifications.py        #     Notification endpoints
│       ├── users.py                #     User management endpoints
│       ├── departments.py          #     Department CRUD endpoints
│       ├── audit_logs.py           #     Audit log query endpoints (admin)
│       └── analytics.py            #     Dashboard KPIs and trend data
│
│── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
│   DOMAIN MODULES (Business Logic)
│── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
│
├── modules/                        # Domain modules — each follows identical structure
│   │
│   ├── complaints/                 # Complaint lifecycle management
│   │   ├── __init__.py
│   │   ├── service.py              #   Create, update, verify complaint
│   │   ├── repository.py           #   Complaint DB queries
│   │   ├── schemas.py              #   ComplaintCreate, ComplaintResponse, etc.
│   │   ├── models.py               #   SQLAlchemy ORM: Complaint table
│   │   ├── constants.py            #   ComplaintStatus, category lists
│   │   ├── exceptions.py           #   ComplaintNotFoundError
│   │   └── utils.py                #   Reference number generation
│   │
│   ├── incidents/                  # Incident management (AI-created)
│   │   ├── __init__.py
│   │   ├── service.py              #   Create/update incident, link complaints
│   │   ├── repository.py           #   Incident DB queries
│   │   ├── schemas.py              #   IncidentSummary, IncidentDetail
│   │   ├── models.py               #   SQLAlchemy ORM: Incident table
│   │   ├── constants.py            #   IncidentStatus, PriorityLevel
│   │   └── exceptions.py           #   IncidentNotFoundError
│   │
│   ├── users/                      # User management and authentication
│   │   ├── __init__.py
│   │   ├── service.py              #   Register, login, profile update
│   │   ├── repository.py           #   User DB queries
│   │   ├── schemas.py              #   UserRegister, UserLogin, TokenResponse
│   │   ├── models.py               #   SQLAlchemy ORM: User table
│   │   ├── auth.py                 #   JWT token creation, password hash/verify
│   │   ├── constants.py            #   UserRole enum
│   │   └── exceptions.py           #   InvalidCredentialsError
│   │
│   ├── departments/                # Department management
│   │   ├── __init__.py
│   │   ├── service.py              #   Department CRUD
│   │   ├── repository.py           #   Department DB queries
│   │   ├── schemas.py              #   DepartmentCreate, DepartmentResponse
│   │   ├── models.py               #   SQLAlchemy ORM: Department table
│   │   └── constants.py            #   Department codes
│   │
│   ├── notifications/              # Notification management
│   │   ├── __init__.py
│   │   ├── service.py              #   Create notification, mark as read
│   │   ├── repository.py           #   Notification DB queries
│   │   ├── schemas.py              #   NotificationCreate, NotificationResponse
│   │   ├── models.py               #   SQLAlchemy ORM: Notification table
│   │   └── constants.py            #   Notification kind constants
│   │
│   └── timeline/                   # Incident timeline (append-only audit)
│       ├── __init__.py
│       ├── service.py              #   Append timeline event
│       ├── repository.py           #   Timeline DB queries
│       ├── schemas.py              #   TimelineEvent schema
│       ├── models.py               #   SQLAlchemy ORM: IncidentTimeline table
│       └── constants.py            #   Event type constants
│
│── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
│   AI AGENTS
│── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
│
├── agents/                         # AI agent implementations
│   ├── __init__.py
│   ├── base.py                     #   Abstract BaseAgent class
│   │
│   ├── speech/                     # 🎤 Speech Intake Agent (Groq Whisper-large-v3)
│   │   ├── __init__.py
│   │   ├── agent.py                #     Audio → transcript + lang + translation
│   │   ├── providers.py            #     Abstract ASR provider interface
│   │   ├── groq_provider.py        #     Groq Whisper implementation
│   │   ├── stub_providers.py       #     Mock provider for testing
│   │   ├── schemas.py              #     SpeechInput, SpeechOutput
│   │   └── exceptions.py           #     SpeechProcessingError
│   │
│   ├── nlp/                        # 🧠 NLP Agent (Groq Llama-3.1-8B-Instant)
│   │   ├── __init__.py
│   │   ├── agent.py                #     Text → severity + entities + keywords + summary
│   │   ├── providers.py            #     Abstract LLM provider interface
│   │   ├── groq_provider.py        #     Groq Llama implementation
│   │   ├── stub_providers.py       #     Mock provider for testing
│   │   ├── schemas.py              #     NLPInput, NLPOutput
│   │   ├── prompts.py              #     Prompt templates
│   │   └── exceptions.py           #     NLPProcessingError
│   │
│   ├── cv/                         # 👁️ Computer Vision Agent (YOLOv8 + Vision Reasoning)
│   │   ├── __init__.py
│   │   ├── agent.py                #     Image → detection + severity
│   │   ├── detector.py             #     YOLOv8 wrapper
│   │   ├── vision_reasoning.py     #     Gemini Flash / Qwen2.5-VL with fallback
│   │   ├── schemas.py              #     CVInput, CVOutput
│   │   ├── constants.py            #     Supported categories, thresholds
│   │   └── exceptions.py           #     CVProcessingError
│   │
│   ├── duplicate/                  # 🔗 Duplicate Detection Agent (BGE-M3)
│   │   ├── __init__.py
│   │   ├── agent.py                #     Location filter → category → semantic similarity
│   │   ├── embedding.py            #     BGE-M3 embedding generation
│   │   ├── similarity.py           #     Cosine similarity + geo-distance
│   │   ├── schemas.py              #     DuplicateInput, DuplicateOutput
│   │   ├── constants.py            #     Similarity threshold, radius
│   │   └── exceptions.py
│   │
│   ├── triage/                     # 🔍 Triage Agent (composes NLP + CV + Duplicate)
│   │   ├── __init__.py
│   │   ├── agent.py                #     Orchestrates NLP → CV → Duplicate → decide
│   │   ├── schemas.py              #     TriageInput, TriageOutput
│   │   └── exceptions.py
│   │
│   ├── priority/                   # ⚡ Priority Engine (Rule-Based + Explainable)
│   │   ├── __init__.py
│   │   ├── agent.py                #     Incident data → score + explanation
│   │   ├── engine.py               #     8-factor scoring engine
│   │   ├── factors.py              #     Individual factor calculators
│   │   ├── schemas.py              #     PriorityInput, PriorityOutput
│   │   ├── constants.py            #     Weights, aging curves, thresholds
│   │   └── exceptions.py
│   │
│   └── summarization/              # 📋 Summarization Agent (Groq Llama)
│       ├── __init__.py
│       ├── agent.py                #     Generates incident summary from complaints
│       ├── providers.py            #     LLM provider interface
│       ├── groq_provider.py        #     Groq Llama implementation
│       ├── stub_providers.py       #     Mock provider
│       ├── schemas.py              #     SummarizationInput, SummarizationOutput
│       ├── prompts.py              #     Summarization prompt templates
│       └── exceptions.py
│
│── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
│   PIPELINE + INFRASTRUCTURE + AI SUPPORT
│── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
│
├── pipeline/                       # Complaint processing pipeline
│   ├── __init__.py
│   ├── orchestrator.py             #   Chains: Speech → Triage → Priority → Summary
│   ├── schemas.py                  #   PipelineInput, PipelineOutput
│   └── exceptions.py
│
├── core/                           # Cross-cutting infrastructure
│   ├── __init__.py
│   ├── database.py                 #   Async engine, session factory, get_db()
│   ├── storage.py                  #   File upload/download (local / MinIO)
│   ├── security.py                 #   JWT create/verify, bcrypt hash/verify
│   ├── middleware.py               #   Request logging, timing, X-Request-ID
│   ├── responses.py                #   SuccessResponse, ErrorResponse, PaginatedResponse
│   ├── exceptions.py               #   SatharkError base hierarchy
│   ├── constants.py                #   UserRole, ComplaintStatus, Category, Priority enums
│   │                               #   ⚠️ MUST match frontend/sathark-connect/src/lib/types.ts
│   ├── validators.py               #   validate_coordinates(), validate_image_file()
│   └── dependencies.py             #   get_current_user(), require_role()
│
├── ai_logs/                        # AI decision audit trail
│   ├── __init__.py
│   ├── logger.py                   #   log_agent_decision() → ai_logs table
│   ├── schemas.py                  #   AILogEntry schema
│   └── repository.py
│
├── prompts/                        # Centralised prompt management
│   ├── __init__.py
│   ├── loader.py                   #   load_prompt("name") → str
│   ├── constants.py                #   PROMPT_VERSION, MODEL_PROMPT_MAPPING
│   └── templates/
│       ├── complaint_understanding.txt
│       ├── incident_summarization.txt
│       ├── translation.txt
│       └── vision_reasoning.txt
│
├── mutagent/                       # Mutagent lifecycle
│   ├── __init__.py
│   ├── spec/                       #   Agent specifications
│   ├── evaluate/                   #   Evaluation runners + metrics + reporters
│   ├── diagnose/                   #   Error pattern analysis
│   ├── traces/                     #   Trace output (GITIGNORED)
│   └── reports/                    #   Generated reports (committed)
│
│── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
│   TESTING + MIGRATIONS + STORAGE + DOCS
│── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
│
├── tests/
│   ├── conftest.py
│   ├── unit/                       #   One test file per agent/module
│   ├── integration/                #   E2E pipeline + API tests
│   └── fixtures/                   #   sample_audio.wav, sample_image.jpg, etc.
│
├── alembic/                        #   Database schema migrations
│   ├── alembic.ini
│   ├── env.py
│   └── versions/
│
├── uploads/                        #   Local file uploads (GITIGNORED)
│   ├── images/
│   └── audio/
│
└── docs/
    ├── backend_stack.md
    └── speech_tests.md
```

---

## Frontend (`frontend/sathark-connect/`)

> **Stack**: TanStack Start + TanStack Router + React 19 + Vite 8 + Tailwind CSS v4 + shadcn/ui + Bun

```
frontend/
└── sathark-connect/                    # TanStack Start application
    │
    ├── package.json                    # Dependencies & scripts (bun run dev/build/lint)
    ├── bun.lock                        # Bun lockfile
    ├── bunfig.toml                     # Bun configuration
    ├── vite.config.ts                  # Lovable TanStack Start Vite config
    ├── tsconfig.json                   # TypeScript config (@ alias → src/)
    ├── components.json                 # shadcn/ui config (New York style, slate base)
    ├── eslint.config.js                # ESLint flat config
    ├── .prettierrc                     # Prettier config
    ├── .prettierignore
    ├── .gitignore
    ├── AGENTS.md                       # Lovable agents config
    ├── README.md                       # Frontend documentation
    │
    ├── public/                         # Static assets (served as-is)
    │   ├── favicon.png                 #   Sathark favicon
    │   └── robots.txt                  #   SEO robots
    │
    └── src/
        │
        ├── router.tsx                  # TanStack Router factory + QueryClient
        ├── routeTree.gen.ts            # Auto-generated route tree (DO NOT EDIT)
        ├── server.ts                   # SSR server entry + error wrapper
        ├── start.ts                    # TanStack Start entry point
        ├── styles.css                  # Global styles + Tailwind CSS v4 imports
        │
        │── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
        │   ROUTES (File-Based Routing — TanStack Router)
        │── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
        │
        ├── routes/
        │   ├── __root.tsx              # Root layout: providers, head, 404, error boundary
        │   ├── index.tsx               # /              — Public landing page
        │   ├── login.tsx               # /login         — Demo login with role selection
        │   ├── register.tsx            # /register      — Citizen registration
        │   ├── app.tsx                 # /app/*         — Auth guard + AppShell layout
        │   ├── app.index.tsx           # /app           — Redirect → /app/dashboard
        │   ├── app.dashboard.tsx       # /app/dashboard — Role-aware KPIs + charts
        │   ├── app.complaints.new.tsx  # /app/complaints/new — Multi-step AI complaint form
        │   ├── app.complaints.index.tsx# /app/complaints     — Filterable complaint list
        │   ├── app.complaints.$id.tsx  # /app/complaints/:id — Detail: timeline, AI, actions
        │   ├── app.incidents.tsx       # /app/incidents       — Officer incident queue
        │   ├── app.map.tsx             # /app/map             — City map + heatmap (Leaflet)
        │   ├── app.analytics.tsx       # /app/analytics       — Charts dashboard (Recharts)
        │   ├── app.reports.tsx         # /app/reports         — CSV/Excel/PDF exports
        │   ├── app.track.tsx           # /app/track           — Public complaint tracking
        │   ├── app.sos.tsx             # /app/sos             — Emergency SOS submission
        │   ├── app.notifications.tsx   # /app/notifications   — Notification centre
        │   ├── app.profile.tsx         # /app/profile         — Profile editing
        │   ├── app.settings.tsx        # /app/settings        — Theme + language
        │   ├── app.users.tsx           # /app/users           — User management (admin)
        │   ├── app.officers.tsx        # /app/officers        — Officer management (admin)
        │   ├── app.departments.tsx     # /app/departments     — Department config (admin)
        │   ├── app.audit-logs.tsx      # /app/audit-logs      — Audit log viewer (admin)
        │   └── README.md
        │
        │── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
        │   COMPONENTS (Grouped by Domain)
        │── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
        │
        ├── components/
        │   ├── ui/                     # shadcn/ui primitives (46 Radix-based components)
        │   │   ├── accordion.tsx       │   ├── calendar.tsx
        │   │   ├── alert-dialog.tsx    │   ├── card.tsx
        │   │   ├── alert.tsx           │   ├── carousel.tsx
        │   │   ├── aspect-ratio.tsx    │   ├── chart.tsx
        │   │   ├── avatar.tsx          │   ├── checkbox.tsx
        │   │   ├── badge.tsx           │   ├── collapsible.tsx
        │   │   ├── breadcrumb.tsx      │   ├── command.tsx
        │   │   ├── button.tsx          │   ├── context-menu.tsx
        │   │   ├── dialog.tsx          │   ├── navigation-menu.tsx
        │   │   ├── drawer.tsx          │   ├── pagination.tsx
        │   │   ├── dropdown-menu.tsx   │   ├── popover.tsx
        │   │   ├── form.tsx            │   ├── progress.tsx
        │   │   ├── hover-card.tsx      │   ├── radio-group.tsx
        │   │   ├── input-otp.tsx       │   ├── resizable.tsx
        │   │   ├── input.tsx           │   ├── scroll-area.tsx
        │   │   ├── label.tsx           │   ├── select.tsx
        │   │   ├── menubar.tsx         │   ├── separator.tsx
        │   │   ├── sheet.tsx           │   ├── toggle.tsx
        │   │   ├── sidebar.tsx         │   ├── toggle-group.tsx
        │   │   ├── skeleton.tsx        │   ├── tooltip.tsx
        │   │   ├── slider.tsx          │   ├── table.tsx
        │   │   ├── sonner.tsx          │   ├── tabs.tsx
        │   │   ├── switch.tsx          │   └── textarea.tsx
        │   │
        │   ├── ai/                     # AI-powered UI panels
        │   │   └── AiPanels.tsx        #   AI categorisation, vision detection, duplicate check
        │   │
        │   ├── brand/                  # Brand identity
        │   │   └── Logo.tsx            #   Sathark logo (mark + wordmark variants)
        │   │
        │   ├── charts/                 # Dashboard visualisations
        │   │   └── Charts.tsx          #   Recharts: trend, category, priority, status
        │   │
        │   ├── common/                 # Shared domain components
        │   │   ├── Badges.tsx          #   Priority, status, category badges
        │   │   ├── DataTable.tsx       #   Sortable/filterable data table
        │   │   ├── GlassCard.tsx       #   Glassmorphism card wrapper
        │   │   └── StatCard.tsx        #   KPI metric card (icon + value + trend)
        │   │
        │   ├── layout/                 # App shell and navigation
        │   │   ├── AppShell.tsx        #   Main layout: sidebar + topbar + content
        │   │   ├── AppSidebar.tsx      #   Collapsible sidebar (role-based nav groups)
        │   │   ├── GlobalSearch.tsx    #   Omni-search (cmdk — complaints, users, actions)
        │   │   └── Topbar.tsx          #   Top bar: breadcrumb, search, notifications, user
        │   │
        │   └── map/                    # Map components
        │       ├── GeoMap.tsx          #   Map container with Leaflet provider
        │       ├── MapCanvas.tsx       #   Map rendering with markers + heatmap
        │       └── map-types.ts        #   Map TypeScript interfaces
        │
        │── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
        │   HOOKS
        │── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
        │
        ├── hooks/
        │   └── use-mobile.tsx          # Responsive breakpoint detection
        │
        │── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
        │   LIB (Core Application Logic)
        │── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
        │
        ├── lib/
        │   ├── app-state.tsx           # AppStateProvider — global context
        │   │                           #   Auth, theme, language, complaints, users,
        │   │                           #   departments, notifications, audit logs
        │   │                           #   Actions: signIn, signOut, addComplaint,
        │   │                           #   updateStatus, assign, merge, pushNotification
        │   │                           #   Derived: visibleComplaints, myNotifications
        │   │
        │   ├── api.ts                  # Mock API layer (swap mock → fetch for integration)
        │   │                           #   login, register, listComplaints, listUsers,
        │   │                           #   listDepartments, listNotifications, listAuditLogs,
        │   │                           #   aiCategorize, aiDuplicateCheck, aiVision,
        │   │                           #   aiTranslate, aiTranscribe
        │   │
        │   ├── types.ts                # All TypeScript types & constants
        │   │                           #   Complaint, AppUser, Notification, AuditLog,
        │   │                           #   Department, TimelineEvent, AiFactor, VisionDetection
        │   │                           #   Role, ComplaintStatus, Priority, Category (13 values),
        │   │                           #   EmergencyType, LanguageCode (8 languages),
        │   │                           #   STATUS_FLOW
        │   │
        │   ├── nav.ts                  # Navigation config — role-based sidebar groups
        │   │                           #   Workspace, Operations, Administration, Account
        │   │
        │   ├── analytics.ts            # Analytics calculators (pure functions)
        │   │                           #   monthlyTrend, byCategory, byPriority, byStatus,
        │   │                           #   departmentPerformance, kpis, toMapPoints
        │   │
        │   ├── format.ts               # Display formatters
        │   │                           #   relativeTime, formatDate, formatDateTime,
        │   │                           #   initials, compact
        │   │
        │   ├── export.ts               # Data export utilities
        │   │                           #   downloadCsv, downloadJsonAsExcel, printPdf
        │   │
        │   ├── utils.ts                # cn() — tailwind-merge + clsx class merger
        │   ├── route-helpers.tsx        # Route navigation helpers
        │   ├── error-capture.ts        # SSR error capture + description
        │   ├── error-page.ts           # Error page rendering
        │   ├── lovable-error-reporting.ts # Platform error reporting
        │   │
        │   └── mock/                   # Mock data layer
        │       └── seed.ts             #   30+ realistic complaints, 10+ users,
        │                               #   5 departments (GHMC Hyderabad), notifications,
        │                               #   audit logs with Indian civic data
        │
        │── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
        │   ASSETS
        │── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
        │
        └── assets/
            ├── sathark-hero.jpg                # Landing page hero image
            ├── sathark-logo.png.asset.json      # Logo asset reference
            └── sathark-mark.png.asset.json      # Favicon asset reference
```

---

## Quick Reference — Backend Module Pattern

Every backend domain module follows this exact structure:

```
module/
├── __init__.py          # Public API exports
├── service.py           # Business logic (NEVER touches DB directly)
├── repository.py        # Database queries (ONLY file that uses SQLAlchemy)
├── schemas.py           # Pydantic DTOs (request/response contracts)
├── models.py            # SQLAlchemy ORM (table definition)
├── constants.py         # Enums, fixed values, defaults
├── exceptions.py        # Module-specific errors (inherit SatharkError)
└── utils.py             # Module-specific helpers (optional)
```

## Quick Reference — Frontend ↔ Backend Constants

| Constant | Frontend (`lib/types.ts`) | Backend (`core/constants.py`) |
|----------|--------------------------|-------------------------------|
| **Status** | `"NEW" \| "UNDER_REVIEW" \| "ASSIGNED" \| "IN_PROGRESS" \| "RESOLVED" \| "CLOSED"` | Must match |
| **Priority** | `"LOW" \| "MEDIUM" \| "HIGH" \| "CRITICAL"` | Must match |
| **Categories** | 13 values: Roads, Garbage, Drainage, Water Supply, Electricity, Water Leakage, Streetlights, Public Safety, Flood, Fire, Fallen Trees, Disaster, Others | Must match |
| **Roles** | `"citizen" \| "officer" \| "admin"` | Must match (lowercase) |

---

> **Team VYOM** · SATHARK Project Structure v2 · August 2026
