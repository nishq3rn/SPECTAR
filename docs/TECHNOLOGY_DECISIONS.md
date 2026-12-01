# PROJECT SPECTAR: TECHNOLOGY DECISIONS & ARCHITECTURAL TRADE-OFFS

**Document ID:** SPECTAR-DOC-006  
**Phase:** Phase 0 (Problem Understanding, Requirements & System Architecture)  
**Classification:** Architecture Decision Record (ADR) Suite  
**Revision:** 1.0.0  
**Date:** November 2026  

---

## 1. Architectural Decision Records (ADRs)

### ADR-001: Backend Framework & Language Selection
- **Status:** **APPROVED**
- **Context:** The system requires a high-performance backend capable of:
  1. Ingesting, parsing, and validating heterogeneous flight data (Parquet, CSV, MAT).
  2. Executing real-time thermodynamic state estimation ($< 15\text{ ms}$).
  3. Running multi-model AI inference ($< 25\text{ ms}$).
  4. Streaming bi-directional telemetry to the ground station UI at 1–10 Hz via WebSockets.
- **Evaluated Options:**
  1. *Python 3.11+ / FastAPI:* Universal standard for aerospace data science, direct integration with NumPy/SciPy/Scikit-Learn, high-performance async event loop (`uvloop`), automatic OpenAPI 3.1 generation, and Pydantic v2 data validation.
  2. *Rust (Actix/Axum):* Used in `rq-4-dragonfly-main`. Offers bare-metal execution speed and memory safety, but lacks native ML/data science ecosystem for rapid iterative feature engineering, SHAP attribution, and complex dataset manipulation.
  3. *Node.js / Express or Fastify:* Excellent I/O handling, but poor mathematical and scientific computation performance, requiring multi-process IPC bridges to Python for ML.
- **Decision:** **Adopt Python 3.11+ with FastAPI as the Unified Backend Core.**
- **Integration of Rust Physics Model:** The first-principles thermodynamic equations and parameter sets from `rq-4-dragonfly` (`ae330.toml`) are ported into an optimized, vectorized NumPy/SciPy physics module within the Python backend. This delivers sub-15ms execution while eliminating cross-language deployment friction.

---

### ADR-002: Frontend Architecture & Build Toolchain
- **Status:** **APPROVED**
- **Context:** The operator Ground Control Station (GCS) requires sub-millisecond chart rendering, high-density telemetry displays, fluid transitions, and interactive 3D digital twin component inspection.
- **Evaluated Options:**
  1. *React 19 / TypeScript / Vite:* Single-page application (SPA), ultra-fast Hot Module Replacement (HMR), type-safe state management, rich aerospace UI component ecosystem (Lucide, Recharts, Three.js).
  2. *Next.js (SSR / App Router):* Server-side rendering adds unnecessary architectural overhead, Node.js server dependencies, and hydration complexity for an operational desktop/workstation GCS dashboard.
  3. *Electron / Tauri Desktop Wrapper:* Can be applied in later phases for standalone air-gapped field deployment, but Vite SPA provides the cleanest immediate development baseline.
- **Decision:** **Adopt React 19 + TypeScript + Vite + Tailwind CSS.**

---

### ADR-003: Real-Time Telemetry Streaming Protocol
- **Status:** **APPROVED**
- **Context:** The GCS UI requires real-time streaming of multi-channel sensor vectors, digital twin expectations, and diagnostic alarms, while simultaneously allowing the operator to send replay control commands (pause, step, speed) and fault injection triggers.
- **Evaluated Options:**
  1. *Bi-Directional WebSockets (`ws://`):* Full-duplex, persistent TCP connection, low per-frame overhead ($< 10\text{ bytes}$ frame header), supported natively by FastAPI and browsers.
  2. *Server-Sent Events (SSE):* Unidirectional (server-to-client only); requires separate HTTP POST requests for replay control or fault injection, doubling socket overhead.
  3. *gRPC-Web:* Strong typing via Protocol Buffers, but introduces complex proxy dependencies (Envoy) and browser client overhead without significant latency advantage over WebSockets for 1–10 Hz JSON telemetry.
- **Decision:** **Adopt Bi-Directional WebSockets as the Primary Telemetry Conduit.**

---

### ADR-004: Data Storage, Timeseries Persistence & Caching
- **Status:** **APPROVED**
- **Context:** The system must manage 28,000+ flight records in Parquet, large test bench CSVs, and active streaming sessions with minimal I/O latency.
- **Evaluated Options:**
  1. *DuckDB:* In-process SQL OLAP engine optimized for direct, zero-copy querying of Parquet files (`all_flights/one_parq/`) without requiring an external database daemon.
  2. *SQLite with `aiosqlite`:* Embedded ACID relational store for user sessions, fault event logs, flight metadata, and configuration state.
  3. *In-Memory Circular Ring Buffer:* Lockless fixed-size array holding the most recent 3,600 telemetry ticks (1 hour at 1 Hz) for instant transient analysis and UI scrubbing.
  4. *PostgreSQL / TimescaleDB:* Powerful, but introduces external infrastructure overhead and service dependencies unnecessary for single-node or air-gapped MALE GCS operations.
- **Decision:** **Adopt a Hybrid Embedded Storage Strategy:**
  - **In-Memory Ring Buffer:** For active real-time telemetry streaming and transient calculations.
  - **DuckDB:** For high-throughput historical queries over NGAFID Parquet flight archives.
  - **SQLite (Async):** For operational session logs, fault events, and system configuration.

---

### ADR-005: AI / Machine Learning Framework & Model Serving
- **Status:** **APPROVED**
- **Context:** Aero-piston telemetry features are tabular, continuous time-series statistics. Diagnostic decisions must be deterministic, highly interpretable, and computationally lightweight.
- **Evaluated Options:**
  1. *Scikit-Learn & LightGBM (Gradient Boosted Trees):* Fast training, deterministic inference ($< 5\text{ ms}$), superior performance on tabular residual features, direct compatibility with SHAP and TreeExplainer for feature attribution.
  2. *Deep Neural Networks (PyTorch / LSTM / Transformer):* High parameter count, prone to hallucination/overfitting on non-stationary flight regimes, uninterpretable latent spaces, and heavy GPU inference requirements.
  3. *Isolation Forest & One-Class SVM:* Proven unsupervised anomaly boundary algorithms for detecting unknown out-of-distribution deviations.
- **Decision:** **Adopt Scikit-Learn + LightGBM + Joblib Serialization.**
  - Anomaly detection via Isolation Forest / Robust Covariance.
  - Fault classification via LightGBM / Random Forest ensembles.
  - Feature attribution via SHAP value decomposition.
  - Serialization via standard `.joblib` and structured `.json` metadata manifests.

---

### ADR-006: Interactive 3D Visualization Pipeline
- **Status:** **APPROVED**
- **Context:** The Digital Twin page requires an interactive visualization of the aero-piston engine to map cylinder temperatures, oil circuits, and localized fault indications.
- **Decision:** **Adopt Three.js / React Three Fiber with Automatic 2D Vector Fallback.**
  - A procedural/glTF 3D engine assembly displays the crankcase, 4 cylinders, turbocharger, intercooler, and oil cooler.
  - Interactive meshes respond dynamically to cylinder temperatures (color-coded thermal shader).
  - If WebGL context creation fails (e.g. low-power field terminals), an automatic fallback renders an SVG schematic diagram (`AeroPistonEngine2D`).

---

## 2. Complete Software Architecture Directory Layout

To maintain absolute structural clarity, the future Project SPECTAR repository is structured as follows:

```text
aero-piston-fault-prediction/
├── docs/                                # Project Specifications & ADRs (Phase 0 Deliverables)
│   ├── PROJECT_UNDERSTANDING.md
│   ├── SYSTEM_REQUIREMENTS.md
│   ├── SYSTEM_ARCHITECTURE.md
│   ├── DATASET_STRATEGY.md
│   ├── TARGET_ENGINE_SELECTION.md
│   ├── TECHNOLOGY_DECISIONS.md
│   ├── API_ARCHITECTURE.md
│   ├── FRONTEND_DESIGN_SYSTEM.md
│   ├── SECURITY_AND_RELIABILITY.md
│   └── MASTER_DEVELOPMENT_ROADMAP.md
├── backend/                             # Python 3.11+ FastAPI Application
│   ├── app/
│   │   ├── api/                         # REST & WebSocket Route Handlers
│   │   │   ├── v1/
│   │   │   │   ├── health.py
│   │   │   │   ├── telemetry.py
│   │   │   │   ├── digital_twin.py
│   │   │   │   ├── diagnostics.py
│   │   │   │   ├── prognostics.py
│   │   │   │   ├── mission.py
│   │   │   │   └── datasets.py
│   │   │   └── websocket.py             # Streaming Telemetry Hub
│   │   ├── core/                        # Configuration & Logging
│   │   │   ├── config.py
│   │   │   └── logging.py
│   │   ├── data_ingestion/              # Multi-Source Ingestion Pipeline
│   │   │   ├── registry.py              # Dataset Provenance Catalog
│   │   │   ├── adapters/                # Source-Aware Format Parsers
│   │   │   │   ├── ngafid_adapter.py
│   │   │   │   ├── liu_ice_adapter.py
│   │   │   │   ├── enginefaultdb_adapter.py
│   │   │   │   ├── marine_adapter.py
│   │   │   │   └── alfa_adapter.py
│   │   │   └── validation.py
│   │   ├── preprocessing/               # Residual & Feature Engineering
│   │   │   ├── transient_filter.py
│   │   │   ├── residual_engine.py
│   │   │   ├── feature_extractor.py
│   │   │   └── zscore_normalizer.py
│   │   ├── physics/                     # First-Principles Digital Twin Engine
│   │   │   ├── atmosphere.py            # ISA Atmosphere (0-35k ft)
│   │   │   ├── aero_diesel_ae330.py     # Austro AE330 Thermodynamic Twin
│   │   │   ├── turbocharger.py          # Boost & Compressor Map
│   │   │   ├── thermal_model.py         # Heat Rejection (CHT/EGT/Oil)
│   │   │   └── friction_model.py        # Chen-Flynn FMEP
│   │   ├── ai/                          # AI Diagnostic & Prognostic Models
│   │   │   ├── anomaly_detector.py      # Isolation Forest / OC-SVM
│   │   │   ├── fault_classifier.py      # Multi-Class LightGBM
│   │   │   ├── prognostics_rul.py       # RUL Estimation & Degradation
│   │   │   └── attribution.py           # SHAP & Feature Weights
│   │   ├── decision/                    # Mission Reliability & Safety Logic
│   │   │   ├── health_index.py          # Composite Engine Health Index
│   │   │   ├── flight_envelope.py       # Degraded Power & Ceiling
│   │   │   └── rtb_advisory.py          # Return-To-Base Decision Core
│   │   ├── schemas/                     # Pydantic v2 Request/Response Models
│   │   │   ├── telemetry.py
│   │   │   ├── twin_state.py
│   │   │   ├── diagnostic.py
│   │   │   └── mission.py
│   │   └── services/                    # Background Orchestrators
│   │       ├── twin_service.py          # State Sync Orchestrator
│   │       └── replay_service.py        # Telemetry Replay Engine
│   ├── main.py                          # FastAPI Entrypoint
│   └── requirements.txt                 # Backend Python Dependencies
├── frontend/                            # React 19 + TypeScript + Vite UI
│   ├── public/                          # Static Assets & Icons
│   ├── src/
│   │   ├── assets/                      # Graphic & 3D Assets
│   │   ├── components/                  # Reusable Aerospace UI Components
│   │   │   ├── app/                     # Shell, TopBar, NavRail, Toasts
│   │   │   ├── telemetry/               # Oscilloscope Strips, Gauges
│   │   │   ├── twin3d/                  # Three.js 3D Aero-Piston Engine
│   │   │   └── common/                  # MetricCard, StatusBadge, SectionCard
│   │   ├── pages/                       # 12 Core Operational Views
│   │   │   ├── MissionControlPage.tsx
│   │   │   ├── EngineOverviewPage.tsx
│   │   │   ├── LiveTelemetryPage.tsx
│   │   │   ├── DigitalTwinPage.tsx
│   │   │   ├── HealthMonitoringPage.tsx
│   │   │   ├── FaultDiagnosisPage.tsx
│   │   │   ├── PredictiveMaintenancePage.tsx
│   │   │   ├── ModelPerformancePage.tsx
│   │   │   ├── MissionReliabilityPage.tsx
│   │   │   ├── DataLaboratoryPage.tsx
│   │   │   ├── SpectarAssistantPage.tsx
│   │   │   └── SystemConfigPage.tsx
│   │   ├── context/                     # React Context State Providers
│   │   │   ├── TelemetryContext.tsx
│   │   │   ├── DigitalTwinContext.tsx
│   │   │   └── MissionContext.tsx
│   │   ├── hooks/                       # Custom Real-Time Hooks
│   │   │   ├── useWebSocket.ts
│   │   │   ├── useTelemetry.ts
│   │   │   └── useSpectarVoice.ts
│   │   ├── services/                    # REST API & WebSocket Client
│   │   │   └── api.ts
│   │   ├── styles/                      # Tailwind Design System & Tokens
│   │   │   ├── globals.css
│   │   │   └── design_tokens.ts
│   │   ├── App.tsx                      # Root Application & Router
│   │   └── main.tsx                     # React DOM Entrypoint
│   ├── package.json
│   ├── tsconfig.json
│   └── vite.config.ts
├── models/                              # Serialized Trained Model Weights & Metadata
│   ├── anomaly_detector.joblib
│   ├── fault_classifier.joblib
│   ├── rul_model.joblib
│   └── manifests/
│       ├── anomaly_metadata.json
│       ├── classifier_metadata.json
│       └── rul_metadata.json
├── data/                                # Local Managed Data Directories
│   ├── raw/                             # Pristine Source Datasets
│   ├── processed/                       # Cleaned, Normalized Parquets
│   └── synthetic/                       # Traceable Synthetic Batches
└── tests/                               # Comprehensive Automated Test Suite
    ├── unit/                            # Unit Tests (Physics, Models, Ingestion)
    ├── integration/                     # API & WebSocket Contract Tests
    └── e2e/                             # End-to-End Simulation Replay Tests
```

---

## 3. Technology Dependency Manifest

### Backend Python Dependencies (`requirements.txt`)
```text
fastapi>=0.115.0
uvicorn[standard]>=0.32.0
pydantic>=2.10.0
pydantic-settings>=2.6.0
numpy>=2.1.0
scipy>=1.14.0
pandas>=2.2.0
pyarrow>=18.0.0
duckdb>=1.1.0
scikit-learn>=1.5.0
lightgbm>=4.5.0
joblib>=1.4.0
shap>=0.46.0
websockets>=13.0
aiosqlite>=0.20.0
loguru>=0.7.2
python-dotenv>=1.0.1
pytest>=8.3.0
pytest-asyncio>=0.24.0
httpx>=0.27.0
```

### Frontend Dependencies (`package.json`)
```json
{
  "dependencies": {
    "react": "^19.0.0",
    "react-dom": "^19.0.0",
    "react-router-dom": "^7.0.0",
    "lucide-react": "^0.460.0",
    "clsx": "^2.1.1",
    "tailwind-merge": "^2.5.4",
    "three": "^0.170.0",
    "@react-three/fiber": "^9.0.0",
    "@react-three/drei": "^10.0.0",
    "recharts": "^2.13.0"
  },
  "devDependencies": {
    "@types/react": "^19.0.0",
    "@types/react-dom": "^19.0.0",
    "@types/three": "^0.170.0",
    "@vitejs/plugin-react": "^4.3.4",
    "autoprefixer": "^10.4.20",
    "postcss": "^8.4.49",
    "tailwindcss": "^3.4.15",
    "typescript": "^5.6.3",
    "vite": "^6.0.0"
  }
}
```
