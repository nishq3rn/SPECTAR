# PROJECT SPECTAR — SPECIFICATION DOCUMENT
## Document ID: SPEC-DOC-214
### Phase 13: End-to-End System Testing, Engineering Validation & Reliability Verification
#### Title: Final Master System Demonstration Runbook & Engineering Protocol

---

### 1. Demonstration Protocol Overview
This document provides a fully reproducible, step-by-step engineering demonstration script of the complete PROJECT SPECTAR platform.

The demonstration runs live against the actual codebase, FastAPI backend, digital-twin simulator, AI diagnostic engine, and Ground Control Station interface. It does **not** rely on static screenshots or fabricated telemetry.

---

### 2. The 8-Part Master Demonstration Execution Script

```
PART 1: System Overview & Baseline Initialization
PART 2: Telemetry Ingestion & Quality Gating
PART 3: Live & Replay Telemetry Streaming
PART 4: Physics-Based Digital Twin & Vector Schematic
PART 5: AI Health Monitoring, Fault Hypotheses & Evidence Fusion
PART 6: Mission Reliability, Power Margins & Fuel Endurance
PART 7: Voice Assistant & Safety-Interlocked Voice Commands
PART 8: Validation Evidence & Empirical Benchmarking Closure
```

---

### 3. Step-by-Step Operator Demonstration Runbook

#### PART 1: SYSTEM OVERVIEW & BASELINE INITIALIZATION
- **Action:** Open GCS Overview Dashboard (`http://localhost:5173/`).
- **Command / Verification:** Verify `GET /api/v1/system` returns 200 OK with `target_engine: "Austro Engine E4P / AE330"`, `certification_basis: "EASA TCDS E.200 Issue 12"`.
- **Expected UI State:** Overview propulsion cockpit displays active Engine ID `AE330_UAV_001`, Composite Health Index gauge at `100 / 100` (Nominal), and six primary KPI tiles (RPM, MAP, CHT, EGT, Oil Press/Temp, Fuel Burn).

#### PART 2: TELEMETRY INGESTION & QUALITY GATING
- **Action:** Ingest sample telemetry packet via terminal:
  ```bash
  curl -X POST http://localhost:8000/api/v1/telemetry/ingest \
    -H "Content-Type: application/json" \
    -d '{"engine_id": "AE330_UAV_001", "source_mode": "live", "payload": {"rpm": 2100.0, "manifold_pressure_bar": 1.05, "cylinder_head_temp_c": 182.4, "exhaust_gas_temp_c": 718.0, "oil_pressure_bar": 4.2, "oil_temp_c": 84.5, "coolant_temp_c": 86.2, "fuel_flow_lph": 18.4}}'
  ```
- **Expected UI State:** Ingestion returns `{"status": "success", "twin_updated": true}`. Live telemetry tiles update instantaneously ($< 1\text{ ms}$).

#### PART 3: LIVE & REPLAY TELEMETRY STREAMING
- **Action:** Navigate to Live Monitoring (`/live`).
- **Interaction:**
  1. Click **Play** on the Replay Controller.
  2. Increase speed to **$2\times$**, then **$5\times$**.
  3. Observe dynamic multi-rate time-series waveforms for RPM, MAP, and temperatures advancing smoothly at $1.0\text{ Hz}$.
  4. Click **Pause**, then **Step**, then **Stop**.

#### PART 4: PHYSICS-BASED DIGITAL TWIN & VECTOR SCHEMATIC
- **Action:** Navigate to Digital Twin schematic (`/digital-twin`).
- **Observation:**
  1. Inspect the interactive vector schematic: Turbocharger, Intercooler, Common-Rail Rail, Cylinder Head, and Crankshaft highlighted in green.
  2. Inspect the Measured vs. Expected state table:
     - Measured RPM: $2100.0$ vs Expected: $2095.8$ ($r = +4.2$, $z = +0.28\sigma$).
     - Measured MAP: $1.05\text{ bar}$ vs Expected: $1.058\text{ bar}$ ($r = -0.008$, $z = -0.23\sigma$).
     - Measured CHT: $182.4^\circ\text{C}$ vs Expected: $181.3^\circ\text{C}$ ($r = +1.1$, $z = +0.44\sigma$).
  3. All z-scores are bounded within $\pm 1.0\sigma$ nominal green threshold.

#### PART 5: AI HEALTH MONITORING & EVIDENCE FUSION
- **Action:** Navigate to Fault Diagnosis (`/fault-diagnosis`).
- **Observation:**
  1. Under nominal conditions, active hypotheses list displays *"No active fault hypotheses. All subsystems operating within certified nominal bounds."*
  2. Trigger perturbation test: Inject $-0.18\text{ bar}$ MAP deficit.
  3. Observe active hypothesis `TURBOCHARGER_WASTEGATE_LEAK` appear in `SUSPECTED` state.
  4. Click on hypothesis to open **Evidence Explorer**:
     - $+w_1 = +0.42$ for negative MAP innovation.
     - $+w_2 = +0.35$ for elevated EGT.
     - $-w_3 = -0.05$ conflicting for stable engine speed.
  5. Composite EHI shifts to $78.4$ (Advisory / Caution).

#### PART 6: MISSION RELIABILITY & POWER MARGINS
- **Action:** Navigate to Mission Reliability (`/mission`).
- **Observation:**
  1. Select Mission Profile `MALE_UAV_PATROL_01` ($12,000\text{ ft}$ loiter, $6.0\text{ h}$ planned flight).
  2. Inspect 6-stage flight segment timeline: Start $\rightarrow$ Takeoff $\rightarrow$ Climb $\rightarrow$ Loiter $\rightarrow$ Descent $\rightarrow$ Landing.
  3. Verify Power Margin Tile: Displays **$+27.0\text{ kW}$ surplus** at on-station loiter ($108.3\text{ kW}$ available vs $81.3\text{ kW}$ required).
  4. Verify Fuel Reserve Tile: Displays **$5.8\text{ hours}$ usable endurance** with protected $45\text{-minute}$ reserve ($12.0\text{ L}$).

#### PART 7: VOICE ASSISTANT & TWO-PHASE COMMIT INTERLOCK
- **Action:** Click the floating SPECTAR Voice Assistant widget on bottom-right.
- **Verification Queries:**
  1. *Speak / Type:* **"SPECTAR, what is the current RPM?"**
     - *Assistant:* "Engine speed is currently 2100 RPM, operating within normal continuous limits."
  2. *Speak / Type:* **"Compare measured and expected temperature."**
     - *Assistant:* "Cylinder head temp measured 182.4 °C versus expected 181.3 °C (z-score +0.44 sigma)."
  3. *Speak / Type:* **"Open live monitoring."**
     - *Assistant:* "Navigating to live monitoring view." (UI immediately switches route to `/live`).
  4. *Safety Interlock Test:* **"SPECTAR, start replay."**
     - *Assistant:* "Confirm: Do you want to start the telemetry replay session?"
     - *User clicks "Confirm" or responds "Yes":* Replay begins; spoken confirmation provided.

#### PART 8: VALIDATION EVIDENCE & BENCHMARK CLOSURE
- **Action:** Navigate to Reports (`/reports`).
- **Interaction:**
  1. Click **📥 Export .MD** to download formal Markdown debriefing report compliant with `SPEC-DOC-171`.
  2. Click **📥 Export JSON** to download raw operational contract bundle.
  3. Inspect test execution summary: 264/264 automated tests passing in $< 2.0\text{ seconds}$.

---

### 4. Verification Verdict
The 8-part master demonstration runbook proves that all SPECTAR subsystems function as a cohesive, deterministic, and verifiable engineering prototype.
