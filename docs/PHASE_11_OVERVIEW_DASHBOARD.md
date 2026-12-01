# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Executive Overview Dashboard Architecture
**Document ID:** `SPEC-DOC-163`  
**Classification:** Frontend Application Engineering  
**Subsystem:** Overview Module (`frontend/src/pages/OverviewPage.tsx`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Functional Purpose

The **Overview Dashboard** is the primary situational awareness screen in SPECTAR. It synthesizes real-time outputs across telemetry, digital twin state, AI anomaly detection, diagnostic evidence fusion, and mission risk into a unified cockpit view.

### 2. Information Structure & Data Sources

1. **Engine Identity & Operational Status Bar:**
   - Target Engine: `Austro Engine AE330` (EASA TCDS E.200)
   - Engine ID: `AE330_UAV_001` (from backend `GET /api/v1/telemetry/latest`)
   - Operating State: `STARTUP` / `IDLE` / `CLIMB` / `CRUISE` / `LOITER`
   - Data Source Mode: `RECORDED_REPLAY` / `SIMULATED` / `OFFLINE`
   - Data Freshness: Formatted timestamp and seconds elapsed since latest packet.

2. **Core Telemetry Gauges (Key Physical Indicators):**
   - **Engine Speed:** RPM (Nominal 2100–2300, Redline 3880 RPM).
   - **Manifold Pressure (MAP):** bar (Atmospheric to 2.5 bar boost).
   - **Coolant Temperature:** °C (Normal 75–90°C, Redline 105°C).
   - **Oil Pressure:** bar (Idle min 1.0 bar, Normal 2.5–6.0 bar).
   - **Oil Temperature:** °C (Normal 80–110°C, Redline 140°C).
   - **Fuel Flow:** L/h (Typical cruise 20–30 L/h).

3. **Composite Engine Health Summary:**
   - **Engine Health Index (EHI):** Gauge 0–100, colored green (>85), yellow (70–84), amber (55–69), or red (<55).
   - **Degradation Velocity:** $d(EHI)/dt$ points/min with direction trend arrow.
   - **Active Diagnostic Hypothesis:** Most probable fault code and description.
   - **AI Anomaly Indicator:** Reconstruction error score vs baseline threshold.

4. **Active Alerts & Mission Risk Capsule:**
   - Latest active alerts from `GET /api/v1/diagnostics/alerts`.
   - Current mission feasibility state (`ASSESSMENT_AVAILABLE`, `ASSESSMENT_WITH_LIMITATIONS`, `ELEVATED_CONCERN`).
   - Quick navigation deep-links to `/fault-diagnosis` or `/mission-reliability`.

### 3. Data Freshness Rules
- **Fresh ($< 3.0\text{ s}$):** Green pulse indicator.
- **Delayed ($3.0 - 10.0\text{ s}$):** Amber warning indicator.
- **Stale ($> 10.0\text{ s}$):** Red outline; gauges grey out slightly to signal unrefreshed data.
- **Offline:** Explicit `NO_TELEMETRY_STREAM` banner.
