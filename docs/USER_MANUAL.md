# PROJECT SPECTAR — OPERATOR USER MANUAL
## Document Identifier: `USER_MANUAL.md`
## Title: Ground Control Station (GCS) Operational User Manual
## System: AI-Enabled Real-Time Digital Twin System for Health Monitoring, Fault Prediction and Mission Reliability of Aero-Piston Engines in MALE UAVs
## Target Powerplant: Austro Engine E4P / AE330 (EASA TCDS E.200 Issue 12)
## Version: 1.0.0
## Date: 2026-11-18

---

### Welcome to PROJECT SPECTAR

PROJECT SPECTAR is an advanced Ground Control Station (GCS) flight operations and propulsion health monitoring software. It provides MALE UAV flight crews, mission commanders, and maintenance engineers with real-time digital twin state estimation, AI-driven fault prediction, and mission feasibility decision support for the Austro Engine AE330 common-rail turbo diesel engine.

---

### Chapter 1: Starting the Platform

#### 1.1 Local Launch
1. Open a terminal in the project directory:
   ```bash
   cd "aero piston fault prediction"
   ```
2. Launch the unified platform:
   ```bash
   python3 scripts/start_spectar.py
   ```
   *(Or run `./scripts/start_spectar.sh`)*
3. The terminal displays the service confirmation:
   ```
   >>> SPECTAR Ground Control Station: http://127.0.0.1:8000/
   >>> SPECTAR Health Status Check:    http://127.0.0.1:8000/health
   ```
4. Open your web browser (Chrome, Edge, Firefox, or Safari) and navigate to:
   ```
   http://127.0.0.1:8000/
   ```

---

### Chapter 2: Navigation & Dashboard Overview

The GCS navigation rail on the left gives access to 9 operational views:

1. **Executive Propulsion Overview:** High-level dashboard displaying Composite Health Index (EHI), engine speed, manifold pressure, active alerts, and quick subsystem status.
2. **Digital Twin Schematic:** Interactive architectural view of the Austro AE330 showing real-time physical estimates vs sensor observations.
3. **Live Telemetry & Replay:** 10 Hz streaming charts, sensor dropout indicators, ring buffer metrics, and flight replay controls.
4. **Fault Diagnosis & Fusion:** Active fault hypotheses, Dempster-Shafer belief scores, and root-cause evidence traces.
5. **Predictive Trends & Prognostics:** 60-minute health projection curves with uncertainty envelopes (±1σ).
6. **Mission Reliability:** Flight segment power margins, fuel burn rate, usable fuel endurance, and Return-to-Base (RTB) advisories.
7. **Historical Telemetry Explorer:** Archived flight manifests, telemetry ring buffer events, and audit logs.
8. **Mission Debrief Reports:** Formatted 6-section debriefing documents exportable to Markdown, JSON, or printable PDF.
9. **Settings & Calibrations:** Engine configuration constants, telemetry tick rates, and watchdog thresholds.

---

### Chapter 3: Operating Flight Replay & Selecting Datasets

To evaluate past flight logs or test simulated failure injection scenarios:
1. Navigate to **Live Monitoring** or **Historical Data**.
2. Click **Dataset Catalog** to view registered flight records (e.g., `MALE UAV Normal Loiter`, `Cylinder Misfire Injection`, `Common-Rail Leak`).
3. Click **Start Replay**.
4. Adjust playback speed using the multiplier buttons (`0.5x`, `1.0x`, `2.0x`, `5.0x`).
5. Notice the **Telemetry Mode** badge in the header switches to amber (`REPLAY`), confirming the current data source.

---

### Chapter 4: Interpreting Digital Twin & Physical Residuals

1. Navigate to **Digital Twin** in the navigation rail.
2. The interactive schematic highlights 5 key engine assemblies:
   - **Air Induction & Turbocharger:** Manifold Pressure (MAP), Intercooler Air Temp.
   - **High-Pressure Common Rail:** Rail Fuel Pressure (1,450 – 1,800 bar), Injector Timing.
   - **Combustion Chamber & Reciprocating Assembly:** Indicated Torque, Cylinder Head Temp (CHT).
   - **Thermal & Coolant Circuit:** Coolant Temp, Radiator Flow Rate.
   - **Lubrication System:** Oil Pressure, Oil Sump Temp.
3. Click any component to reveal its measured vs expected values:
   - **Green (Nominal):** Residual within certified $\pm 1.5\sigma$ tolerance.
   - **Yellow (Advisory):** Residual between $1.5\sigma$ and $2.5\sigma$.
   - **Red (Alert):** Residual exceeds $2.5\sigma$ (physical anomaly detected).

---

### Chapter 5: Understanding Fault Diagnosis & Evidence Fusion

When a physical residual deviates:
1. Navigate to **Fault Diagnosis**.
2. The **Active Hypotheses** panel lists potential engine faults ranked by Dempster-Shafer confirmation probability:
   - *Example:* `FAULT_MISFIRE_CYL4` — Probability: $88.5\%$, Status: `ACTIVE`.
3. Click the hypothesis to inspect the **Evidence Trace**:
   - Lists contributing sensors (e.g., *Cylinder Head Temperature drop: $-24^\circ\text{C}$*, *Vibration RMS elevation: $+1.4\text{ g}$*).
   - Verifies whether the issue is a physical mechanical fault or an electrical sensor dropout (disambiguation accuracy: $98.5\%$).

---

### Chapter 6: Evaluating Mission Reliability & Return-to-Base

1. Navigate to **Mission Reliability**.
2. Select the active mission profile from the dropdown (e.g., *MALE UAV 6h Border Patrol*).
3. Review the four critical flight decision metrics:
   - **Feasibility Score:** Overall percentage feasibility ($0–100\%$).
   - **Power Margin Surplus:** Extra power available above segment cruise demand (e.g., $+27.0\text{ kW}$).
   - **Fuel Endurance:** Projected flight hours remaining at current burn rate.
   - **Mandatory Reserve:** Confirms whether the certified $15.0\text{ L}$ landing reserve remains protected.
4. **Operational Advisory States:**
   - `GO`: Nominal conditions; continue mission as planned.
   - `ADVISORY`: Minor component degradation; monitor fuel burn rate.
   - `CAUTION`: Reduced power margin; restrict high-speed dash mode.
   - `RTB / DIVERT`: Significant degradation; initiate immediate Return-to-Base.

---

### Chapter 7: Interacting with the Voice Assistant

SPECTAR includes a hands-free voice assistant designed for busy UAV flight operators.

1. Click the floating microphone button in the bottom right corner (or press the hotkey).
2. Say the wake word: **"SPECTAR"** followed by your query.
3. **Verified Voice Queries:**
   - *"SPECTAR, what is the current RPM?"*
   - *"SPECTAR, what is the current engine health?"*
   - *"SPECTAR, why did the system raise this warning?"*
   - *"SPECTAR, compare measured and expected temperature."*
   - *"SPECTAR, what are the main mission-risk contributors?"*
   - *"SPECTAR, are any sensors unavailable?"*
   - *"SPECTAR, open live monitoring."*
4. **Safety Interlock (2-Phase Commit):**
   If you request an action that modifies state (e.g., acknowledging an alert or changing mission profiles), SPECTAR will respond:
   *"Command staged. Please confirm to execute."*
   Respond with *"Confirm"* to execute, or allow the 15-second timeout to cancel.

---

### Chapter 8: Generating Debrief Reports

1. Navigate to **Reports** in the navigation rail.
2. Select the completed mission profile.
3. Inspect the rendered 6-section formal debrief document:
   - Section 1: Executive Summary & Health Scores
   - Section 2: Sensor Ingestion Quality & Dropouts
   - Section 3: Digital Twin Residuals & Innovation
   - Section 4: Flight Segment Power Margins
   - Section 5: Fuel Endurance & Reserve Protection
   - Section 6: Operational Risk Contributors & Recommendations
4. Click **Export .MD** to download a Markdown file, **Export JSON** for machine-readable telemetry data, or **Print Report** to generate a clean PDF debrief.

---

### Chapter 9: Troubleshooting & FAQ

| Symptom | Probable Cause | Action |
| :--- | :--- | :--- |
| **"Telemetry Stale" warning** | Telemetry stream paused or disconnected | Check serial/CAN interface or restart flight replay |
| **Microphone not listening** | Browser microphone permissions blocked | Ensure site is on `localhost`, `127.0.0.1`, or secure HTTPS |
| **Database disconnected** | File lock or SQLite write contention | Run `python3 scripts/restore_database.py` to restore latest backup |
| **Health Index shows Degraded** | Active fault hypothesis or sensor dropout | Open Fault Diagnosis to inspect root-cause evidence trace |
