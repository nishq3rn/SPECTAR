# PROJECT SPECTAR — PHASE 14 SPECIFICATION DOCUMENT
## Document Identifier: `SPEC-DOC-217`
## Title: Final Repository Organization, Structure & Asset Hierarchy
## Classification: SENSITIVE AEROSPACE EMBEDDED SYSTEM PROTOTYPE — SIH26054
## Version: 1.0.0
## Date: 2026-11-18
## Author: Senior DevOps Architect & Systems Integration Lead, PROJECT SPECTAR

---

### Executive Summary

This document specifies the authoritative directory tree and asset segregation scheme for PROJECT SPECTAR. The repository is organized according to mission-critical aerospace software development standards: distinct modular separation among ground control station (GCS) user interface, real-time backend gateway, deterministic physics differential equation solvers, offline-trained machine learning artifacts, immutable flight records, and formal technical documentation.

---

### 1. Authoritative Top-Level Directory Tree

```
SPECTAR/
├── .env.example                     # Canonical environment configuration template
├── .gitignore                       # Source control exclusion rules
├── README.md                        # Master project documentation (SIH26054)
├── Dockerfile                       # Multi-stage production container definition
├── docker-compose.yml               # Unified multi-service orchestration manifest
├── .dockerignore                    # Container build context exclusion rules
│
├── backend/                         # Asynchronous FastAPI Gateway & Services
│   ├── app/
│   │   ├── api/v1/                  # 17 versioned REST API routes (health, twin, telemetry, etc.)
│   │   ├── config/                  # Pydantic v2 type-safe settings management
│   │   ├── core/                    # Structured JSON logging, correlation IDs, error handlers
│   │   ├── database/                # SQLite connection pool, schema migrations & DAOs
│   │   ├── middleware/              # CORS, correlation tracking, exception boundaries
│   │   ├── schemas/                 # Pydantic request/response contract schemas
│   │   └── main.py                  # ASGI application factory and lifespan manager
│   └── requirements.txt             # Backend Python dependency specifications
│
├── frontend/                        # Ground Control Station (GCS) User Interface
│   ├── dist/                        # Production compiled static bundle (HTML/CSS/JS)
│   ├── public/                      # Static aerospace assets and favicon
│   ├── src/
│   │   ├── app/App.tsx              # Root single-page application & routing
│   │   ├── components/              # Reusable UI widgets (MetricCard, Schematic, Badges)
│   │   ├── layouts/AppLayout.tsx    # High-density aerospace GCS multi-column layout
│   │   ├── pages/                   # 10 dedicated GCS monitoring and debrief views
│   │   ├── services/                # Typed API client, WebSocket bridge & speech service
│   │   ├── styles/                  # Tailwind design tokens, typography, custom animations
│   │   └── types/                   # TypeScript interfaces matching backend Pydantic schemas
│   ├── tests/                       # Automated frontend-backend schema contract tests
│   ├── package.json                 # Node.js project manifest & scripts
│   ├── tsconfig.json                # Strict TypeScript configuration
│   └── vite.config.ts               # Vite bundler, proxy rules & build settings
│
├── physics/                         # First-Principles Aerodynamic & Thermodynamic Solvers
│   ├── four_stroke_cycle.py         # Otto/Diesel thermodynamic cycle ODEs
│   ├── numerical_solvers.py         # Fixed-step Runge-Kutta 4 (RK4) integrator (3,809 Hz)
│   ├── thermodynamic_state.py       # P-V-T state equations and air-fuel mass transfer
│   └── torque_rotational_balance.py # Crankshaft rotational inertia and indicated torque balance
│
├── digital_twin/                    # Real-Time Engine Twin Runtime & Residual Gating
│   ├── observer_runtime.py          # State tracking observer & measured-vs-expected comparator
│   ├── innovation_residuals.py      # Normalized residual generator ($z$-score computation)
│   └── twin_orchestrator.py         # Telemetry synchronization & twin state publisher
│
├── telemetry/                       # Telemetry Streaming & Ingestion Pipeline
│   ├── circular_buffer.py           # Thread-safe sliding circular ring buffer (3,600 frames)
│   ├── ingestion_validator.py       # Real-time packet CRC, bounds & rate validation
│   ├── dropout_detector.py          # Sensor staleness watchdog ($\tau_{stale} = 2.0\text{ s}$)
│   └── replay_engine.py             # Deterministic high-resolution flight log replayer
│
├── diagnostics/                     # Hierarchical Diagnostic Reasoning & Fusion Engine
│   ├── anomaly_detector.py          # Dual unsupervised anomaly scoring (Autoencoder + IF)
│   ├── hypothesis_generator.py      # Rule-based fault candidate generator
│   ├── evidence_fusion.py           # Dempster-Shafer & Bayesian multi-evidence combination
│   ├── disambiguation.py            # Sensor vs physical fault machine learning classifier
│   └── health_index.py              # 6-subsystem Composite Health Index ($0–100$ EHI)
│
├── mission_reliability/             # MALE UAV Mission Feasibility & Return-to-Base Evaluator
│   ├── mission_planner.py           # Multi-waypoint segment parameter parser
│   ├── power_margin_evaluator.py    # Available-vs-demanded altitude power surplus calculator
│   ├── fuel_endurance_estimator.py  # Burn-rate integrator & 15.0 L reserve protector
│   ├── risk_assessment.py           # Multi-factor mission risk contributor ranker
│   └── rtb_decision_advisor.py      # Deterministic Return-to-Base & divert advisory logic
│
├── voice_assistant/                 # Ground Operator Audio Interface
│   ├── wake_word_detector.py        # `SPECTAR` wake-word pattern detector
│   ├── intent_classifier.py         # Deterministic regex & keyword intent parsing
│   ├── tools/tool_registry.py       # Safe read-only telemetry and health data getters
│   └── voice_controller.py          # 2-phase safety commit interlock for operational changes
│
├── ml/                              # Machine Learning Infrastructure & Feature Pipelines
│   ├── feature_extraction.py        # 18-feature engine operational feature extractor
│   ├── model_registry.py            # Deserialization and inference wrapper for 10 models
│   └── training/                    # Reproducible model training & cross-validation scripts
│
├── artifacts/                       # Validated Binary Artifacts & Empirical Results
│   ├── models/validated/            # 10 verified scikit-learn / joblib model files
│   └── benchmarks/                  # Machine-readable Phase 13 empirical benchmark JSON
│
├── configs/                         # Authoritative System Configuration Declarations
│   ├── fault_taxonomy.yaml          # Certified 5-class aero-piston failure taxonomy
│   ├── reference_engine.yaml        # Austro Engine AE330 certified parameters
│   ├── physics_model.yaml           # Thermodynamic constants and ODE step sizes
│   ├── telemetry_schema.yaml        # 24-channel sensor registry and physical ranges
│   ├── diagnostic_rules.yaml        # Bidirectional evidence weighting matrices
│   ├── evidence_fusion.yaml         # Dempster-Shafer hypothesis thresholds
│   ├── mission_profiles/            # Standard MALE UAV flight profile definitions
│   └── risk_assessment.yaml         # Operational risk categorization bounds
│
├── data/                            # Persistent Engine Data & Provenance Directory
│   ├── manifests/                   # 36 flight log provenance manifests
│   ├── processed/                   # Cleaned, unit-normalized engineering datasets
│   ├── synthetic/                   # Physics-simulated failure injection records
│   ├── model_ready/                 # Leakage-free train/validation/test feature splits
│   └── spectar.db                   # Embedded SQLite operational database
│
├── tests/                           # Master Regression Test Suite (264 Tests)
│   ├── api/                         # REST endpoint contracts & HTTP response validation
│   ├── physics/                     # First-law energy closure & ODE solver tests
│   ├── digital_twin/                # Real-time state tracking & residual tests
│   ├── telemetry/                   # Ingestion, buffer overflow & watchdog tests
│   ├── diagnostics/                 # Evidence fusion, anomaly scoring & CHI tests
│   ├── mission/                     # Power margin, fuel reserve & divert logic tests
│   ├── voice/                       # Intent parsing, tool execution & safety commit tests
│   └── ml/                          # Scikit-learn model inference speed & accuracy tests
│
├── scripts/                         # Operational & DevOps Tooling
│   ├── start_spectar.sh             # Unified one-command system launcher
│   ├── validate_environment.py      # Pre-flight environment, model & database validator
│   ├── backup_database.py           # Automated operational database snapshot utility
│   ├── restore_database.py          # Disaster recovery database restoration utility
│   ├── run_master_validation.py     # Master 3-stage validation pipeline runner
│   └── run_phase13_benchmarks.py    # Empirical latency, physics & scenario benchmarker
│
└── docs/                            # Formal Specifications & Technical Documentation
    ├── PHASE_13_*.md                # 19 Phase 13 verification and validation reports
    ├── PHASE_14_*.md                # Phase 14 deployment, packaging and delivery specs
    ├── SYSTEM_ARCHITECTURE.md       # Comprehensive system architecture manual
    ├── API_DOCUMENTATION.md         # Exhaustive REST API specification
    ├── USER_MANUAL.md               # Operator instructions for SPECTAR GCS
    ├── DEVELOPER_GUIDE.md           # Engineering extension and maintenance guide
    ├── FINAL_TECHNICAL_REPORT.md    # 13-chapter complete technical report
    ├── SIH_FINAL_PRESENTATION_CONTENT.md # 15-slide structured SIH deck content
    ├── SIH_FINAL_DEMONSTRATION_PLAN.md   # Step-by-step live demonstration runbook
    └── final_demo/                  # Demonstration diagrams and presentation assets
```

---

### 2. File Organization Rules and Isolation Guarantees

1. **Immutable Ground Truth (`data/manifests/`, `configs/`):**
   Raw flight records and reference configuration YAML files are treated as read-only assets. Runtime services are strictly forbidden from modifying reference engine specs or original flight logs.

2. **Self-Contained Model Deserialization (`artifacts/models/validated/`):**
   Model files are versioned (`V1.0`) and accompanied by rigorous schema validators. Deserialization is executed strictly through `ml/model_registry.py` with type and dimensionality assertions.

3. **Volatile State Containment (`data/spectar.db`, `logs/`):**
   Runtime application state (operator acknowledgments, active session events) is contained within SQLite and structured JSON log files. Database backup scripts allow instantaneous state rollbacks.

4. **Production Build Separation (`frontend/dist/`):**
   The compiled frontend bundle is emitted to `frontend/dist/` and can be served directly by FastAPI or NGINX as static assets, eliminating any runtime Node.js dependency in containerized production deployments.
