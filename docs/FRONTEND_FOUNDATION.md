# Project SPECTAR — Frontend Architecture & UI Foundation
**Document ID:** `SPEC-DOC-016`  
**Phase:** `Phase 1: Repository Foundation & Core Architecture`  
**Classification:** Frontend Engineering Specification  
**Revision:** `1.0.0`

---

## 1. Architectural Strategy & Design System

The frontend of Project **SPECTAR** is an aerospace-grade, single-page application built on **React 19**, **TypeScript (Strict Mode)**, **Vite**, and **Tailwind CSS**. It is tailored for medium-altitude long-endurance (MALE) UAV ground control station operators, emphasizing telemetry readability, visual hierarchy, low optical fatigue, and zero hardcoded state assumptions.

### Visual Design System ("Midnight Navy"):
- **Deep Space Surfaces:** Primary background in `space-dark` (`#070A13`) with subtle card elevations in `space-surface` (`#0F1626`) and hairline borders (`#1E293B`).
- **Aerospace Blue & Electric Cyan Accents:** Primary telemetry highlights in `accent-cyan` (`#00E5FF`) and interactive controls in `accent-electric` (`#0284C7`).
- **High-Contrast Telemetry Typography:** Monospace typography (`JetBrains Mono`, `ui-monospace`) for numerical readouts, units, and timestamps; crisp sans-serif (`Inter`, system-ui) for labels and headers.
- **Strict Semantic Status Hierarchy:**
  - `Nominal` (`#10B981` / Emerald): Subsystems within normal flight operating parameters.
  - `Advisory` (`#00E5FF` / Cyan): Information-only operational notices or planned phase gates.
  - `Warning` (`#F59E0B` / Amber): Developing fault signatures, elevated temperatures, or transient excursions.
  - `Critical` (`#EF4444` / Crimson): Exceeded certified limits, gateway disconnection, or catastrophic failure risk.

---

## 2. Component Hierarchy & Layout Decomposition

The UI follows a rigid hierarchical layout that guarantees persistent awareness of ground station connectivity:

```text
+---------------------------------------------------------------------------------------+
|  TopBar: Brand + Austro AE330 Badge + Gateway Status + Active Node + UTC Clock       |
+---------------------------------------------------------------------------------------+
| NavRail (64px/240px) | Content Area (Flex-1, Scrollable)                              |
|                      |                                                                |
| ▪ Mission Control   | [MissionControlPage]                                           |
| ▪ Engine Overview   |  - Telemetry Metric Cards (Takeoff Power, RPM, CHT, EGT, Oil)  |
| ▪ Live Telemetry     |  - Subsystem Operational Health Grid (FADEC, CRDI, VGT, Oil)   |
| ▪ Digital Twin 3D    |  - Real Database Engine & Latency Readout                     |
| ▪ Health Monitoring  |  - Ingested Dataset Inventory Overview                         |
| ▪ Fault Diagnosis    |  - Ground Station Gateway Diagnostic Summary                   |
| ▪ Predictive Maint   |                                                                |
| ▪ Model Performance  | [EmptyStateCard (For Planned Pages)]                          |
| ▪ Mission Reliability|  - Gated Module Title & Purpose                                |
| ▪ Data Laboratory    |  - Phase Implementation Milestone                              |
| ▪ Assistant          |  - Explicit Technical Prerequisites List                       |
| ▪ System Config      |                                                                |
+---------------------------------------------------------------------------------------+
|  Footer Status Rail: API: CONNECTED | DB: SQLITE (1.2ms) | TWIN: AE330 | PHASE 1       |
+---------------------------------------------------------------------------------------+
```

---

## 3. Epistemological Integrity & Real Health Polling

In strict accordance with the non-negotiable engineering principles of Project SPECTAR:
1. **Zero Fake Booleans:** The UI never fakes online connectivity with `const isConnected = true`.
2. **Real Polling Gateway:** `App.tsx` establishes a real asynchronous HTTP query to `/api/v1/health`, `/api/v1/system`, and `/api/v1/datasets`.
3. **10-Second Keepalive Probe:** A `setInterval` loop polls `/api/v1/health` every 10 seconds. If the backend server stops, restarts, or crashes, the UI immediately flips into disconnected mode with clear troubleshooting guidance and a "Retry Connection" button.
4. **Resilience & Error Boundaries:** The root application is wrapped in `<ErrorBoundary>` to catch unexpected React render errors and display an emergency flight-computer recovery banner without blanking the screen.

---

## 4. API Client & Interface Contracts

The frontend HTTP client (`frontend/src/services/api.ts`) uses native browser `fetch` with an `AbortController` timeout (5,000 ms), automatic JSON deserialization, and custom `ApiError` instantiation when non-200 HTTP statuses are returned.

### TypeScript Interface Contracts (`frontend/src/types/api.ts`):
All frontend data types strictly mirror the backend Pydantic models:
- `SystemHealthResponse`: Validates database status, twin engine state, and subsystem mappings.
- `SystemInfoResponse`: Validates Austro AE330 certified specifications (132 kW, 3880 RPM).
- `DatasetListResponse`: Validates dataset catalog items, row counts, and sampling frequencies.
- `ApiErrorResponse`: Enforces structured error envelope consumption with category, message, and correlation ID.
