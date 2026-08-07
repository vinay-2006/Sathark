# 🛡️ SATHARK — Software Architecture Report

> **AI-Powered Civic Incident Intelligence Platform**
> Principal Architecture Design · Team VYOM · August 2026

---

## Table of Contents

| # | Section | # | Section |
|---|---------|---|---------|
| 1 | [Overall Repository Structure](#section-1-overall-repository-structure) | 9 | [Integration Strategy](#section-9-integration-strategy) |
| 2 | [Backend Architecture](#section-2-backend-architecture) | 10 | [Developer Ownership](#section-10-developer-ownership) |
| 3 | [Frontend Architecture](#section-3-frontend-architecture) | 11 | [Merge Conflict Prevention](#section-11-merge-conflict-prevention) |
| 4 | [Module-Based Architecture](#section-4-module-based-architecture) | 12 | [Development Order](#section-12-development-order) |
| 5 | [AI Architecture](#section-5-ai-architecture) | 13 | [Scalability Review](#section-13-scalability-review) |
| 6 | [Shared Infrastructure](#section-6-shared-infrastructure) | 14 | [Architecture Validation](#section-14-architecture-validation) |
| 7 | [API Design](#section-7-api-design) | 15 | [Final Deliverables](#section-15-final-deliverables) |
| 8 | [Database Ownership](#section-8-database-ownership) | | |

---

# Section 1: Overall Repository Structure

## Design Principles

1. **Monorepo with clear top-level boundaries** — Frontend, backend, and shared tooling co-exist but never share runtime code
2. **Module-per-agent isolation** — Each AI agent is a self-contained package
3. **Convention over configuration** — Identical internal structure across all modules eliminates decision fatigue
4. **Infrastructure-as-config** — All deployment, CI, and environment configuration lives at the repository root

## Repository Root Tree

```
sathark/
├── backend/                    # FastAPI application (Python)
├── frontend/
│   └── sathark-connect/        # TanStack Start + React 19 application (TypeScript)
├── models/                     # Trained ML model weights & configs
│   └── cv/                     # YOLOv8 weights, label maps
├── datasets/                   # Evaluation datasets (gitignored for large files)
│   ├── speech/                 # Audio samples for Speech Intake evaluation
│   ├── nlp/                    # Text complaint test cases
│   ├── cv/                     # Image test cases for CV pipeline
│   └── e2e/                    # End-to-end pipeline test scenarios
├── scripts/                    # One-off utility scripts
│   ├── seed_db.py              # Database seeding with demo data
│   ├── generate_embeddings.py  # Batch embedding generation
│   └── export_eval.py         # Export Mutagent evaluation results
├── docs/                       # Project-level documentation
│   ├── PRD.md                  # Product Requirements Document
│   ├── ARCHITECTURE_REPORT.md  # This document
│   ├── PROJECT_STRUCTURE.md    # Folder tree with explanations
│   ├── API_CONTRACTS.md        # API request/response contracts
│   └── DEPLOYMENT.md           # Deployment guide
├── .github/                    # CI/CD workflows
│   └── workflows/
│       ├── backend-ci.yml      # Lint + test backend on PR
│       └── frontend-ci.yml     # Lint + build frontend on PR
├── docker/                     # Docker configurations
│   ├── backend.Dockerfile
│   ├── frontend.Dockerfile
│   └── docker-compose.yml      # Full-stack local dev environment
├── SATHARK_PRD.md              # Master PRD at repo root
├── .gitignore
├── .env.example                # Root-level env template
├── README.md
└── LICENSE
```

## Why This Structure

| Directory | Rationale |
|-----------|-----------|
| `backend/` | Self-contained Python project with its own `requirements.txt`, `.env`, and virtual environment. No runtime imports from `frontend/`. |
| `frontend/sathark-connect/` | Independent TanStack Start application. Has its own `package.json`, `bun.lock`, and build pipeline. Named `sathark-connect` as the user-facing product name. |
| `models/` | ML model artifacts (YOLOv8 `.pt` files). Separated from backend source to keep the Python package lightweight. Referenced at runtime via config paths. |
| `datasets/` | Evaluation data for Mutagent lifecycle. Large files excluded from git via `.gitignore` and tracked via Git LFS or symlinks. |
| `scripts/` | Operational scripts that run outside the application process. Seeding, batch processing, export utilities. |
| `docs/` | All project-level documentation that isn't code-adjacent. Code-adjacent docs live in `backend/docs/`. |
| `.github/` | Minimal CI — linting and tests on pull requests only. No complex deployment pipelines for hackathon. |
| `docker/` | Compose file for one-command local dev setup (PostgreSQL + pgvector + Redis + backend + frontend). |

---

# Section 2: Backend Architecture

## Complete Backend Tree

```
backend/
├── main.py                         # Application entry point, factory, lifespan
├── requirements.txt                # Pinned Python dependencies
├── setup.cfg                       # Tool configuration (pytest, mypy)
├── conftest.py                     # Root-level pytest fixtures
├── .env                            # Local environment (gitignored)
├── .env.example                    # Environment template
├── .gitignore
│
├── config/                         # Application configuration
│   ├── __init__.py                 # Exports Settings, get_settings, setup_logging
│   ├── settings.py                 # Pydantic Settings model
│   └── logging.py                  # Loguru configuration
│
├── api/                            # HTTP interface layer (controllers)
│   ├── __init__.py
│   ├── router.py                   # Top-level router aggregator
│   ├── dependencies.py             # Shared API dependencies (auth, db session)
│   └── v1/                         # Version 1 endpoints
│       ├── __init__.py
│       ├── health.py               # GET /health
│       ├── auth.py                 # POST /auth/login, /auth/register
│       ├── complaints.py           # Complaint CRUD endpoints
│       ├── incidents.py            # Incident query endpoints
│       ├── pipeline.py             # Pipeline trigger endpoint
│       ├── notifications.py        # Notification endpoints
│       ├── users.py                # User management endpoints
│       ├── departments.py          # Department endpoints
│       ├── audit_logs.py           # Audit log query endpoints
│       ├── analytics.py            # Dashboard analytics/KPI endpoints
│       └── ai.py                   # AI inference endpoints (categorize, vision, duplicate-check, transcribe, translate)
│
├── modules/                        # Domain modules (business logic)
│   ├── complaints/                 # Complaint lifecycle management
│   │   ├── __init__.py
│   │   ├── service.py              # Complaint business logic
│   │   ├── repository.py           # Complaint database queries
│   │   ├── schemas.py              # Complaint Pydantic schemas
│   │   ├── models.py               # Complaint SQLAlchemy ORM model
│   │   ├── constants.py            # Complaint statuses, categories
│   │   ├── exceptions.py           # ComplaintNotFoundError, etc.
│   │   └── utils.py                # Complaint-specific helpers
│   │
│   ├── incidents/                  # Incident management
│   │   ├── __init__.py
│   │   ├── service.py
│   │   ├── repository.py
│   │   ├── schemas.py
│   │   ├── models.py
│   │   ├── constants.py
│   │   └── exceptions.py
│   │
│   ├── users/                      # User & auth management
│   │   ├── __init__.py
│   │   ├── service.py
│   │   ├── repository.py
│   │   ├── schemas.py
│   │   ├── models.py
│   │   ├── constants.py
│   │   ├── auth.py                 # JWT creation, verification, password hashing
│   │   └── exceptions.py
│   │
│   ├── departments/                # Department management
│   │   ├── __init__.py
│   │   ├── service.py
│   │   ├── repository.py
│   │   ├── schemas.py
│   │   ├── models.py
│   │   └── constants.py
│   │
│   ├── notifications/              # Notification management
│   │   ├── __init__.py
│   │   ├── service.py
│   │   ├── repository.py
│   │   ├── schemas.py
│   │   ├── models.py
│   │   └── constants.py
│   │
│   └── timeline/                   # Incident timeline (append-only events)
│       ├── __init__.py
│       ├── service.py
│       ├── repository.py
│       ├── schemas.py
│       ├── models.py
│       └── constants.py
│
├── agents/                         # AI agent implementations
│   ├── __init__.py
│   ├── base.py                     # Abstract base agent class
│   │
│   ├── speech/                     # Speech Intake Agent
│   │   ├── __init__.py
│   │   ├── agent.py                # Agent orchestrator
│   │   ├── providers.py            # ASR provider interface
│   │   ├── groq_provider.py        # Groq Whisper implementation
│   │   ├── stub_providers.py       # Mock providers for testing
│   │   ├── schemas.py              # SpeechInput, SpeechOutput
│   │   └── exceptions.py           # SpeechProcessingError
│   │
│   ├── nlp/                        # NLP / Complaint Understanding
│   │   ├── __init__.py
│   │   ├── agent.py                # NLP agent orchestrator
│   │   ├── providers.py            # LLM provider interface
│   │   ├── groq_provider.py        # Groq Llama implementation
│   │   ├── stub_providers.py       # Mock providers for testing
│   │   ├── schemas.py              # NLPInput, NLPOutput
│   │   ├── prompts.py              # Prompt templates for complaint understanding
│   │   └── exceptions.py           # NLPProcessingError
│   │
│   ├── cv/                         # Computer Vision Agent
│   │   ├── __init__.py
│   │   ├── agent.py                # CV agent orchestrator
│   │   ├── detector.py             # YOLOv8 detection wrapper
│   │   ├── vision_reasoning.py     # Gemini Flash / Qwen2.5-VL reasoning
│   │   ├── schemas.py              # CVInput, CVOutput
│   │   ├── constants.py            # Supported categories, thresholds
│   │   └── exceptions.py           # CVProcessingError
│   │
│   ├── duplicate/                  # Duplicate Detection Agent
│   │   ├── __init__.py
│   │   ├── agent.py                # Duplicate detection orchestrator
│   │   ├── embedding.py            # BGE-M3 embedding generation
│   │   ├── similarity.py           # Cosine similarity + location matching
│   │   ├── schemas.py              # DuplicateInput, DuplicateOutput
│   │   ├── constants.py            # Similarity thresholds, distance radius
│   │   └── exceptions.py
│   │
│   ├── triage/                     # Triage Agent (orchestrates NLP + CV + Duplicate)
│   │   ├── __init__.py
│   │   ├── agent.py                # Triage orchestrator
│   │   ├── schemas.py              # TriageInput, TriageOutput
│   │   └── exceptions.py
│   │
│   ├── priority/                   # Priority Intelligence Engine
│   │   ├── __init__.py
│   │   ├── agent.py                # Priority calculation orchestrator
│   │   ├── engine.py               # Rule-based scoring engine
│   │   ├── factors.py              # Individual factor calculators
│   │   ├── schemas.py              # PriorityInput, PriorityOutput, PriorityExplanation
│   │   ├── constants.py            # Weights, thresholds, aging curves
│   │   └── exceptions.py
│   │
│   └── summarization/              # AI Summarization Agent
│       ├── __init__.py
│       ├── agent.py                # Summarization orchestrator
│       ├── providers.py            # LLM provider interface
│       ├── groq_provider.py        # Groq Llama implementation
│       ├── stub_providers.py       # Mock providers
│       ├── schemas.py              # SummarizationInput, SummarizationOutput
│       ├── prompts.py              # Summarization prompt templates
│       └── exceptions.py
│
├── pipeline/                       # Complaint processing pipeline orchestration
│   ├── __init__.py
│   ├── orchestrator.py             # Main pipeline orchestrator
│   ├── schemas.py                  # PipelineInput, PipelineOutput
│   └── exceptions.py               # PipelineError
│
├── core/                           # Shared infrastructure
│   ├── __init__.py
│   ├── database.py                 # Engine, session factory, get_db dependency
│   ├── storage.py                  # File storage abstraction (local / MinIO)
│   ├── security.py                 # JWT utilities, password hashing
│   ├── middleware.py               # Request logging, timing middleware
│   ├── responses.py                # Standardised response envelopes
│   ├── exceptions.py               # Base exception hierarchy
│   ├── constants.py                # App-wide constants (roles, statuses)
│   ├── validators.py               # Shared validators (coordinates, file types)
│   └── dependencies.py             # Shared FastAPI dependencies
│
├── mutagent/                       # Mutagent lifecycle management
│   ├── __init__.py
│   ├── spec/                       # Agent specifications
│   ├── evaluate/                   # Evaluation runners
│   ├── diagnose/                   # Diagnostics
│   ├── traces/                     # Trace file output directory
│   └── reports/                    # Generated evaluation reports
│
├── ai_logs/                        # AI decision logging
│   ├── __init__.py
│   ├── logger.py                   # AI log writer
│   ├── schemas.py                  # AILogEntry schema
│   └── repository.py              # AI log database queries
│
├── prompts/                        # Centralised prompt template management
│   ├── __init__.py
│   ├── loader.py                   # Prompt file loader
│   ├── templates/                  # Prompt template files
│   └── constants.py                # Prompt versioning, model mappings
│
├── tests/                          # Test suite
│   ├── conftest.py
│   ├── unit/
│   ├── integration/
│   └── fixtures/
│
├── alembic/                        # Database migrations
│
├── uploads/                        # Local file upload directory (gitignored)
│   ├── images/
│   └── audio/
│
└── docs/                           # Backend-specific documentation
    ├── backend_stack.md
    └── speech_tests.md
```

## Folder Responsibility Table

| Folder | Responsibility | Owned By |
|--------|---------------|----------|
| `config/` | Application settings, environment loading, logging setup | Shared (rarely changes) |
| `api/v1/` | HTTP endpoint definitions. Thin controllers that validate input and delegate to services | Dev 3 |
| `modules/` | Domain business logic. Service layer, repository layer, ORM models, schemas | Per-module ownership |
| `agents/` | AI agent implementations. Each agent is a self-contained package with its own provider abstraction | Per-agent ownership |
| `pipeline/` | Orchestration logic that chains agents together in sequence | Dev 3 |
| `core/` | Shared infrastructure: database, storage, security, middleware, responses | Dev 3 |
| `mutagent/` | Mutagent lifecycle: spec, build, evaluate, diagnose, optimize | Dev 4 |
| `ai_logs/` | Structured AI decision logging to the ai_logs database table | Dev 2 |
| `prompts/` | Centralised prompt templates referenced by NLP and Summarization agents | Dev 2 |
| `tests/` | All test code. Unit tests mirror the module they test | Same developer as the module |
| `alembic/` | Database schema migrations | Dev 3 |

---

# Section 3: Frontend Architecture

## Technology Stack (Actual Implementation)

The frontend is a **TanStack Start** full-stack React application built with the Lovable platform scaffold.

| Technology | Version | Purpose |
|-----------|---------|---------|
| **React** | 19.2 | UI framework |
| **TanStack Start** | 1.168 | Full-stack meta-framework (SSR, file-based routing) |
| **TanStack Router** | 1.170 | Type-safe file-based routing |
| **TanStack React Query** | 5.101 | Server state management and data fetching |
| **Vite** | 8.2 | Build tooling and dev server |
| **TypeScript** | 5.8 | Type safety |
| **Tailwind CSS** | 4.2 (v4) | Utility-first CSS framework |
| **shadcn/ui** | New York style | 46 Radix-based UI primitives |
| **Recharts** | 2.15 | Dashboard charts and visualisations |
| **Leaflet + React Leaflet** | 1.9 / 5.0 | Map rendering with OpenStreetMap tiles |
| **Motion** (Framer Motion) | 13.0 | Micro-animations and transitions |
| **React Hook Form + Zod** | 7.71 / 3.24 | Form management with schema validation |
| **Sonner** | 2.0 | Toast notification system |
| **Lucide React** | 0.575 | Icon library |
| **date-fns** | 4.1 | Date formatting utilities |
| **Bun** | (runtime) | Package manager and script runner |
| **Nitro** | 3.0 (beta) | Server engine for TanStack Start SSR |

> [!NOTE]
> The frontend uses **Bun** as its package manager (`bun.lock`), **not** npm/yarn. Use `bun install` and `bun run dev` for local development.

## Complete Frontend Tree

```
frontend/
└── sathark-connect/                    # TanStack Start application root
    ├── package.json                    # Dependencies & scripts (dev, build, lint, format)
    ├── bun.lock                        # Bun lockfile (deterministic installs)
    ├── bunfig.toml                     # Bun configuration
    ├── vite.config.ts                  # Lovable TanStack Start Vite config
    ├── tsconfig.json                   # TypeScript configuration (@ alias → src/)
    ├── components.json                 # shadcn/ui config (New York style, slate base)
    ├── eslint.config.js                # ESLint flat config
    ├── .prettierrc                     # Prettier formatting config
    ├── .prettierignore                 # Prettier ignore patterns
    ├── .gitignore
    ├── AGENTS.md                       # Lovable agents config
    ├── README.md                       # Frontend documentation
    │
    ├── public/                         # Static assets served at root
    │   ├── favicon.png                 # Sathark favicon
    │   └── robots.txt                  # SEO robots configuration
    │
    └── src/
        ├── router.tsx                  # TanStack Router factory (creates router + QueryClient)
        ├── routeTree.gen.ts            # Auto-generated route tree (DO NOT EDIT)
        ├── server.ts                   # SSR server entry + error wrapper
        ├── start.ts                    # TanStack Start entry point
        ├── styles.css                  # Global styles + Tailwind CSS v4 imports
        │
        ├── routes/                     # File-based routing (TanStack Router convention)
        │   ├── __root.tsx              #   Root layout: providers, head, 404, error boundary
        │   ├── index.tsx               #   Landing page: / (public marketing page)
        │   ├── login.tsx               #   Login page: /login (demo credentials, role selection)
        │   ├── register.tsx            #   Registration page: /register (citizen sign-up)
        │   ├── app.tsx                 #   App shell: /app/* (auth guard + AppShell layout)
        │   ├── app.index.tsx           #   App redirect: /app → /app/dashboard
        │   ├── app.dashboard.tsx       #   Dashboard: /app/dashboard (role-aware KPIs + charts)
        │   ├── app.complaints.new.tsx  #   New complaint: /app/complaints/new (multi-step AI form)
        │   ├── app.complaints.index.tsx#   Complaint list: /app/complaints (filterable table)
        │   ├── app.complaints.$id.tsx  #   Complaint detail: /app/complaints/:id (timeline, AI, actions)
        │   ├── app.incidents.tsx       #   Incident management: /app/incidents (officer/admin)
        │   ├── app.map.tsx             #   City map & heatmap: /app/map (Leaflet)
        │   ├── app.analytics.tsx       #   Analytics dashboard: /app/analytics (Recharts)
        │   ├── app.reports.tsx         #   Reports: /app/reports (CSV/Excel/PDF export)
        │   ├── app.track.tsx           #   Track complaint: /app/track (public tracking)
        │   ├── app.sos.tsx             #   Emergency SOS: /app/sos (one-tap emergency)
        │   ├── app.notifications.tsx   #   Notification centre: /app/notifications
        │   ├── app.profile.tsx         #   User profile: /app/profile
        │   ├── app.settings.tsx        #   Settings: /app/settings (theme, language)
        │   ├── app.users.tsx           #   User management: /app/users (admin only)
        │   ├── app.officers.tsx        #   Officer management: /app/officers (admin only)
        │   ├── app.departments.tsx     #   Department management: /app/departments (admin only)
        │   ├── app.audit-logs.tsx      #   Audit logs: /app/audit-logs (admin only)
        │   └── README.md              #   Routes documentation
        │
        ├── components/                 # Reusable UI components (grouped by domain)
        │   ├── ui/                     #   shadcn/ui primitives (46 components)
        │   │   ├── accordion.tsx
        │   │   ├── alert-dialog.tsx
        │   │   ├── alert.tsx
        │   │   ├── aspect-ratio.tsx
        │   │   ├── avatar.tsx
        │   │   ├── badge.tsx
        │   │   ├── breadcrumb.tsx
        │   │   ├── button.tsx
        │   │   ├── calendar.tsx
        │   │   ├── card.tsx
        │   │   ├── carousel.tsx
        │   │   ├── chart.tsx
        │   │   ├── checkbox.tsx
        │   │   ├── collapsible.tsx
        │   │   ├── command.tsx
        │   │   ├── context-menu.tsx
        │   │   ├── dialog.tsx
        │   │   ├── drawer.tsx
        │   │   ├── dropdown-menu.tsx
        │   │   ├── form.tsx
        │   │   ├── hover-card.tsx
        │   │   ├── input-otp.tsx
        │   │   ├── input.tsx
        │   │   ├── label.tsx
        │   │   ├── menubar.tsx
        │   │   ├── navigation-menu.tsx
        │   │   ├── pagination.tsx
        │   │   ├── popover.tsx
        │   │   ├── progress.tsx
        │   │   ├── radio-group.tsx
        │   │   ├── resizable.tsx
        │   │   ├── scroll-area.tsx
        │   │   ├── select.tsx
        │   │   ├── separator.tsx
        │   │   ├── sheet.tsx
        │   │   ├── sidebar.tsx
        │   │   ├── skeleton.tsx
        │   │   ├── slider.tsx
        │   │   ├── sonner.tsx
        │   │   ├── switch.tsx
        │   │   ├── table.tsx
        │   │   ├── tabs.tsx
        │   │   ├── textarea.tsx
        │   │   ├── toggle-group.tsx
        │   │   ├── toggle.tsx
        │   │   └── tooltip.tsx
        │   │
        │   ├── ai/                     #   AI-powered UI components
        │   │   └── AiPanels.tsx        #     AI categorisation, vision, duplicate panels
        │   │
        │   ├── brand/                  #   Brand identity components
        │   │   └── Logo.tsx            #     Sathark logo (mark + wordmark variants)
        │   │
        │   ├── charts/                 #   Dashboard chart components
        │   │   └── Charts.tsx          #     Recharts wrappers: trend, category, priority, status
        │   │
        │   ├── common/                 #   Shared domain components
        │   │   ├── Badges.tsx          #     Priority, status, category badges
        │   │   ├── DataTable.tsx       #     Generic sortable/filterable data table
        │   │   ├── GlassCard.tsx       #     Glassmorphism card wrapper
        │   │   └── StatCard.tsx        #     KPI metric card (icon + value + label + trend)
        │   │
        │   ├── layout/                 #   App shell and navigation
        │   │   ├── AppShell.tsx        #     Main layout: sidebar + topbar + content area
        │   │   ├── AppSidebar.tsx      #     Collapsible sidebar with role-based navigation
        │   │   ├── GlobalSearch.tsx    #     Omni-search: complaints, users, actions (cmdk)
        │   │   └── Topbar.tsx          #     Top bar: breadcrumb, search, notifications, user menu
        │   │
        │   └── map/                    #   Map components
        │       ├── GeoMap.tsx          #     Map container with Leaflet provider
        │       ├── MapCanvas.tsx       #     Map rendering with markers and heatmap
        │       └── map-types.ts        #     Map-related TypeScript interfaces
        │
        ├── hooks/                      # Custom React hooks
        │   └── use-mobile.tsx          #   Responsive breakpoint detection hook
        │
        ├── lib/                        # Core application logic
        │   ├── app-state.tsx           #   AppStateProvider: global state context
        │   │                           #     (auth, theme, complaints, notifications, audit logs)
        │   ├── api.ts                  #   Mock API layer (drop-in replaceable with real fetch calls)
        │   │                           #     Endpoints: login, register, listComplaints, listUsers,
        │   │                           #     listDepartments, listNotifications, listAuditLogs,
        │   │                           #     aiCategorize, aiDuplicateCheck, aiVision, aiTranslate, aiTranscribe
        │   ├── types.ts                #   All TypeScript types: Complaint, AppUser, Notification,
        │   │                           #     AuditLog, Department, TimelineEvent, AiFactor, VisionDetection,
        │   │                           #     Role, ComplaintStatus, Priority, Category, EmergencyType, etc.
        │   ├── nav.ts                  #   Navigation config: role-based sidebar groups
        │   │                           #     (Workspace, Operations, Administration, Account)
        │   ├── analytics.ts            #   Analytics calculators: monthlyTrend, byCategory,
        │   │                           #     byPriority, byStatus, departmentPerformance, kpis, toMapPoints
        │   ├── format.ts               #   Formatters: relativeTime, formatDate, formatDateTime, initials, compact
        │   ├── export.ts               #   Export utilities: downloadCsv, downloadJsonAsExcel, printPdf
        │   ├── utils.ts                #   cn() class name merger (tailwind-merge + clsx)
        │   ├── route-helpers.tsx        #   Route navigation helpers
        │   ├── error-capture.ts        #   Error capture & description for SSR error handling
        │   ├── error-page.ts           #   Error page rendering utility
        │   ├── lovable-error-reporting.ts # Lovable platform error reporting
        │   └── mock/                   #   Mock data layer
        │       └── seed.ts             #     Comprehensive seed data: 30+ complaints, users,
        │                               #     departments, notifications, audit logs with realistic
        │                               #     Indian civic data (Hyderabad wards, GHMC departments)
        │
        └── assets/                     # Bundled static assets
            ├── sathark-hero.jpg        #   Landing page hero image
            ├── sathark-logo.png.asset.json  # Logo asset reference
            └── sathark-mark.png.asset.json  # Mark/favicon asset reference
```

## Frontend Design Decisions

| Decision | Rationale |
|----------|-----------|
| **TanStack Start + Router** (not Next.js) | File-based routing with full type-safety. SSR capability via Nitro. Lighter weight than Next.js for a Vite-first project. |
| **TanStack React Query** | Server state management with caching, deduplication, and background refetching. The `api.ts` mock layer will be swapped for real `fetch()` calls with zero component changes. |
| **AppStateProvider context** (not Redux) | Single context provider manages auth, theme, complaints, notifications, and audit logs. Sufficient for MVP complexity without Redux boilerplate. |
| **Mock-first API layer** (`lib/api.ts`) | Every screen calls `api.ts` functions. Swapping mock bodies for `fetch("/api/...")` calls requires **no UI changes**. Function signatures mirror the intended REST contract. |
| **File-based routing** (`routes/app.*.tsx`) | Each route file is a self-contained page. `app.tsx` provides the authenticated shell. Nested `app.*` routes inherit the shell automatically. |
| **Role-based navigation** (`lib/nav.ts`) | Navigation groups and items specify `roles: Role[]`. The sidebar renders only items the current user's role permits. |
| **shadcn/ui New York style** | 46 Radix-based primitives provide accessible, composable UI. New York variant uses a more refined visual style. |
| **Domain-grouped components** | `ai/`, `brand/`, `charts/`, `common/`, `layout/`, `map/` separate concerns cleanly. No single massive `components/` folder. |
| **Comprehensive seed data** (`mock/seed.ts`) | 30+ realistic complaints with Hyderabad-specific locations, GHMC departments, AI analysis data, and timelines enable full demo without a backend. |
| **Analytics as pure functions** (`lib/analytics.ts`) | Stateless calculator functions over complaint arrays. Easy to test, easy to swap data source. |
| **Export utilities** (`lib/export.ts`) | CSV, Excel (HTML table), and PDF (print) export built-in. Officers can download reports without a backend. |

## Key Route Map

| Route File | URL Path | Role Access | Description |
|-----------|----------|-------------|-------------|
| `index.tsx` | `/` | Public | Landing page with hero, features, CTA |
| `login.tsx` | `/login` | Public | Demo credential login with role selection |
| `register.tsx` | `/register` | Public | Citizen registration form |
| `app.dashboard.tsx` | `/app/dashboard` | All roles | Role-aware dashboard with KPIs and charts |
| `app.complaints.new.tsx` | `/app/complaints/new` | Citizen, Admin | Multi-step AI-assisted complaint form |
| `app.complaints.index.tsx` | `/app/complaints` | Citizen | Filterable complaint history list |
| `app.complaints.$id.tsx` | `/app/complaints/:id` | All roles | Complaint detail: timeline, AI analysis, officer actions |
| `app.incidents.tsx` | `/app/incidents` | Officer, Admin | Incident queue with priority sorting |
| `app.map.tsx` | `/app/map` | Officer, Admin | City map with complaint markers and heatmap |
| `app.analytics.tsx` | `/app/analytics` | Officer, Admin | Charts: trends, category, priority, department KPIs |
| `app.reports.tsx` | `/app/reports` | Officer, Admin | Exportable reports (CSV, Excel, PDF) |
| `app.sos.tsx` | `/app/sos` | All roles | Emergency SOS one-tap submission |
| `app.track.tsx` | `/app/track` | All roles | Public complaint tracking by reference number |
| `app.notifications.tsx` | `/app/notifications` | All roles | Notification centre with read/unread |
| `app.profile.tsx` | `/app/profile` | All roles | User profile editing |
| `app.settings.tsx` | `/app/settings` | All roles | Theme toggle, language selection |
| `app.users.tsx` | `/app/users` | Admin | User management (CRUD, enable/disable) |
| `app.officers.tsx` | `/app/officers` | Admin | Officer management and assignment |
| `app.departments.tsx` | `/app/departments` | Admin | Department configuration |
| `app.audit-logs.tsx` | `/app/audit-logs` | Admin | System audit log viewer |

## State Management Architecture

```mermaid
flowchart TD
    subgraph "AppStateProvider (lib/app-state.tsx)"
        AUTH["Auth State\n(token, user, signIn, signOut)"]
        PREFS["Preferences\n(theme, language)"]
        DATA["Data Store\n(complaints, users, departments,\nnotifications, auditLogs)"]
        ACTIONS["Actions\n(addComplaint, updateStatus,\nassignComplaint, mergeComplaint,\npushNotification, log)"]
        DERIVED["Derived State\n(visibleComplaints, myNotifications,\nunreadCount)"]
    end

    PERSIST["localStorage\n(sathark.session,\nsathark.prefs)"]

    AUTH <--> PERSIST
    PREFS <--> PERSIST
    DATA --> DERIVED
    AUTH --> DERIVED
```

> [!IMPORTANT]
> The `useApp()` hook is the **sole** way components access global state. Role-based visibility filtering happens in the provider via `visibleComplaints` and `myNotifications` computed values.

---

# Section 4: Module-Based Architecture

## The Standard Module Pattern

Every backend domain module follows an identical internal structure. This convention eliminates decision-making about where to place code and makes onboarding trivial.

```
module/
├── __init__.py          # Public API exports
├── service.py           # Business logic layer
├── repository.py        # Database access layer (queries only)
├── schemas.py           # Pydantic models (request/response DTOs)
├── models.py            # SQLAlchemy ORM models
├── constants.py         # Module-specific constants, enums
├── exceptions.py        # Module-specific exception classes
└── utils.py             # Module-specific helper functions (optional)
```

## Layer Responsibilities

```mermaid
flowchart TD
    API["api/v1/endpoint.py\n(Controller)"] --> SVC["module/service.py\n(Business Logic)"]
    SVC --> REPO["module/repository.py\n(Data Access)"]
    REPO --> DB["PostgreSQL"]
    SVC --> AGENT["agents/*/agent.py\n(AI Processing)"]
    
    API -.->|validates with| SCH["module/schemas.py\n(DTOs)"]
    SVC -.->|uses| SCH
    REPO -.->|maps to/from| MDL["module/models.py\n(ORM)"]
```

### Why Each File Exists

| File | Purpose | Rule |
|------|---------|------|
| `service.py` | Contains all business rules and orchestration. Coordinates between repository, agents, and other services. | **Never imports SQLAlchemy directly.** |
| `repository.py` | Raw database operations — INSERT, SELECT, UPDATE, DELETE. Returns ORM model instances. | **Never called directly from a router.** |
| `schemas.py` | Pydantic models for API request/response serialisation and inter-service data transfer. | **Never contains database logic.** |
| `models.py` | SQLAlchemy ORM model definitions. Maps to database tables. | **Never imported outside of repository.py within the same module.** Other modules use schemas. |
| `constants.py` | Enums, status strings, category lists, default values. | **Never imported across modules.** Use `core/constants.py` for shared constants. |
| `exceptions.py` | Module-specific exception subclasses of `core.exceptions.SatharkError`. | **Always inherits from the base hierarchy.** |
| `utils.py` | Small helper functions specific to this module. | **If a utility is used by two or more modules, move it to `core/`.** |

## Why This Pattern

1. **Separation of Concerns**: Each layer has exactly one job. Testing is straightforward because you can mock one layer to test another.
2. **Independent Development**: Developer A can build `modules/complaints/` while Developer B builds `modules/incidents/` with zero file overlap.
3. **Consistent Navigation**: Any developer can find the service layer of any module by going to `modules/<name>/service.py`. No guessing.
4. **Testability**: Repository methods can be unit-tested with a mock session. Services can be tested with a mock repository.

---

# Section 5: AI Architecture

## Overview

The AI layer is organised as a collection of **independent agents**, each encapsulating a single AI capability. Agents communicate via strongly-typed Pydantic schemas — never via raw dictionaries or global state.

```mermaid
flowchart TD
    subgraph Pipeline["Pipeline Orchestrator"]
        direction LR
        SPEECH["🎤 Speech\nAgent"] --> TRIAGE["🔍 Triage\nAgent"]
        TRIAGE --> PRIORITY["⚡ Priority\nAgent"]
        PRIORITY --> SUMMARY["📋 Summarization\nAgent"]
    end

    subgraph Triage_Internal["Triage Agent Internals"]
        NLP["NLP Agent"] --> CV["CV Agent"]
        CV --> DUP["Duplicate\nAgent"]
    end

    TRIAGE --> Triage_Internal
```

## Agent Folder Structure

### `agents/speech/` — Speech Intake Agent

| File | Responsibility |
|------|---------------|
| `agent.py` | Orchestrates speech processing: accepts audio → calls provider → returns transcript + language + translation |
| `providers.py` | Abstract base class for ASR providers |
| `groq_provider.py` | Groq Whisper-large-v3 implementation |
| `stub_providers.py` | Mock provider returning deterministic results for testing |
| `schemas.py` | `SpeechInput` (audio_file, input_type), `SpeechOutput` (transcript, detected_language, english_translation, confidence) |
| `exceptions.py` | `SpeechProcessingError`, `UnsupportedAudioFormatError` |

### `agents/nlp/` — NLP / Complaint Understanding Agent

| File | Responsibility |
|------|---------------|
| `agent.py` | Single Groq Llama inference: complaint text → structured JSON (severity, entities, landmarks, keywords, summary) |
| `providers.py` | Abstract LLM provider interface |
| `groq_provider.py` | Groq Llama-3.1-8B-Instant implementation |
| `stub_providers.py` | Mock provider for testing |
| `schemas.py` | `NLPInput`, `NLPOutput` (severity, entities, landmarks, keywords, summary) |
| `prompts.py` | Prompt templates for complaint understanding |
| `exceptions.py` | `NLPProcessingError`, `PromptFormatError` |

### `agents/cv/` — Computer Vision Agent

| File | Responsibility |
|------|---------------|
| `agent.py` | Orchestrates image analysis: category check → YOLOv8 detection → vision reasoning |
| `detector.py` | YOLOv8 wrapper: loads model, runs inference, returns detections |
| `vision_reasoning.py` | Gemini Flash / Qwen2.5-VL vision reasoning with automatic fallback |
| `schemas.py` | `CVInput` (image, category), `CVOutput` (detected_object, confidence, visual_severity) |
| `constants.py` | Supported categories (Road, Flood, Garbage), confidence thresholds |
| `exceptions.py` | `CVProcessingError`, `UnsupportedCategoryError` |

### `agents/duplicate/` — Duplicate Detection Agent

| File | Responsibility |
|------|---------------|
| `agent.py` | Orchestrates duplicate detection: location filter → category match → semantic similarity |
| `embedding.py` | BGE-M3 embedding generation wrapper |
| `similarity.py` | Cosine similarity computation + location-based filtering |
| `schemas.py` | `DuplicateInput`, `DuplicateOutput` (is_duplicate, matched_incident_id, similarity_score) |
| `constants.py` | Similarity threshold (e.g., 0.85), location radius (e.g., 50m) |
| `exceptions.py` | `EmbeddingGenerationError` |

### `agents/triage/` — Triage Agent (Orchestrator)

| File | Responsibility |
|------|---------------|
| `agent.py` | Orchestrates NLP → CV → Duplicate Detection. Decides whether to create a new incident or attach to existing. |
| `schemas.py` | `TriageInput`, `TriageOutput` (includes NLP output, CV output, duplicate result, incident_id, action taken) |
| `exceptions.py` | `TriageProcessingError` |

> [!IMPORTANT]
> The Triage Agent does **not** re-implement NLP, CV, or Duplicate Detection. It **composes** those agents. Each sub-agent is imported and called via its public interface.

### `agents/priority/` — Priority Intelligence Engine

| File | Responsibility |
|------|---------------|
| `agent.py` | Entry point: accepts incident data → delegates to engine → returns score + explanation |
| `engine.py` | Core scoring logic: evaluates all 8 factors, applies weights, produces final score |
| `factors.py` | Individual factor calculators: severity, public_impact, duplicate_growth, aging, evidence_confidence, critical_infrastructure, citizen_signals, visual_severity |
| `schemas.py` | `PriorityInput`, `PriorityOutput` (score, level, explanation with per-factor breakdown) |
| `constants.py` | Factor weights, aging curves per category, priority level thresholds (0-30: LOW, 31-60: MEDIUM, 61-85: HIGH, 86-100: CRITICAL) |
| `exceptions.py` | `PriorityCalculationError` |

### `agents/summarization/` — AI Summarization Agent

| File | Responsibility |
|------|---------------|
| `agent.py` | Generates incident summary from all linked complaints using Groq Llama |
| `providers.py` | Abstract LLM provider interface |
| `groq_provider.py` | Groq Llama-3.1-8B-Instant implementation |
| `stub_providers.py` | Mock provider |
| `schemas.py` | `SummarizationInput` (incident data + complaint list), `SummarizationOutput` (summary text, trigger) |
| `prompts.py` | Summarization prompt templates |
| `exceptions.py` | `SummarizationError` |

## Prompt Management (`prompts/`)

Centralised prompt templates are stored as text files and loaded at runtime:

```
prompts/
├── loader.py               # load_prompt("complaint_understanding") → str
├── constants.py             # MODEL_PROMPT_MAPPING, PROMPT_VERSION
└── templates/
    ├── complaint_understanding.txt
    ├── incident_summarization.txt
    ├── translation.txt
    └── vision_reasoning.txt
```

## Explainable AI

Explainability is **embedded** in each agent's output schema. The frontend renders these directly via the `AiPanels.tsx` component and the `PriorityExplanation` component:

| Field | Type | Present In | Frontend Rendering |
|-------|------|-----------|-------------------|
| `confidence` | `float` | Speech, NLP, CV | `AiPanels.tsx` — confidence progress bar |
| `reasoning` / `aiFactors` | `AiFactor[]` | Priority | `app.complaints.$id.tsx` — factor breakdown list |
| `visionDetections` | `VisionDetection[]` | CV | `AiPanels.tsx` — detection cards with confidence |
| `aiSummary` | `str` | Summarization | `app.complaints.$id.tsx` — summary card |
| `timestamp` | `datetime` | All agents (via AI Logs) | Audit log entries |

## AI Logs (`ai_logs/`)

Every agent invocation is logged to the `ai_logs` database table. The frontend's audit log viewer (`app.audit-logs.tsx`) displays these entries to administrators.

## Mutagent (`mutagent/`)

```
mutagent/
├── spec/               # Agent specifications
├── evaluate/           # Evaluation runners
├── diagnose/           # Error pattern analysis
├── traces/             # Runtime trace output (gitignored)
└── reports/            # Generated evaluation reports
```

---

# Section 6: Shared Infrastructure

## `core/` — The Shared Foundation

The `core/` package contains infrastructure that is used across all modules and agents. It has **no business logic** — only technical concerns.

```
core/
├── database.py          # Async engine, session factory, get_db dependency
├── storage.py           # File storage abstraction
├── security.py          # JWT creation/verification, password hashing
├── middleware.py         # Request logging, timing, correlation ID
├── responses.py         # Standardised API response envelopes
├── exceptions.py        # Base exception hierarchy
├── constants.py         # App-wide constants (roles, statuses, categories)
├── validators.py        # Shared validators (coordinate ranges, file MIME types)
└── dependencies.py      # Shared FastAPI dependencies (current_user, require_role)
```

### Detailed Responsibilities

| File | Responsibility | Used By |
|------|---------------|---------|
| `database.py` | Creates the async SQLAlchemy engine and session factory. Provides `get_db()` as a FastAPI dependency. | All `repository.py` files via dependency injection |
| `storage.py` | File upload/download abstraction. `save_file(category, file)` → path, `get_file(path)` → bytes. | Complaint image uploads, audio file storage |
| `security.py` | JWT and bcrypt utilities. | `modules/users/auth.py`, `api/dependencies.py` |
| `middleware.py` | Request/response logging. Adds `X-Request-ID` header. | `main.py` |
| `responses.py` | `SuccessResponse`, `ErrorResponse`, `PaginatedResponse`. | All `api/v1/` endpoints |
| `exceptions.py` | `SatharkError` base, `NotFoundError`, `ForbiddenError`, `ExternalServiceError`. | All modules and agents |
| `constants.py` | `UserRole`, `ComplaintStatus`, `IncidentStatus`, `Category`, `PriorityLevel` enums. Must align with frontend `types.ts`. | All modules |
| `validators.py` | `validate_coordinates()`, `validate_image_file()`, `validate_audio_file()`. | Complaint and pipeline services |
| `dependencies.py` | `get_current_user()`, `require_role()`, `get_db()`. | All authenticated API endpoints |

> [!IMPORTANT]
> The `core/constants.py` enums **must** stay in sync with `frontend/sathark-connect/src/lib/types.ts`. The frontend defines `ComplaintStatus = "NEW" | "UNDER_REVIEW" | "ASSIGNED" | "IN_PROGRESS" | "RESOLVED" | "CLOSED"` and `Priority = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL"` and `Category` with 13 values. The backend constants must match exactly.

## Frontend ↔ Backend Constant Alignment

| Constant | Frontend (`types.ts`) | Backend (`core/constants.py`) |
|----------|----------------------|------------------------------|
| **ComplaintStatus** | `"NEW" \| "UNDER_REVIEW" \| "ASSIGNED" \| "IN_PROGRESS" \| "RESOLVED" \| "CLOSED"` | Must match |
| **Priority** | `"LOW" \| "MEDIUM" \| "HIGH" \| "CRITICAL"` | Must match |
| **Categories** | `"Roads" \| "Garbage" \| "Drainage" \| "Water Supply" \| "Electricity" \| "Water Leakage" \| "Streetlights" \| "Public Safety" \| "Flood" \| "Fire" \| "Fallen Trees" \| "Disaster" \| "Others"` | Must match |
| **Roles** | `"citizen" \| "officer" \| "admin"` | Must match (lowercase) |

---

# Section 7: API Design

## Versioned Route Structure

All API routes are served under `/api/v1/`. The frontend's `api.ts` mock layer documents the expected contract with endpoint comments.

```
/api/v1/
├── /health                         # Health check
├── /auth/
│   ├── POST /login                 # → { token, user }
│   └── POST /register              # → { token, user }
├── /complaints/
│   ├── POST /                      # Create complaint (text or voice)
│   ├── GET /                       # List complaints (filtered by role visibility)
│   ├── GET /{id}                   # Get complaint detail
│   └── PATCH /{id}/status          # Update complaint status
├── /incidents/
│   ├── GET /                       # List incidents (officer — filtered, sorted by priority)
│   ├── GET /{id}                   # Get incident detail
│   └── PATCH /{id}/status          # Update incident status (officer)
├── /pipeline/
│   └── POST /{complaint_id}/run    # Trigger AI pipeline for a complaint
├── /ai/
│   ├── POST /categorize            # AI category classification → { category, confidence, alternatives, priority, emergency, keywords }
│   ├── POST /duplicate-check       # AI duplicate detection → [{ complaint, score }]
│   ├── POST /vision                # AI image analysis → { detections, caption }
│   ├── POST /translate             # AI translation → { translated, detectedLanguage, note }
│   └── POST /transcribe            # AI speech-to-text → transcript string
├── /users/
│   ├── GET /                       # List users
│   └── PATCH /{id}                 # Update user
├── /departments/
│   └── GET /                       # List departments
├── /notifications/
│   ├── GET /                       # Get user's notifications
│   └── PATCH /{id}/read            # Mark notification as read
├── /audit-logs/
│   └── GET /                       # Get audit logs (admin only)
└── /analytics/
    └── GET /dashboard              # Dashboard KPIs and trend data
```

> [!NOTE]
> The `/ai/*` endpoints are added to match the frontend's mock API layer (`aiCategorize`, `aiDuplicateCheck`, `aiVision`, `aiTranslate`, `aiTranscribe`). These enable the multi-step AI-assisted complaint form to call individual AI capabilities independently.

## Response Contracts

Contracts derived from the frontend's `lib/types.ts` and `lib/api.ts`:

### Auth Response
```json
{ "token": "jwt-string", "user": { "id", "name", "email", "phone", "role", "status", "joinedAt", ... } }
```

### Complaint Object (full)
```json
{
  "id", "reference", "title", "description", "originalLanguage", "translated",
  "category", "aiCategoryConfidence", "priority", "status", "isEmergency",
  "emergencyType", "departmentId", "officerId", "citizenId", "citizenName",
  "ward", "address", "lat", "lng", "createdAt", "updatedAt", "slaDueAt",
  "resolvedAt", "images", "hasVoiceNote", "voiceTranscript",
  "aiSummary", "aiFactors": [{ "label", "weight", "detail" }],
  "visionDetections": [{ "label", "confidence" }],
  "duplicateOf", "duplicateScore", "upvotes",
  "timeline": [{ "id", "at", "status", "title", "note", "actor" }],
  "remarks": [{ "id", "author", "at", "text" }]
}
```

### AI Categorize Response
```json
{
  "category": "Roads", "confidence": 0.87,
  "alternatives": [{ "category": "Drainage", "confidence": 0.62 }],
  "priority": "HIGH", "emergency": false,
  "keywords": ["pothole", "road"]
}
```

### AI Vision Response
```json
{
  "detections": [{ "label": "Pothole", "confidence": 0.91 }],
  "caption": "Frame shows pothole occupying 38% of roadway surface."
}
```

### AI Duplicate Check Response
```json
[{ "complaint": { ...ComplaintObject }, "score": 0.87 }]
```

---

# Section 8: Database Ownership

## Repository Pattern

Only `repository.py` files may execute database queries. This is the **only** layer that imports SQLAlchemy models and constructs SQL queries.

```mermaid
flowchart TD
    API["API Layer\n(api/v1/)"] -->|"calls"| SVC["Service Layer\n(module/service.py)"]
    SVC -->|"calls"| REPO["Repository Layer\n(module/repository.py)"]
    REPO -->|"queries"| DB["PostgreSQL"]
    
    SVC -.-x|"NEVER directly"| DB
    API -.-x|"NEVER directly"| DB
```

## Which Modules Own Which Tables

| Table | Owning Module | Repository |
|-------|--------------|------------|
| `users` | `modules/users/` | `modules/users/repository.py` |
| `complaints` | `modules/complaints/` | `modules/complaints/repository.py` |
| `incidents` | `modules/incidents/` | `modules/incidents/repository.py` |
| `incident_timeline` | `modules/timeline/` | `modules/timeline/repository.py` |
| `notifications` | `modules/notifications/` | `modules/notifications/repository.py` |
| `departments` | `modules/departments/` | `modules/departments/repository.py` |
| `ai_logs` | `ai_logs/` | `ai_logs/repository.py` |

## Cross-Module Access Rule

Module A calls Module B's **service** (not repository). Data is returned as **Pydantic schemas**, never as ORM model instances.

---

# Section 9: Integration Strategy

## Frontend ↔ Backend Communication

```mermaid
flowchart LR
    FE["React Frontend\n(TanStack Start)"] -->|"HTTP REST\n/api/v1/*"| API["FastAPI Backend"]
    API -->|"JSON"| FE
```

The frontend's `lib/api.ts` is designed as a **mock-first, swap-later** pattern:

```typescript
// Current: mock with simulated latency
export async function listComplaints() {
  await latency();
  return COMPLAINTS;  // from seed data
}

// Future: real API call (same signature, same return type)
export async function listComplaints() {
  const res = await fetch("/api/v1/complaints");
  return res.json();
}
```

> [!IMPORTANT]
> All frontend screens import from `lib/api.ts` and `lib/app-state.tsx` only. No component makes direct fetch calls. This means backend integration requires modifying **only** `api.ts` and `app-state.tsx` — zero component changes.

## Pipeline Orchestration (Backend)

**Decision: Direct service calls via dependency injection, NOT event-driven.**

**Rationale:**
1. **Hackathon time constraint** — Event-driven systems add significant infrastructure complexity
2. **Linear pipeline** — Speech → Triage → Priority → Summarization is inherently sequential
3. **Debuggability** — Synchronous call chains produce clear stack traces
4. **Team size** — Four developers can reason about direct calls

```mermaid
flowchart TD
    ENTRY["POST /pipeline/{id}/run"] --> ORCH["Pipeline Orchestrator"]
    ORCH --> FETCH["Fetch Complaint"]
    FETCH --> SPEECH{"Voice?"}
    SPEECH -->|Yes| SA["Speech Agent"]
    SPEECH -->|No| NLP["NLP Agent"]
    SA --> NLP
    NLP --> CV{"Image + Supported\nCategory?"}
    CV -->|Yes| CVA["CV Agent"]
    CV -->|No| DUP["Duplicate Agent"]
    CVA --> DUP
    DUP --> INC{"Duplicate?"}
    INC -->|Yes| ATTACH["Attach to\nExisting Incident"]
    INC -->|No| CREATE["Create New\nIncident"]
    ATTACH --> PRI["Priority Agent"]
    CREATE --> PRI
    PRI --> SUM["Summarization Agent"]
    SUM --> LOG["Log AI Decisions"]
    LOG --> NOTIFY["Create Notifications"]
    NOTIFY --> RETURN["Return Result"]
```

## AI Endpoint Integration

The frontend also calls individual AI endpoints during complaint creation (before pipeline runs). These are mapped to backend routes:

| Frontend API Function | Backend Route | Agent Used |
|----------------------|---------------|------------|
| `aiCategorize(text)` | `POST /api/v1/ai/categorize` | NLP Agent (partial — category + severity only) |
| `aiDuplicateCheck(text, category)` | `POST /api/v1/ai/duplicate-check` | Duplicate Agent |
| `aiVision(fileName)` | `POST /api/v1/ai/vision` | CV Agent |
| `aiTranslate(text)` | `POST /api/v1/ai/translate` | Speech Agent (translation sub-function) |
| `aiTranscribe(language)` | `POST /api/v1/ai/transcribe` | Speech Agent |

---

# Section 10: Developer Ownership

## Team Assignment

Based on the PRD's team structure (Section 26) and the constraint that **four backend developers** work independently:

### Developer 1 — Speech + Triage Agent (AI Engineer)

| Folder | Scope |
|--------|-------|
| `agents/speech/` | Complete Speech Intake Agent |
| `agents/nlp/` | Complete NLP Agent |
| `agents/cv/` | Computer Vision Agent integration |
| `agents/duplicate/` | Duplicate Detection Agent |
| `agents/triage/` | Triage Agent orchestrator |
| `tests/unit/test_speech_agent.py` | Speech agent tests |
| `tests/unit/test_nlp_agent.py` | NLP agent tests |
| `tests/unit/test_cv_agent.py` | CV agent tests |
| `tests/unit/test_duplicate_agent.py` | Duplicate detection tests |

### Developer 2 — Priority Agent (AI Engineer)

| Folder | Scope |
|--------|-------|
| `agents/priority/` | Complete Priority Intelligence Engine |
| `agents/summarization/` | Complete Summarization Agent |
| `ai_logs/` | AI decision logging system |
| `prompts/` | Centralised prompt template management |
| `tests/unit/test_priority_engine.py` | Priority engine tests |
| `tests/unit/test_summarization_agent.py` | Summarization agent tests |

### Developer 3 — Backend Integration + Infrastructure (Backend Engineer)

| Folder | Scope |
|--------|-------|
| `core/` | All shared infrastructure |
| `modules/` | All domain modules (complaints, incidents, users, departments, notifications, timeline) |
| `api/v1/` | All API endpoint files |
| `pipeline/` | Pipeline orchestrator |
| `alembic/` | Database migrations |
| `config/` | Application configuration |
| `main.py` | Application entry point |
| `tests/integration/` | Integration tests |

### Developer 4 — Mutagent + Evaluation (ML Ops)

| Folder | Scope |
|--------|-------|
| `mutagent/` | Complete Mutagent lifecycle |
| `datasets/` | Evaluation datasets |
| `scripts/` | Utility scripts |
| `docs/` | Project documentation |

> [!NOTE]
> **Frontend is assigned separately** and is not part of the four backend developers. The frontend developer owns the entire `frontend/sathark-connect/` directory.

---

# Section 11: Merge Conflict Prevention

## Files That Should NEVER Be Edited by Multiple Developers Simultaneously

| File | Owner | Rule |
|------|-------|------|
| `main.py` | Dev 3 | Only Dev 3 modifies |
| `config/settings.py` | Dev 3 | Append-only |
| `api/router.py` | Dev 3 | Only Dev 3 registers new routers |
| `core/database.py` | Dev 3 | Only Dev 3 modifies engine config |
| `core/exceptions.py` | Dev 3 | Only Dev 3 defines base exceptions |
| `requirements.txt` | Dev 3 | Centralised dependency management |
| `frontend/sathark-connect/src/lib/types.ts` | Frontend Dev | Types are the contract — coordinate with Dev 3 |
| `frontend/sathark-connect/src/lib/api.ts` | Frontend Dev | API layer — swap mock → real during integration |

## Files That CAN Be Shared Safely

| File | Why It's Safe |
|------|-------------|
| `core/constants.py` | Append-only enum additions |
| `tests/conftest.py` | Developers add different fixtures |
| `alembic/versions/` | Each migration is a new file with unique hash |

## Git Workflow

### Branch Strategy

```
main
├── dev/speech-agent          # Dev 1
├── dev/nlp-agent             # Dev 1
├── dev/cv-agent              # Dev 1
├── dev/priority-agent        # Dev 2
├── dev/summarization-agent   # Dev 2
├── dev/core-infrastructure   # Dev 3
├── dev/complaint-module      # Dev 3
├── dev/pipeline              # Dev 3
├── dev/mutagent-spec         # Dev 4
├── dev/evaluation            # Dev 4
├── dev/frontend-integration  # Frontend Dev
└── integration               # Merge point (near end)
```

### Rules

1. **Feature branches per module** — Each branch maps to exactly one folder
2. **No force pushes to `main`**
3. **Rebase before merging** — `git rebase main` before creating PR
4. **`integration` branch** — Created 4-6 hours before deadline
5. **Schema freezes** — Agent input/output schemas and frontend `types.ts` are agreed upon in hour 1-2 and committed to `main`

---

# Section 12: Development Order

## Dependency Graph

```mermaid
flowchart TD
    subgraph "Phase 0 — Contracts (Hour 0-2)"
        SCHEMA["Freeze Schemas\n+ types.ts alignment"]
    end
    
    subgraph "Phase 1 — Foundation (Hour 0-4)"
        CORE["core/\n(database, security,\nmiddleware)"]
        CONFIG["config/\n(settings, logging)"]
        MODELS["modules/*/models.py\n(ORM models)"]
    end
    
    subgraph "Phase 2 — Parallel Dev (Hour 2-16)"
        SPEECH["Speech Agent\n(Dev 1)"]
        NLP["NLP Agent\n(Dev 1)"]
        CV["CV Agent\n(Dev 1)"]
        DUP["Duplicate Agent\n(Dev 1)"]
        PRIORITY["Priority Agent\n(Dev 2)"]
        SUMMARY["Summarization Agent\n(Dev 2)"]
        MODULES["Domain Modules\n(Dev 3)"]
        MUTAGENT["Mutagent Spec\n(Dev 4)"]
        FE_INT["Frontend: swap\nmock → real API\n(Frontend Dev)"]
    end
    
    subgraph "Phase 3 — Integration (Hour 16-22)"
        TRIAGE["Triage Agent\n(Dev 1)"]
        PIPELINE["Pipeline Orchestrator\n(Dev 3)"]
        API["API Endpoints\n(Dev 3)"]
        EVAL["Evaluation Runs\n(Dev 4)"]
    end
    
    subgraph "Phase 4 — Polish (Hour 22-28)"
        E2E["E2E Tests"]
        DOCS["Documentation"]
        DEMO["Demo Prep"]
    end
    
    SCHEMA --> CORE
    SCHEMA --> SPEECH
    SCHEMA --> NLP
    SCHEMA --> PRIORITY
    SCHEMA --> SUMMARY
    SCHEMA --> MODULES
    SCHEMA --> MUTAGENT
    SCHEMA --> FE_INT
    
    CONFIG --> CORE
    CORE --> MODELS
    CORE --> MODULES
    
    NLP --> TRIAGE
    CV --> TRIAGE
    DUP --> TRIAGE
    
    SPEECH --> PIPELINE
    TRIAGE --> PIPELINE
    PRIORITY --> PIPELINE
    SUMMARY --> PIPELINE
    MODULES --> PIPELINE
    MODULES --> API
    PIPELINE --> API
    
    API --> FE_INT
    
    SPEECH --> EVAL
    TRIAGE --> EVAL
    PRIORITY --> EVAL
    SUMMARY --> EVAL
    
    API --> E2E
    EVAL --> DOCS
    E2E --> DEMO
```

## What Can Be Mocked

| Component | Mock Strategy |
|-----------|--------------|
| **Database** | In-memory SQLite or `AsyncMock` session |
| **Groq API** | `stub_providers.py` in each agent |
| **Gemini API** | Mock vision reasoning provider |
| **BGE-M3** | Mock embedding function |
| **YOLOv8** | Mock detector returns fixed detections |
| **Pipeline** | Mock individual agents |
| **Auth** | Mock `get_current_user()` dependency |
| **Frontend data** | Already uses `mock/seed.ts` — swap to `fetch()` during integration |

---

# Section 13: Scalability Review

## Will This Architecture Scale to Production SaaS?

### What Works at Scale

| Aspect | Assessment |
|--------|-----------|
| **Module isolation** | ✅ Each module is a bounded context that could become a microservice |
| **Repository pattern** | ✅ Swappable data access layer |
| **Agent abstraction** | ✅ Provider pattern allows switching AI models |
| **Frontend mock→real pattern** | ✅ `api.ts` swap requires zero component changes |
| **Role-based state filtering** | ✅ `visibleComplaints` and `myNotifications` already enforce role boundaries |

### What Would Need to Change

| Current Approach | Production Approach | Effort |
|-----------------|-------------------|--------|
| Synchronous pipeline | Async task queue (Celery/ARQ) | Medium |
| AppStateProvider context | React Query + server state | Low (React Query already imported) |
| Mock API layer | Real `fetch()` calls with error handling | Low |
| Local file storage | Object storage (S3/MinIO) | Low |
| Polling notifications | WebSocket for real-time | Medium |
| Single PostgreSQL | Read replicas + PgBouncer | Medium |
| pgvector | Dedicated vector DB at scale | Medium |

---

# Section 14: Architecture Validation

## Self-Review

### Potential Bottlenecks

| Bottleneck | Location | Mitigation |
|-----------|----------|------------|
| Sequential pipeline | `pipeline/orchestrator.py` | NLP and CV can run concurrently via `asyncio.gather` |
| Groq API rate limits | All LLM agents | Exponential backoff + stub fallback |
| BGE-M3 latency | `agents/duplicate/embedding.py` | Cache embeddings in DB |
| Frontend seed data size | `mock/seed.ts` (20KB) | Already well-structured; no issue for MVP |

### Coupling Analysis

| Coupling Risk | Severity | Resolution |
|--------------|----------|------------|
| Frontend `types.ts` ↔ Backend `constants.py` | **Medium** — must stay in sync | Document alignment table in Section 6. Freeze in hour 1-2. |
| Frontend `api.ts` ↔ Backend endpoints | **Expected** — that's the contract | Mock API signatures mirror intended REST contract by design. |
| Triage ↔ NLP/CV/Duplicate | **Expected** — composition pattern | Triage imports agent interfaces, not implementations. |

### Circular Dependency Check

```
✅ No circular dependencies exist.

Frontend:
  routes/ → components/ → lib/
  routes/ → lib/
  (No component imports from routes/)

Backend:
  api/ → modules/ → core/
  api/ → pipeline/ → agents/ → core/
  (No upward imports)
```

### Missing Components Identified and Added (vs. v1 report)

| Component | Status | Resolution |
|-----------|--------|-----------|
| `api/v1/ai.py` | Was missing | Added to match frontend's AI endpoint calls |
| `api/v1/departments.py` | Was missing | Added to match frontend's department management |
| `api/v1/audit_logs.py` | Was missing | Added to match frontend's audit log viewer |
| `api/v1/analytics.py` | Was missing | Added to match frontend's analytics dashboard |
| `api/v1/users.py` | Was missing | Added to match frontend's user management |
| `modules/departments/` | Was missing | Added to support department CRUD |
| Frontend constant alignment | Undocumented | Added alignment table in Section 6 |

---

# Section 15: Final Deliverables

## 1. Developer Ownership Table

| Developer | Role | Primary Folders |
|-----------|------|----------------|
| **Dev 1** | AI Engineer (Intake) | `agents/speech/`, `agents/nlp/`, `agents/cv/`, `agents/duplicate/`, `agents/triage/` |
| **Dev 2** | AI Engineer (Priority) | `agents/priority/`, `agents/summarization/`, `ai_logs/`, `prompts/` |
| **Dev 3** | Backend Engineer | `core/`, `modules/`, `api/`, `pipeline/`, `config/`, `alembic/`, `main.py` |
| **Dev 4** | ML Ops | `mutagent/`, `datasets/`, `scripts/`, `docs/` |
| **Frontend Dev** | Full Stack | `frontend/sathark-connect/` (entire directory) |

## 2. API Ownership Map

| Route Group | Backend Owner | Frontend Consumer |
|-------------|--------------|-------------------|
| `/api/v1/auth/` | Dev 3 | `login.tsx`, `register.tsx`, `app-state.tsx` |
| `/api/v1/complaints/` | Dev 3 | `app.complaints.*.tsx` |
| `/api/v1/incidents/` | Dev 3 | `app.incidents.tsx` |
| `/api/v1/pipeline/` | Dev 3 | Called after complaint creation |
| `/api/v1/ai/` | Dev 1 (categorize, vision, duplicate) + Dev 1 (transcribe, translate) | `app.complaints.new.tsx` (AI-assisted form) |
| `/api/v1/users/` | Dev 3 | `app.users.tsx` |
| `/api/v1/departments/` | Dev 3 | `app.departments.tsx` |
| `/api/v1/notifications/` | Dev 3 | `Topbar.tsx`, `app.notifications.tsx` |
| `/api/v1/audit-logs/` | Dev 3 | `app.audit-logs.tsx` |
| `/api/v1/analytics/` | Dev 3 | `app.analytics.tsx`, `app.dashboard.tsx` |

## 3. Integration Workflow

```mermaid
flowchart LR
    subgraph "Hour 0-2"
        S["Schema Freeze\n+ types.ts alignment"]
    end
    
    subgraph "Hour 2-16: Parallel"
        D1["Dev 1: Agents"]
        D2["Dev 2: Priority\n+ Summary"]
        D3["Dev 3: Core\n+ Modules + API"]
        D4["Dev 4: Mutagent"]
        FE["Frontend Dev:\nUI polish"]
    end
    
    subgraph "Hour 16-22: Integration"
        I1["Triage + Pipeline"]
        I2["Swap API mocks\n→ real fetch"]
        I3["Evaluation runs"]
    end
    
    subgraph "Hour 22-28: Polish"
        P1["E2E + Bug fixes"]
        P2["Demo prep"]
    end
    
    S --> D1 & D2 & D3 & D4 & FE
    D1 & D2 & D3 --> I1
    D3 --> I2
    FE --> I2
    D4 --> I3
    I1 & I2 & I3 --> P1 --> P2
```

## 4. Final Recommendations

### Critical Path Items

1. **Schema freeze in hour 1-2.** Align `backend/core/constants.py` with `frontend/sathark-connect/src/lib/types.ts`. Both must agree on status values, categories, priority levels, and roles.

2. **Stub-first development.** Every agent must have a `stub_providers.py`. Dev 3 builds the pipeline against stubs first.

3. **Frontend mock→real swap.** The frontend is already designed for this — `lib/api.ts` functions just need body replacement from `return MOCK_DATA` to `return fetch(url).then(r => r.json())`.

4. **Single `requirements.txt` gatekeeper.** Dev 3 owns dependency management.

### Architecture Quality Principles Achieved

| Principle | How It's Achieved |
|-----------|------------------|
| **Low Coupling** | Modules communicate via Pydantic schemas. Frontend communicates via `api.ts` abstraction. |
| **High Cohesion** | Each module/agent contains everything it needs. Each frontend domain component group is self-contained. |
| **Independent Development** | Backend: four developers in non-overlapping directories. Frontend: separate developer in `sathark-connect/`. |
| **Easy Integration** | Backend: pipeline orchestrator chains agents. Frontend: swap mock → real in one file. |
| **Maintainability** | Identical module structure everywhere. File-based routing is self-documenting. |
| **Scalability** | Module boundaries map to microservice boundaries. React Query ready for server state. |
| **Minimal Merge Conflicts** | No shared logic files. Shared files are append-only. |

---

> **Document Status**: ✅ Final (v2 — aligned with actual frontend)
> **Architecture Status**: 🔒 Locked
> **Ready for Implementation**: ✅

---

**Team VYOM** · SATHARK Architecture Report v2 · August 2026
