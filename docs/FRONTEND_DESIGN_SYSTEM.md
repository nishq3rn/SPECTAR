# PROJECT SPECTAR: FRONTEND DESIGN SYSTEM & PAGE BLUEPRINTS

**Document ID:** SPECTAR-DOC-008  
**Phase:** Phase 0 (Problem Understanding, Requirements & System Architecture)  
**Classification:** Human-Machine Interface (HMI) Specification  
**Revision:** 1.0.0  
**Date:** November 2026  

---

## 1. Visual Identity & Design Philosophy

The Project SPECTAR user interface is designed for aerospace ground station operators, flight test engineers, and propulsion reliability specialists. It repudiates decorative "sci-fi AI dashboard" clichés in favor of a **clinical, high-density, precision engineering aesthetic** inspired by the tactile refinement, smooth physics, and fluid motion of macOS interfaces.

### 1.1 Core Aesthetic Tenets
1. **Clinical Precision:** High-contrast, clean typography, standardized units, and strict visual hierarchy.
2. **Restrained Lighting & Depth:** Subtle 1px hairline borders (`rgba(255,255,255,0.08)`), dark matte surfaces, and calibrated drop shadows instead of blinding neon glows.
3. **Fluid Micro-Interactions:** Smooth page transitions and state changes governed by a calibrated spring easing curve:
   $$\text{cubic-bezier}(0.16, 1.0, 0.3, 1.0)$$
4. **Epistemic Clarity:** Visual markers clearly separate measured facts (ice-white) from physics models (cyan), simulated data (amber badge), and statistical AI inferences (electric blue).

---

## 2. Color System & Styling Tokens

```
+----------------------------------------------------------------------------------------------------+
|                                    COLOR PALETTE TOKENS                                            |
+---------------------+-------------+----------------------------------------------------------------+
| Token Name          | Hex Code    | Operational Role                                               |
+---------------------+-------------+----------------------------------------------------------------+
| `bg-space-dark`     | `#060B14`   | Foundational application canvas background                     |
| `bg-surface-base`   | `#0C1425`   | Primary component cards, navigation rails, top bar             |
| `bg-surface-elevated`| `#111D35`  | Elevated modals, hover states, active telemetry cards          |
| `border-hairline`   | `#1B2A4A`   | 1px structural dividing lines (with 8% white alpha blend)      |
| `text-ice-primary`  | `#F0F6FC`   | High-contrast numerical readouts, titles, primary data         |
| `text-ice-muted`    | `#8B9BB4`   | Secondary labels, engineering units, axis markers              |
| `accent-electric`   | `#1E6BFF`   | AI predictions, active selections, focus rings, primary actions|
| `accent-cyan`       | `#00D2FF`   | Physics digital twin expectations, model baselines             |
| `status-nominal`    | `#00E676`   | Healthy state, within nominal physics variance                 |
| `status-advisory`   | `#00D2FF`   | Advisory notice, minor residual drift                          |
| `status-caution`    | `#FFB800`   | Caution state, persistent z-score exceedance                   |
| `status-critical`   | `#FF3344`   | Critical alarm, impending failure, RTB mandated                |
+---------------------+-------------+----------------------------------------------------------------+
```

### 2.2 Typography Hierarchy
- **Primary Data & Telemetry Font:** `JetBrains Mono`, `ui-monospace` (Monospaced numeric tabular lining, zero number jitter).
- **Interface & Prose Font:** `Inter`, `-apple-system`, `BlinkMacSystemFont` (Crisp legibility at 11px to 14px sizes).
- **Type Scale:**
  - `Display / Large Metric:` 28px / 32px (Bold, Tabular Numbers)
  - `Section Header:` 16px / 20px (Semi-bold, Letter-spacing +0.02em)
  - `Card Title:` 13px / 16px (Medium, Uppercase, Tracking +0.05em, text-ice-muted)
  - `Body / Telemetry Value:` 12px / 16px (Regular)
  - `Micro Label / Units:` 10px / 12px (Mono, text-ice-muted)

---

## 3. Global Application Layout

```mermaid
graph TD
    subgraph SPECTAR GCS Application Shell
        TOP["Persistent TopBar (UAV Status, Health Index, Flight Phase, UTC, Link Quality)"]
        NAV["Collapsible Left Nav Rail (12 Page Icons with Tooltips)"]
        MAIN["Central Viewport (Fluid View Transitions)"]
        REPLAY["Docked Bottom Replay Controller (Play, Pause, Step, Timeline, Fault Injector)"]
    end

    TOP --> MAIN
    NAV --> MAIN
    MAIN --> REPLAY
```

---

## 4. Comprehensive Blueprints for the 12 Planned Pages

### Page 1: Mission Control (`/mission-control`)
- **Purpose:** Primary executive overview for the flight director. Aggregates UAV operational status, composite engine health, active flight phase, altitude profile, and immediate RTB recommendations.
- **Key Components:**
  - *Mission Status Hero Banner:* Active UAV call-sign, flight duration, remaining fuel endurance, waypoint progress.
  - *Composite Health Dial:* 0–100% radial gauge combining ML anomaly score, persistence, and thermal margins.
  - *RTB Advisory Card:* Dynamic operational alert level (`NOMINAL`, `ADVISORY`, `CAUTION`, `CRITICAL_RTB`) with clear plain-language flight directives.
  - *Flight Level & Power Map:* Current altitude vs degraded ceiling trajectory.
- **Backend Dependencies:** `GET /api/v1/mission/reliability`, `WS /ws/telemetry`.

---

### Page 2: Engine Overview (`/engine-overview`)
- **Purpose:** Detailed mechanical systems status of the Austro Engine E4P (AE330).
- **Key Components:**
  - *Subsystem Health Matrix:* Grouped status cards for Induction & Turbocharger, High-Pressure Common Rail, Cylinder Heads, Lubrication Circuit, and Reduction Gearbox.
  - *Thermal & Pressure Cross-Section:* Real-time CHT 1–4 and EGT 1–4 bar charts with balance disparity metrics ($\Delta T_{\max} = \max(\text{CHT}) - \min(\text{CHT})$).
  - *Operating Envelope Gauges:* RPM vs Manifold Pressure (MAP) operating point plotted on the certified EASA continuous power envelope.
- **Backend Dependencies:** `GET /api/v1/twin/state`, `WS /ws/telemetry`.

---

### Page 3: Live Telemetry (`/live-telemetry`)
- **Purpose:** High-density, real-time multi-channel oscilloscope strips for engineering telemetry analysis.
- **Key Components:**
  - *Multi-Channel Strip Canvas:* 8 synchronized scrolling timeseries charts (RPM, MAP, CHT 1-4, EGT 1-4, OilP, OilT, FuelFlow, Vibration).
  - *Physics Model Overlay:* Measured telemetry (solid ice-white line) overlaid directly against deterministic physics expectations (dashed cyan line) with $\pm 2\sigma$ confidence bands (faint cyan fill).
  - *Channel Selector & Zoom Controls:* 30s, 60s, 300s window scrubbing with peak-hold cursor.
- **Backend Dependencies:** `WS /ws/telemetry`, `CircularRingBuffer`.

---

### Page 4: Digital Twin (`/digital-twin`)
- **Purpose:** Interactive 3D physical representation of the aero-diesel engine.
- **Key Components:**
  - *Three.js 3D Engine Canvas:* Full rotatable/zoomable 3D representation of the Austro E4P block, cylinder bank, turbocharger, and intake manifold.
  - *Thermal Heatmap Shader:* Meshes dynamically colored according to instantaneous CHT and OilT temperatures.
  - *Localized Fault Markers:* 3D pulsing markers highlighting the exact mechanical locus of developing faults (e.g., Cylinder 3 injector nozzle).
  - *2D SVG Fallback Schematic:* Clean vector schematic for low-power or headless workstations.
- **Backend Dependencies:** `GET /api/v1/twin/state`, `WS /ws/telemetry`.

---

### Page 5: Health Monitoring (`/health-monitoring`)
- **Purpose:** Tracks long-term sensor residuals, z-score deviations, and persistence counters.
- **Key Components:**
  - *Residual Vector Radar:* Multi-axis polar plot showing directional residual push across all 14 monitored sensors.
  - *Z-Score Persistence Table:* Live table ranking all sensors by current z-score, rolling variance ratio, and continuous exceedance duration ($t_{\text{persist}}$).
  - *Transient Indicator Pill:* Visual flag indicating whether current deviations are masked by throttle transients or represent steady-state degradation.
- **Backend Dependencies:** `GET /api/v1/twin/state`, `GET /api/v1/twin/residuals`.

---

### Page 6: Fault Diagnosis (`/fault-diagnosis`)
- **Purpose:** Explainable AI diagnostics mapping residual signatures to validated failure modes.
- **Key Components:**
  - *Fault Hypothesis Ranking:* Probability distribution across validated categories (`INJECTOR_COKING`, `COMPRESSION_LOSS`, `COOLING_DEGRADATION`, `OIL_LOSS`, `NORMAL`).
  - *Feature Attribution Waterfall:* Top 5 sensor residuals contributing to the current classification score (SHAP values with positive/negative attribution).
  - *Signature Vector Match:* Operator comparison tool showing measured residual vector vs pre-calibrated fault signature matrix.
- **Backend Dependencies:** `GET /api/v1/diagnostics/analysis`.

---

### Page 7: Predictive Maintenance (`/predictive-maintenance`)
- **Purpose:** Prognostics, degradation progression modeling, and Remaining Useful Life (RUL) estimation.
- **Key Components:**
  - *RUL Projection Curve:* Degradation trajectory projected forward in flight hours with upper/lower $90\%$ confidence bounds.
  - *Time-to-Critical-Redline:* Estimated time until CHT or Oil Pressure breaches EASA certified maximums.
  - *Maintenance Action Recommender:* Traceable maintenance guidance (e.g., *"Schedule ultrasonic cleaning of Injector 3 prior to next 24-hr sortie"*).
- **Backend Dependencies:** `GET /api/v1/diagnostics/analysis`.

---

### Page 8: Model Performance (`/model-performance`)
- **Purpose:** Offline and online validation metrics for the AI diagnostic and physics models.
- **Key Components:**
  - *Confusion Matrix & ROC-AUC Curves:* Historical classification accuracy across test datasets (LiU-ICE, EngineFaultDB, NGAFID).
  - *Physics Model Error Metrics:* Mean Absolute Percentage Error (MAPE) and RMSE for CHT, EGT, and MAP across flight altitudes.
  - *Model Version Manifest:* Active checkpoint hashes, training dataset provenance, and parameter seeds.
- **Backend Dependencies:** `GET /api/v1/system/info`.

---

### Page 9: Mission Reliability (`/mission-reliability`)
- **Purpose:** Operational risk evaluator coupling engine health with flight plans and emergency divert reachability.
- **Key Components:**
  - *What-If Mission Planner:* Slider-based flight plan evaluator (allows operator to test: *"Can we climb to FL260 for 4 hours with current Cylinder 3 coking?"*).
  - *Degraded Flight Envelope:* Power availability curves showing maximum altitude and terrain clearance margins.
  - *Divert Airfield Reachability Map:* Glider range circle based on current altitude and ALFA UAV glide polar data.
- **Backend Dependencies:** `GET /api/v1/mission/reliability`, `POST /api/v1/mission/evaluate_plan`.

---

### Page 10: Data Laboratory (`/data-laboratory`)
- **Purpose:** Raw dataset inspection, provenance exploration, and feature correlation tools.
- **Key Components:**
  - *Dataset Catalog Explorer:* Browse NGAFID, LiU-ICE, EngineFaultDB, and Marine Diesel datasets with file counts, channel lists, and sampling rates.
  - *Correlation Heatmap Matrix:* Pairwise cross-correlations between sensor channels across normal and fault runs.
  - *Synthetic vs Real Comparison:* Statistical distribution overlay (Kolmogorov-Smirnov plots) validating synthetic data realism against real flight logs.
- **Backend Dependencies:** `GET /api/v1/datasets`.

---

### Page 11: SPECTAR Voice Assistant (`/assistant`)
- **Purpose:** Voice and natural language interface for hands-free flight engineer queries.
- **Key Components:**
  - *Voice Visualizer / Waveform:* Ambient pulsing cyan/electric-blue waveform reacting to speech input.
  - *Interactive Chat Transcript:* Timeline of natural language queries and structured telemetry responses.
  - *Push-to-Talk Button:* Manual microphone trigger with keyboard shortcut (`Spacebar` hold) fallback.
  - *Telemetry Quick Actions:* Fast action chips (e.g., *"Report CHT Residuals"*, *"Check Oil Pressure"*, *"Evaluate RTB Status"*).
- **Backend Dependencies:** `POST /api/v1/assistant/query`.

---

### Page 12: System Configuration (`/system-config`)
- **Purpose:** System settings, telemetry stream configuration, and hardware connection parameters.
- **Key Components:**
  - *Engine Configuration Editor:* Switch between Austro E4P baseline and Rotax 914 F reference models.
  - *WebSocket & Polling Tuning:* Adjust telemetry tick rate (1 Hz to 10 Hz), buffer depths, and audio alerts.
  - *Diagnostic Threshold Calibration:* Tune anomaly sensitivity ($\tau_{\text{threshold}}$), persistence windows, and false alarm damping.
- **Backend Dependencies:** `GET /api/v1/system/info`.
