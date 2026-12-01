# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Application Information Architecture & Navigation Model
**Document ID:** `SPEC-DOC-162`  
**Classification:** Frontend Systems Engineering & Information Architecture  
**Subsystem:** Frontend Ground Control Station (`frontend/src/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Navigation Structure & Page Map

The SPECTAR Ground Control Station user interface is organized into 10 dedicated functional pages, accessible via the expandable left-hand `NavRail` and top situational `TopBar`:

```text
SPECTAR Ground Control Station
├── TopBar (Engine ID, Data Mode Pill, Connection Health, Time Sync, Refresh)
├── NavRail (Icon + Tooltip / Expanded Label Navigation)
│   ├── 1. Overview (/overview)
│   ├── 2. Live Telemetry (/live-telemetry)
│   ├── 3. Digital Twin (/digital-twin)
│   ├── 4. Engine Health (/engine-health)
│   ├── 5. Fault Diagnosis (/fault-diagnosis)
│   ├── 6. Predictive Analysis (/predictive-analysis)
│   ├── 7. Mission Reliability (/mission-reliability)
│   ├── 8. Historical Data (/historical-data)
│   ├── 9. Reports & Debrief (/reports)
│   └── 10. System Settings (/settings)
└── Main Stage (Content Viewport with ErrorBoundary and Loading States)
```

---

### 2. Functional Description of Pages

1. **`Overview` (`/overview`):**
   - Executive mission monitoring view.
   - Summarizes active engine ID, operating state, composite Health Index, active alerts, key telemetry readouts (RPM, MAP, CHT, EGT, Oil Press, Fuel Flow), and data freshness.
2. **`Live Monitoring` (`/live-telemetry`):**
   - High-rate telemetry observation dashboard.
   - Dynamic channel tiles with certified redlines, time-series plotting, and Replay Controller (Play, Pause, Step, Seek, Speed Multiplier).
3. **`Digital Twin` (`/digital-twin`):**
   - Interactive structural & thermodynamic model of Austro AE330.
   - Visualizes component state (cylinders 1–4, turbocharger, intercooler, oil circuit, coolant jacket), measured vs expected state vector, and physics innovation residuals ($r_i$).
4. **`Engine Health` (`/engine-health`):**
   - In-depth health index decomposition.
   - Overall EHI score (0–100), individual subsystem scores (Cooling, Lubrication, Fuel, Induction, Mechanical, Instrumentation), degradation velocity ($d(EHI)/dt$), and historical trend curve.
5. **`Fault Diagnosis` (`/fault-diagnosis`):**
   - Multi-source evidence fusion and hypothesis tracking.
   - List of active hypotheses, confidence scoring, evidence explorer (supporting vs conflicting physical residuals and AI classifications), and engineering narrative.
6. **`Predictive Analysis` (`/predictive-analysis`):**
   - Physics-informed prognostic trends.
   - Tracks residual drift, projects EHI forward across remaining mission duration, and displays epistemic vs aleatoric uncertainty intervals.
7. **`Mission Reliability` (`/mission-reliability`):**
   - Mission feasibility and operational risk analysis.
   - Profile segment timeline, power margin surplus/deficit, remaining fuel endurance, active risk contributors, and "What-If" scenario comparisons.
8. **`Historical Data` (`/historical-data`):**
   - Audit trail and flight log explorer.
   - Filterable operational event log, time-range telemetry lookups, and registered dataset browser.
9. **`Reports & Debrief` (`/reports`):**
   - Formal engineering debriefing generator.
   - Generates and previews structured 6-section technical reports with Markdown and JSON exports.
10. **`Settings` (`/settings`):**
    - System configuration and physical parameters.
    - Certified Austro AE330 limits (EASA TCDS E.200), telemetry gateway status, database connection parameters, and UI refresh tuning.

---

### 3. Data Source Mode Indicator

Every page header displays an explicit **Source Mode Pill**:
- `RECORDED_REPLAY`: Historical CSV/Parquet playback (replayed at 1x–10x speed).
- `SYNTHETIC_SIMULATION`: Real-time physics engine numerical ODE generation.
- `LIVE_HARDWARE`: Physical DA42/UAV FADEC CAN-bus gateway (or `HARDWARE_UNAVAILABLE`).
- `OFFLINE`: Backend disconnected or network interrupted.

SPECTAR strictly forbids labeling replay data as live hardware telemetry.
