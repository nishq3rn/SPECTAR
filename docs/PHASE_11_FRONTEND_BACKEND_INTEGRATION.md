# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Frontend-Backend Integration Layer Architecture
**Document ID:** `SPEC-DOC-172`  
**Classification:** Software Architecture & API Integration  
**Subsystem:** API Services (`frontend/src/services/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Centralized Service Layer Design

In compliance with clean architecture rules, raw `fetch()` calls are never scattered across UI components. All communication with the FastAPI backend flows through the centralized, strongly-typed `apiService` (`frontend/src/services/api.ts`).

### 2. Supported Domain Modules

The API service aggregates 6 domain-specific interfaces:
1. **`system`:** `getHealth()`, `getSystemInfo()`, `getDatasets()`.
2. **`telemetry`:** `getLatest()`, `getStatus()`, `getSensors()`, `getHistory()`, `getEvents()`, `ingest()`.
3. **`replay`:** `start()`, `pause()`, `resume()`, `stop()`, `step()`, `setSpeed()`, `getStatus()`.
4. **`diagnostics`:** `getLatest()`, `evaluate()`, `getHypotheses()`, `getAlerts()`, `getHealthHistory()`, `getEvidence()`.
5. **`mission`:** `getProfiles()`, `getProfile()`, `assess()`, `getLatest()`, `getRiskContributors()`, `analyzeFuel()`, `computePowerMargin()`, `compareScenarios()`.
6. **`reports`:** `getMissionReport()`.

### 3. Error Envelope & State Handling

Every UI view handles 6 distinct asynchronous states:
- `LOADING`: Displays monospaced spinner and skeleton card layout.
- `LOADED`: Displays verified backend values.
- `EMPTY`: Renders semantic empty state message with actionable instructions.
- `ERROR`: Extracts `ApiErrorDetail` from FastAPI envelope, indicating error category, request ID, and whether the error is recoverable.
- `STALE`: Telemetry timestamp older than 10 seconds signals delayed connection.
- `UNAVAILABLE`: Explicitly rendered when airframe specs or sensors are unconfigured (never defaulting to 0).
