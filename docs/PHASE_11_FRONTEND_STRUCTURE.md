# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Frontend Architecture, Component Organization & Codebase Directory Layout
**Document ID:** `SPEC-DOC-177`  
**Classification:** Frontend Systems Engineering & Architecture  
**Subsystem:** Frontend Ground Control Station (`frontend/src/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Architectural Overview

The SPECTAR Ground Control Station user interface is implemented as a high-performance single-page application built on React 19, TypeScript 5, Vite, and Tailwind CSS. The application adheres to aerospace software design standards for situational awareness, latency management, and evidence-traceable health monitoring.

---

### 2. Component Organization & Directory Layout

```text
frontend/
├── package.json
├── vite.config.ts
├── tailwind.config.js
├── tsconfig.json
├── tests/
│   └── test_frontend_contracts.mjs
└── src/
    ├── main.tsx
    ├── app/
    │   └── App.tsx                      # Root application router & state synchronizer
    ├── layouts/
    │   └── AppLayout.tsx                # Ground station frame (TopBar + NavRail + Viewport)
    ├── components/
    │   ├── app/
    │   │   ├── TopBar.tsx               # Situational header (Engine ID, Clock, Gateway Health)
    │   │   └── NavRail.tsx              # Expandable 10-destination aerospace navigation rail
    │   ├── common/
    │   │   ├── MetricCard.tsx           # Unit-aware telemetry tile with status borders
    │   │   ├── StatusBadge.tsx          # Dual-encoded semantic status indicator
    │   │   ├── LoadingSpinner.tsx       # Latency-bounded progress indicator
    │   │   └── EmptyStateCard.tsx       # Informative fallback card
    │   ├── digital_twin/
    │   │   └── EngineSchematic.tsx      # Interactive 2D vector schematic of Austro AE330
    │   └── ErrorBoundary.tsx            # Graceful crash protection and recovery boundary
    ├── pages/
    │   ├── OverviewPage.tsx             # 1. Executive propulsion dashboard & KPI tiles
    │   ├── LiveMonitoringPage.tsx       # 2. Multi-channel telemetry & Replay controller
    │   ├── DigitalTwinPage.tsx          # 3. MVEM physics state & innovation residuals table
    │   ├── EngineHealthPage.tsx         # 4. Composite EHI gauge & subsystem decomposition
    │   ├── FaultDiagnosisPage.tsx       # 5. Fault hypotheses lifecycle & evidence explorer
    │   ├── PredictiveAnalysisPage.tsx   # 6. Prognostic trend projections & uncertainty bands
    │   ├── MissionReliabilityPage.tsx   # 7. Mission segment timeline, power & fuel margins
    │   ├── HistoricalDataPage.tsx       # 8. Filterable event log, trajectory & dataset catalog
    │   ├── ReportsPage.tsx              # 9. 6-section technical debriefing, Markdown & JSON export
    │   └── SettingsPage.tsx             # 10. EASA TCDS E.200 certified limits & GCS tuning
    ├── services/
    │   └── api.ts                       # Strongly-typed API client with 4.5s timeout protection
    ├── types/
    │   └── api.ts                       # Strict TypeScript interfaces matching backend models
    └── styles/
        ├── designTokens.ts              # Aerospace visual tokens & color palettes
        └── globals.css                  # Tailored dark-space theme & typography rules
```

---

### 3. Reusability and Modularity Principles

1. **Separation of Concerns:** Business logic and data fetching are encapsulated in `apiService`, while rendering is handled by pure, typed functional components.
2. **Error Isolation:** Any component-level failure is intercepted by `ErrorBoundary`, preventing full-application crashes and displaying diagnostic recovery hints.
3. **Dual-Encoded States:** Visual indicators combine color tokens with textual labels and icons to guarantee accessibility under high-stress operational conditions.
