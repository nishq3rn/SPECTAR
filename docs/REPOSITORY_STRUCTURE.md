# Project SPECTAR — Repository Structure & Directory Map
**Document ID:** `SPEC-DOC-012`  
**Phase:** `Phase 1: Repository Foundation & Core Architecture`  
**Classification:** Engineering Standard & Developer Guidance  
**Revision:** `1.0.0`

---

## 1. Architectural Philosophy & Repository Governance

Project **SPECTAR** employs a decoupled, modular monorepo layout designed to sustain long-term aerospace engineering, digital twin synchronization, multi-dataset machine learning, and mission-critical telemetry streaming without continuous architectural reorganizations.

### Key Governance Principles:
1. **Decoupled Engine & UI Boundaries:** Machine learning (`ml/`), physics digital twin (`digital_twin/`), telemetry processing (`telemetry/`), and mission planning (`mission_reliability/`) are self-contained Python packages that communicate with the backend gateway via clean programmatic service APIs, not via ad-hoc imports or global state.
2. **Data Governance & Immutability:** Raw data (`data/raw/`) is strictly immutable and read-only. Intermediate conversions, feature matrices, and synthetic model outputs have designated isolated subdirectories (`data/interim/`, `data/processed/`, `data/synthetic/`).
3. **Reproducibility & Manifests:** Every registered flight log, synthetic batch, and trained model artifact is accompanied by a cryptographically hash-verified manifest (`data/manifests/` and SQLite registry).
4. **Epistemological Integrity:** Test fixtures and validation scripts (`tests/`, `backend/tests/`, `frontend/tests/`) ensure that measured ground truths, model predictions, physics synthetic runs, and uncertainty bounds remain unambiguously separated.

---

## 2. Master Repository Directory Tree

```text
aero-piston-fault-prediction/
│
├── .env.example                     # Environment template with zero credentials
├── .env                             # Local environment configuration (gitignored)
├── .gitignore                       # Repository ignore rules (OS, Python, Node, DB, artifacts)
├── pytest.ini                       # Central pytest discovery & pythonpath configuration
├── README.md                        # Master aerospace mission & development quickstart
│
├── backend/                         # FastAPI High-Performance Asynchronous Gateway
│   ├── requirements.txt             # Python runtime dependencies for backend & ML
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                  # ASGI lifecycle, CORS, correlation middleware, routing
│   │   ├── api/                     # Versioned HTTP API routers
│   │   │   └── v1/
│   │   │       ├── __init__.py      # Router aggregation (/api/v1 prefix)
│   │   │       ├── health.py        # /health and /api/v1/health deep health checks
│   │   │       ├── system.py        # /api/v1/system engine specs & runtime manifests
│   │   │       └── datasets.py      # /api/v1/datasets SQLite catalog query endpoint
│   │   ├── config/                  # Centralized Pydantic application settings
│   │   │   ├── __init__.py
│   │   │   └── settings.py          # AppSettings loaded from environment & .env
│   │   ├── core/                    # System utilities & cross-cutting concerns
│   │   │   ├── __init__.py
│   │   │   └── logging.py           # Structured JSON logger & rotating file handler
│   │   ├── database/                # SQLite WAL Persistence Layer
│   │   │   ├── __init__.py
│   │   │   ├── connection.py        # Async DatabaseManager connection pool & health probe
│   │   │   └── schema.py            # DDL definitions (metadata, datasets, engine_configs)
│   │   ├── middleware/              # HTTP middleware pipeline
│   │   │   ├── __init__.py
│   │   │   ├── correlation.py       # X-Request-ID & X-Response-Time-Ms injection
│   │   │   └── errors.py            # Standardized 404, 422, 500 JSON error envelopes
│   │   ├── schemas/                 # Pydantic v2 data models & validation schemas
│   │   │   ├── __init__.py
│   │   │   ├── errors.py            # ApiErrorResponse & ApiErrorDetail
│   │   │   └── health.py            # SystemHealthResponse, EngineStatus, SystemInfo
│   │   └── services/                # Backend business logic & orchestration
│   │       └── __init__.py
│   └── tests/                       # Backend test suite (FastAPI TestClient & Pytest)
│       ├── __init__.py
│       ├── test_database.py         # SQLite WAL initialization & failure resilience tests
│       ├── test_errors.py           # Request ID propagation & 404 error envelope tests
│       ├── test_health.py           # Health endpoint & database ping tests
│       └── test_system.py           # AE330 engine manifest & dataset catalog tests
│
├── frontend/                        # React 19 / TypeScript / Vite Single-Page Application
│   ├── index.html                   # HTML entrypoint with viewport & CSP headers
│   ├── package.json                 # Node dependencies, build scripts, & test runners
│   ├── tsconfig.json                # TypeScript compiler configuration (strict mode)
│   ├── vite.config.ts               # Vite bundler configuration & local API proxying
│   ├── tailwind.config.js           # SPECTAR aerospace palette & semantic color tokens
│   ├── postcss.config.js            # PostCSS Autoprefixer pipeline
│   ├── public/                      # Static assets, favicon, aerospace manifests
│   ├── src/
│   │   ├── main.tsx                 # React DOM mount entrypoint
│   │   ├── app/
│   │   │   └── App.tsx              # Root application layout, navigation state, health polling
│   │   ├── components/
│   │   │   ├── ErrorBoundary.tsx    # React error boundary preventing UI crashes
│   │   │   ├── app/                 # Application shell components
│   │   │   │   ├── NavRail.tsx      # Vertical 12-page aerospace navigation rail
│   │   │   │   └── TopBar.tsx       # Live status indicators, UTC clock, refresh triggers
│   │   │   └── common/              # Reusable atomic UI design system primitives
│   │   │       ├── EmptyStateCard.tsx # Gated phase dependency card for future modules
│   │   │       ├── LoadingSpinner.tsx # High-contrast telemetry loading spinner
│   │   │       ├── MetricCard.tsx   # Aerospace telemetry sensor cards with units/trends
│   │   │       └── StatusBadge.tsx  # Nominal, Advisory, Warning, Critical indicators
│   │   ├── layouts/
│   │   │   └── AppLayout.tsx        # Midnight Navy shell with status rail footer
│   │   ├── pages/
│   │   │   └── MissionControlPage.tsx # Master operational overview & health telemetry
│   │   ├── services/
│   │   │   └── api.ts               # Native fetch HTTP client with timeout & error typing
│   │   ├── styles/
│   │   │   ├── designTokens.ts      # Programmatic design tokens (colors, typography)
│   │   │   └── globals.css          # Tailwind directives, custom scrollbars, keyframe glow
│   │   └── types/
│   │       └── api.ts               # TypeScript mirror of backend Pydantic models
│   └── tests/
│       └── test_frontend_contracts.mjs # Automated Node contract validation test suite
│
├── ml/                              # Machine Learning & Fault Diagnostic Models (Phases 4–6)
│   ├── __init__.py
│   ├── baselines/                   # Healthy operating envelope baseline models
│   ├── anomaly/                     # Isolation Forests, Mahalanobis distances, Autoencoders
│   ├── classifiers/                 # XGBoost, LightGBM, Random Forest fault classifiers
│   ├── rul/                         # Remaining Useful Life temporal forecasters
│   └── evaluation/                  # ROC, confusion matrices, SHAP explainers
│
├── digital_twin/                    # Austro Engine AE330 Physics Twin & MVEM (Phases 3 & 7)
│   ├── __init__.py
│   ├── thermodynamics/              # Mean Value Engine Model (MVEM), Otto/Diesel cycles
│   ├── kinematics/                  # Crankshaft, piston displacement, valve timing
│   ├── subsystems/                  # Turbocharger, intercooler, CRDI, oil/coolant loops
│   └── degradation/                 # Wear physics models (fouling, blowby, friction)
│
├── telemetry/                       # High-Frequency Ingestion & Stream Processing (Phase 8)
│   ├── __init__.py
│   ├── parsers/                     # NGAFID, ALFA, CAN-bus binary & CSV time-series decoders
│   ├── streaming/                   # Ring buffer, sliding window aggregator, WebSocket broadcaster
│   └── validation/                  # Sensor sanity checking, out-of-range gating, dropout filters
│
├── mission_reliability/             # UAV Flight Plan & Contingency Analysis (Phase 10)
│   ├── __init__.py
│   ├── flight_envelope/             # Climb, cruise, loiter, dash power requirements
│   ├── contingency/                 # Return-To-Base (RTB) decision matrix
│   └── risk_matrix/                 # Quantitative probability of mission completion
│
├── voice_assistant/                 # Hands-Free Voice Assistant Interface (Phase 12)
│   ├── __init__.py
│   ├── wakeword/                    # Offline wake-word detection engine ("Spectar")
│   ├── nlp/                         # Domain command parsing & slot filling
│   └── synthesis/                   # Operational advisory audio generation
│
├── data/                            # Multi-Tier Data Storage Architecture
│   ├── README.md                    # Data governance, schema catalogs, & immutability rules
│   ├── raw/                         # Pristine, read-only external datasets (NGAFID, ALFA, etc.)
│   ├── interim/                     # Resampled, synchronized, converted Parquet datasets
│   ├── processed/                   # Feature matrices, train/val/test partitions
│   ├── synthetic/                   # Calibrated Austro AE330 physics simulation runs
│   └── manifests/                   # Dataset checksums, metadata cards, column definitions
│
├── configs/                         # Global Application & Domain Configurations
│   ├── austro_ae330_spec.json       # EASA TCDS E.200 certified engine baseline parameters
│   └── logging.json                 # Structured logging levels and rotation policy
│
├── scripts/                         # Operational & DevOps Tooling
│   ├── init_db.py                   # Standalone SQLite database initialization script
│   └── verify_environment.py        # System capability and dependency verification tool
│
├── docs/                            # Comprehensive Engineering Specifications
│   ├── PROJECT_UNDERSTANDING.md     # Problem statement and domain context
│   ├── SYSTEM_REQUIREMENTS.md       # 11 functional and non-functional requirement pillars
│   ├── SYSTEM_ARCHITECTURE.md       # High-level component decomposition & data flows
│   ├── DATASET_STRATEGY.md          # 7-dataset acquisition, mapping & synthetic strategy
│   ├── TARGET_ENGINE_SELECTION.md   # Austro Engine AE330 baseline engineering rationale
│   ├── TECHNOLOGY_DECISIONS.md      # Architectural Decision Records (ADR-001 to 006)
│   ├── API_ARCHITECTURE.md          # REST & WebSocket protocol specifications
│   ├── FRONTEND_DESIGN_SYSTEM.md    # Midnight Navy / Aerospace Blue design tokens & UX
│   ├── SECURITY_AND_RELIABILITY.md  # Failsafe modes, rate limiting, and zero-trust policy
│   ├── MASTER_DEVELOPMENT_ROADMAP.md # 13-phase sequential engineering roadmap
│   ├── PHASE_1_EXISTING_ENVIRONMENT_AUDIT.md # Initial environment audit & preservation plan
│   ├── REPOSITORY_STRUCTURE.md      # (This document) Master codebase directory layout
│   ├── DEVELOPMENT_SETUP.md         # Developer onboarding & operational runbook
│   ├── BACKEND_FOUNDATION.md        # FastAPI architecture, settings, & middleware report
│   ├── DATABASE_FOUNDATION.md       # SQLite WAL persistence schema & query design
│   ├── FRONTEND_FOUNDATION.md       # React 19 architecture, design tokens & contracts
│   ├── ML_INFRASTRUCTURE_PLAN.md    # Machine learning pipelines & validation strategy
│   ├── PHASE_1_TEST_REPORT.md       # Test execution results, coverage & contract proofs
│   └── PHASE_1_IMPLEMENTATION_REPORT.md # Final Phase 1 audit and milestone signoff
│
├── logs/                            # Rotating Structured Application Logs (gitignored)
│   └── spectar_app.log              # JSON structured runtime telemetry and traces
│
└── tests/                           # Project-Wide Integration & Contract Verification
    └── test_api_contracts.py        # End-to-end integration & correlation header tests
```

---

## 3. Subsystem Isolation & Boundary Rules

To guarantee that Project SPECTAR maintains its high-reliability aerospace integrity throughout the remaining phases:

1. **No Circular Dependencies:** Under no circumstances may `ml/` or `digital_twin/` import from `backend/app/api/`. Core engineering algorithms must remain pure Python libraries.
2. **Schema Uniformity:** Any data model exchanged across the API boundary must be defined in `backend/app/schemas/` using Pydantic v2 and mirrored in `frontend/src/types/api.ts`.
3. **Database Transactions:** The database layer (`backend/app/database/`) encapsulates all SQL queries. Services must not issue raw ad-hoc SQL strings scattered across route handlers.
4. **Environment Isolation:** Operational secrets and deployment URLs must be read exclusively through `backend/app/config/settings.py` via `AppSettings`, never directly from `os.environ` in service code.
