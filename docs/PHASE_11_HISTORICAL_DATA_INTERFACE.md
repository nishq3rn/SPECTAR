# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Historical Data, Flight Telemetry & Event Explorer Interface
**Document ID:** `SPEC-DOC-170`  
**Classification:** Telemetry Data Management & Flight Log Analysis  
**Subsystem:** Historical Data Module (`frontend/src/pages/HistoricalDataPage.tsx`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Functional Scope

The **Historical Data Page** provides interactive inspection, filtering, and retrieval of past telemetry records, operational events, diagnostic alerts, and registered flight datasets.

### 2. Tabbed Architecture

The interface is structured into three specialized inspection views:
1. **Operational Events Log:**
   - Chronological table of system events, residual breaches, quality anomalies, and diagnostic triggers.
   - Filterable by Severity (`INFO`, `WARNING`, `CRITICAL`), Subsystem (`LUBRICATION`, `COOLING`, `FUEL`, `INDUCTION`), and Time Window.
2. **Telemetry State Trajectory:**
   - Paginated historical snapshots from SQLite WAL persistence (`telemetry_snapshots` table).
   - Columns: Timestamp, Engine ID, Source Mode, Operating RPM, MAP, Coolant Temp, Oil Press, Fuel Flow, Health Index.
3. **Flight Dataset Catalog:**
   - Overview of registered datasets from `GET /api/v1/datasets`.
   - Displays dataset name, domain tier, engine type, records count, sampling frequency, and synthetic/real designation.

### 3. Performance & Pagination Guardrails
To prevent browser memory saturation:
- Maximum records per retrieval request is capped at 100 entries.
- Search and filter queries execute on the backend SQLite database with indexing on `(timestamp, engine_id)`.
