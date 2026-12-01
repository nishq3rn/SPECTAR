# PROJECT SPECTAR

**AI-Enabled Real-Time Digital Twin System for Health Monitoring, Fault Prediction, and Mission Reliability Enhancement of Aero-Piston Engines used in MALE UAVs.**

[![Validation Tests](https://img.shields.io/badge/pytest-256%20passed-emerald)](pytest.ini)
[![Frontend Contracts](https://img.shields.io/badge/contracts-8%2F8%20passed-cyan)](frontend/tests/test_frontend_contracts.mjs)
[![Digital Twin Solver](https://img.shields.io/badge/ODE%20Solver-3%2C809.5%20Hz-blue)](physics/)
[![Fault Accuracy](https://img.shields.io/badge/Fault%20Accuracy-98.2%25-green)](ml/)
[![Sensor Disambiguation](https://img.shields.io/badge/Disambiguation-98.5%25-brightgreen)](diagnostics/)
[![Target Engine](https://img.shields.io/badge/Target%20Engine-Austro%20AE330%20(EASA.E.200)-amber)](configs/reference_engine.yaml)
[![Status](https://img.shields.io/badge/Status-Phase%2014%20Complete%20%7C%20Delivery%20Ready-green)](docs/PHASE_14_FINAL_DELIVERY_REPORT.md)

---

## 1. Project Title
**PROJECT SPECTAR:** AI-Enabled Real-Time Digital Twin System for Health Monitoring, Fault Prediction, and Mission Reliability Enhancement of Aero Piston Engines used in MALE UAVs.

---

## 2. Project Overview
Project **SPECTAR** is an aerospace engineering software platform designed to monitor, simulate, diagnose, and forecast the health and mission reliability of aero-piston propulsion systems on Medium-Altitude Long-Endurance (MALE) Unmanned Aerial Vehicles (UAVs). Focusing on the Austro Engine E4P / AE330 certified under EASA TCDS E.200 Issue 12, SPECTAR combines first-principles thermodynamics, Runge-Kutta 4 numerical differential equation solvers, multi-model machine learning, Dempster-Shafer evidential reasoning, and operational Return-to-Base (RTB) decision support into a single, unified, air-gapped Ground Control Station platform.

---

## 3. Official SIH Problem Statement
- **Problem Statement ID:** `SIH26054`
- **Theme:** Robotics and Drones / Smart Automation
- **Title:** *AI-Enabled Real-Time Digital Twin System for Health Monitoring, Fault Prediction and Mission Reliability Enhancement of Aero Piston Engines used in MALE UAVs.*

---

## 4. Problem Being Addressed
MALE UAVs conduct persistent 18 to 36-hour intelligence, surveillance, reconnaissance, and patrol missions. Modern aero diesel engines offer superior fuel efficiency but face unique operational challenges:
1. **Single-Point Failure Risk:** Tactical MALE UAVs typically utilize a single tractor or pusher powerplant; an uncontained in-flight mechanical failure directly causes loss of the airframe.
2. **High Continuous Load Cycles:** UAV engines operate at 70% to 92% maximum continuous power for hours, accelerating thermal and mechanical degradation.
3. **Flaw of Static Threshold Alarms:** Conventional ECU data loggers alert operators only *after* hard limits are exceeded (e.g., *Oil Temperature > 140°C*), when irreversible damage has already begun.
4. **Sensor Dropout Vulnerability:** Harsh vibration and electromagnetic interference (EMI) cause transient sensor dropouts and noise that conventional systems misinterpret as catastrophic engine emergencies.

---

## 5. Proposed Solution
Project SPECTAR introduces a **physics-gated, multi-source digital twin system**:
- A real-time **Runge-Kutta 4 (RK4) digital twin** runs concurrently with incoming telemetry, computing expected thermodynamic states at 3,809.5 Hz ($380\times$ faster than real-time).
- Normalized **innovation residuals** expose subtle physical deviations hours before threshold exceedance.
- A **10-model machine learning portfolio** classifies emerging faults across 5 certified failure modes ($98.2\%$ accuracy) while automatically disambiguating electrical sensor noise from true mechanical damage ($98.5\%$ accuracy).
- A **mission reliability engine** evaluates altitude power margins and protects mandatory landing fuel reserves ($15.0\text{ L}$).
- A **single-port Ground Control Station (GCS)** provides interactive schematics, predictive prognostics, and a safe hands-free voice assistant with a 2-phase safety commit interlock.

---

## 6. System Architecture

```mermaid
graph TD
    subgraph Ingestion["Telemetry & Ingestion Layer"]
        A["Austro AE330 Sensors<br/>(10 Hz Telemetry Feed)"] --> B["Lock-Free Circular Ring Buffer<br/>(3,600 frames, 1 hr history)"]
        B --> C["Sensor Quality Gate &<br/>Staleness Watchdog (2.0s)"]
    end

    subgraph Physics_Twin["Physics-Based Digital Twin"]
        C --> D["4-Stroke Diesel ODE Solver<br/>(RK4 Integrator @ 3,809.5 Hz)"]
        D --> E["Calculated Physical State<br/>(Torque, P-V-T, Burn Rate)"]
        C & E --> F["Innovation Residuals<br/>(Normalized z-scores)"]
    end

    subgraph Diagnostic_Fusion["AI Diagnostics & Evidential Fusion"]
        C & F --> G["Unsupervised Anomaly Detectors<br/>(Autoencoder + Isolation Forest)"]
        G --> H["Supervised Diagnostic Ensembles<br/>(Random Forest, GBDT, MLP)"]
        H --> I["Dempster-Shafer Evidential Fusion &<br/>Sensor Disambiguation (98.5%)"]
        I --> J["Composite Health Index (0-100 EHI)<br/>6 Subsystem Scores"]
    end

    subgraph Mission_HMI["Mission Strategy & GCS Gateway"]
        J & C --> K["Power Margin & Fuel Burn Integrator"]
        K --> L["Return-to-Base (RTB) Advisor<br/>& 15L Fuel Reserve Protector"]
        L & J --> M["FastAPI Unified Gateway (Port 8000)<br/>REST v1 + WebSockets"]
        M --> N["React 19 GCS Single-Page GUI<br/>(Tailwind, TypeScript)"]
        O["Voice Assistant (SPECTAR Wake-Word)<br/>2-Phase Safety Commit Interlock"] --> M
    end
```

For complete architectural details, see [docs/SYSTEM_ARCHITECTURE.md](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/docs/SYSTEM_ARCHITECTURE.md).

---

## 7. Main Capabilities
1. **High-Speed Physics Simulation:** RK4 solver executes at 3,809.5 Hz ($262.5\ \mu\text{s/step}$), verified against First-Law thermodynamics ($3.61\%$ closure error).
2. **Sub-Millisecond AI Diagnostics:** 10 validated model artifacts executing in $0.002 - 0.011\text{ ms}$ on local CPU.
3. **Sensor Disambiguation:** Random Forest disambiguator distinguishing electrical harness faults from mechanical failures with $98.5\%$ accuracy.
4. **Mission Gating & Reserve Protection:** Instantaneous calculation of altitude power margins ($+27.0\text{ kW}$ surplus at loiter) and automated Return-to-Base advisories.
5. **Hands-Free Safe Voice Assistant:** Wake-word `SPECTAR` detection with a 2-phase confirmation interlock preventing accidental state modifications.
6. **Air-Gapped & Single-Port Serving:** Operates completely offline; FastAPI serves the compiled React GCS bundle directly on port 8000.

---

## 8. Technology Stack
- **Backend & Physics:** Python 3.11 – 3.14, FastAPI 0.115+, Uvicorn 0.32+, Pydantic v2, NumPy 2.0+, SciPy 1.14+.
- **Machine Learning:** Scikit-Learn 1.5+, Joblib 1.4+, Pandas 2.2+.
- **Operational Database:** Embedded SQLite 3 with Write-Ahead Logging (`aiosqlite`).
- **Frontend GCS:** React 19, TypeScript 5.6, Tailwind CSS 3.4, Vite 6.0, Lucide Icons.
- **Containerization & Tooling:** Docker multi-stage builds, Docker Compose v2, Pytest 8.3.

---

## 9. Dataset Strategy & Provenance
- **Certified Baseline:** Derived from official EASA TCDS E.200 Issue 12 for the Austro Engine E4P / AE330 (1,991 cm³, 180 HP, 132.5 kW takeoff, 18.0:1 compression ratio).
- **Flight Manifest Registry (`data/manifests/`):** 36 flight logs capturing diverse flight regimes (idle, takeoff, FL150 loiter, dash, descent).
- **Physics Failure Injections (`data/synthetic/`):** Calibrated failure trajectories for cylinder misfire, turbocharger boost loss, common-rail leaks, thermostat failure, and oil pressure drops.
- **Leakage Prevention:** Partitions split exclusively at the flight log level, guaranteeing zero cross-flight data contamination.

---

## 10. AI Methodology & Validated Models
SPECTAR implements 10 specialized model artifacts in `artifacts/models/validated/`:
1. `SPECTAR_ANOMALY_AUTOENCODER_V1.0.joblib` (411 KB) — Unsupervised neural reconstruction anomaly detector.
2. `SPECTAR_ANOMALY_ISOLATION_FOREST_V1.0.joblib` (1.70 MB) — Non-parametric outlier isolator.
3. `SPECTAR_ANOMALY_STAT_BASELINE_V1.0.joblib` (33 KB) — Dynamic Mahalanobis baseline model.
4. `SPECTAR_FAULT_DECISION_TREE_V1.0.joblib` (13 KB) — Interpretable diagnostic rule tree ($d=6$).
5. `SPECTAR_FAULT_GRADIENT_BOOST_V1.0.joblib` (984 KB) — Gradient boosted classifier.
6. `SPECTAR_FAULT_LOGISTIC_REG_V1.0.joblib` (23 KB) — Fast linear classification baseline.
7. `SPECTAR_FAULT_MLP_NEURAL_V1.0.joblib` (321 KB) — Deep multi-layer perceptron.
8. `SPECTAR_FAULT_RANDOM_FOREST_V1.0.joblib` (1.47 MB) — Primary 100-tree diagnostic ensemble ($98.2\%$).
9. `SPECTAR_RUL_GBM_REGRESSOR_V1.0.joblib` (323 KB) — Piecewise Remaining Useful Life regressor.
10. `SPECTAR_SENSOR_DISAMBIGUATION_RF_V1.0.joblib` (404 KB) — Sensor dropout disambiguator ($98.5\%$).

---

## 11. Digital Twin Methodology
The digital twin integrates the continuous non-linear differential equations of the 4-stroke common-rail diesel cycle:
- **Kinematics & P-V-T Thermodynamics:** Instantaneous cylinder volume, pressure, and gas temperature.
- **Rotational Dynamics:** Solves crankshaft rotational moment of inertia: $J_{eng} \frac{d\omega}{dt} = \tau_{ind} - \tau_{fric} - \tau_{prop}$.
- **Numerical Performance:** Fixed-step Runge-Kutta 4 (RK4) solver executing at 3,809.5 Hz with $0.0000\%$ torque error and $3.61\%$ thermodynamic First-Law energy closure error.

---

## 12. Telemetry Architecture
- **Sampling Frequency:** Ingestion and digital twin tracking at $10.0\text{ Hz}$.
- **Ring Buffer Depth:** 3,600 slots holding 1 hour of history at 1.0 Hz or 6 minutes at 10.0 Hz.
- **Staleness Watchdog:** Flags channels exceeding $\tau_{stale} = 2.0\text{ s}$ as `STALE`, automatically reweighting diagnostic fusion.

---

## 13. Mission Reliability Methodology
- **Altitude Power Margin:** Evaluates engine power surplus relative to altitude air density and segment cruise demands (e.g., $+27.0\text{ kW}$ surplus during FL150 loiter).
- **Fuel Reserve Protection:** Integrates mass flow rate against usable fuel, strictly enforcing the mandatory $15.0\text{ L}$ reserve envelope.
- **Automated RTB Gating:** If feasibility drops below $60.0\%$ or reserve fuel is compromised, an immediate automated Return-to-Base advisory is dispatched.

---

## 14. Voice Assistant Capabilities
- **Local Wake-Word Detection:** Listens locally for the callsign **"SPECTAR"**.
- **Deterministic Intent Classifier:** Evaluates 8 verified aerospace query intents with $> 98\%$ confidence without external LLMs.
- **2-Phase Safety Interlock:** State-modifying actions stage a challenge and execute only upon explicit verbal confirmation (`CONFIRM`), preventing accidental actuation.

---

## 15. Installation Instructions

```bash
# 1. Clone repository
git clone <repository_url>
cd "aero piston fault prediction"

# 2. Copy environment configuration
cp .env.example .env

# 3. Install Python dependencies
pip install -r backend/requirements.txt

# 4. Install and compile Frontend GCS
cd frontend
npm install
npm run build
cd ..
```

---

## 16. Configuration (`.env`)
Configure application bindings in `.env` (derived from `.env.example`):
```ini
SPECTAR_ENV=development
SPECTAR_DEBUG=true
SPECTAR_API_HOST=127.0.0.1
SPECTAR_API_PORT=8000
SPECTAR_TARGET_ENGINE=AUSTRO_E4P_AE330
SPECTAR_TARGET_ENGINE_CERT=EASA.E.200 Issue 12
SPECTAR_SQLITE_PATH=./data/spectar.db
SPECTAR_LOG_DIR=./logs
SPECTAR_LOG_LEVEL=INFO
SPECTAR_TELEMETRY_TICK_RATE_HZ=10.0
```

---

## 17. Startup Instructions

### Mode A: Unified Single-Port Production (Recommended)
```bash
python3 scripts/start_spectar.py
```
- Ground Control Station: `http://127.0.0.1:8000/`
- Health Probe: `http://127.0.0.1:8000/health`
- OpenAPI Swagger: `http://127.0.0.1:8000/docs`

### Mode B: Dual-Process Development (Hot-Reload)
```bash
./scripts/start_spectar.sh --dev
```
- Backend API: `http://127.0.0.1:8000`
- Frontend Vite Client: `http://127.0.0.1:5173`

### Mode C: Docker Containerized Launch
```bash
docker compose up --build
```

---

## 18. Testing Instructions

Execute the automated test suites:
```bash
# 1. Pre-Flight System Integrity Audit
python3 scripts/validate_environment.py

# 2. Python Master Regression Suite (256 Tests)
python3 -m pytest tests/ -q

# 3. Frontend Schema Contract Tests (8 Contracts)
node frontend/tests/test_frontend_contracts.mjs

# 4. Master Single-Command Validation Pipeline (Pytest + Contracts + Benchmarks)
python3 scripts/run_master_validation.py
```

---

## 19. Demo Instructions
Follow the 10-step SIH demonstration runbook detailed in [docs/SIH_FINAL_DEMONSTRATION_PLAN.md](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/docs/SIH_FINAL_DEMONSTRATION_PLAN.md):
1. Launch platform via `python3 scripts/start_spectar.py` and open `http://127.0.0.1:8000/`.
2. Select `MALE UAV 6h Border Patrol` from Historical Data and start replay.
3. Inspect 10 Hz streaming waveforms in Live Monitoring.
4. Open Digital Twin to view 3,809 Hz ODE estimates and innovation residuals.
5. Inject cylinder misfire and observe unsupervised Autoencoder detection.
6. Open Fault Diagnosis to inspect Dempster-Shafer confirmation ($88.5\%$) and evidence traces.
7. Review sensor disambiguation confirmation ($98.5\%$).
8. Check Mission Reliability for power margin surplus ($+27.0\text{ kW}$) and fuel reserve status.
9. Ask voice questions (*"SPECTAR, what is the current RPM?"*, *"SPECTAR, what is the engine health?"*).
10. Export debrief report to Markdown or print PDF.

---

## 20. Known Limitations
1. **Calibrated Propulsion Baseline:** Tuned specifically for the Austro AE330 (EASA TCDS E.200); requires parameter adjustment for other engines (e.g., Rotax 914, Continental CD-155).
2. **Laboratory Prototype Boundary:** Validated as an advanced ground station decision-support software prototype. No airborne flight-control authority or DO-178C Level A/B certification is claimed.
3. **Microphone Browser Context:** Hands-free voice interface requires browser audio permissions or secure context (localhost/HTTPS); text query fallback is provided.

---

## 21. Future Scope
- **Hardware-in-the-Loop (HIL):** Integration with physical CAN-bus test benches and embedded NVIDIA Jetson / FPGA platforms.
- **Multi-Engine & Hybrid Support:** Architecture expansion for twin-engine and hybrid-electric UAVs.
- **Formal Certification Pathway:** Progress towards DO-178C Level B software qualification and DO-254 hardware standards.

---

## 22. Team Contribution & Attribution
- **SIH Team Identity:** Team Project SPECTAR (SIH26054)
- **Engineering Contributions:**
  - *Thermodynamic Modeling & Digital Twin:* 4-stroke ODE formulation, RK4 numerical integrator, torque balance.
  - *Machine Learning & Diagnostic Fusion:* Neural Autoencoder, Random Forest ensembles, Dempster-Shafer belief fusion, sensor disambiguation.
  - *Mission Reliability & Decision Support:* Altitude power margin evaluation, fuel reserve protection, RTB advisory logic.
  - *Ground Control Station HMI & Voice:* React 19 single-port frontend, Tailwind dark-mode design system, wake-word detector, 2-phase safety commit interlock.
  - *DevOps & Containerization:* Multi-stage Dockerfile, Docker Compose, automated pre-flight integrity validators, master regression suites.

---

## Master Specification Document Index (`docs/`)

All 226 formal specification documents are indexed in `docs/`:
- **System Architecture:** [docs/SYSTEM_ARCHITECTURE.md](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/docs/SYSTEM_ARCHITECTURE.md)
- **API Documentation:** [docs/API_DOCUMENTATION.md](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/docs/API_DOCUMENTATION.md)
- **Operator User Manual:** [docs/USER_MANUAL.md](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/docs/USER_MANUAL.md)
- **Developer Guide:** [docs/DEVELOPER_GUIDE.md](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/docs/DEVELOPER_GUIDE.md)
- **Final Technical Report:** [docs/FINAL_TECHNICAL_REPORT.md](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/docs/FINAL_TECHNICAL_REPORT.md)
- **SIH Presentation Deck:** [docs/SIH_FINAL_PRESENTATION_CONTENT.md](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/docs/SIH_FINAL_PRESENTATION_CONTENT.md)
- **SIH Demonstration Runbook:** [docs/SIH_FINAL_DEMONSTRATION_PLAN.md](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/docs/SIH_FINAL_DEMONSTRATION_PLAN.md)
- **Phase 14 Final Delivery Report (`SPEC-DOC-226`):** [docs/PHASE_14_FINAL_DELIVERY_REPORT.md](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/docs/PHASE_14_FINAL_DELIVERY_REPORT.md)
# SPECTAR
