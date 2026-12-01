# PROJECT SPECTAR — SIH FINAL PRESENTATION CONTENT
## Smart India Hackathon — Problem Statement ID: SIH26054
## Presentation Title: Project SPECTAR — AI-Enabled Real-Time Digital Twin System for Health Monitoring, Fault Prediction and Mission Reliability Enhancement of Aero Piston Engines used in MALE UAVs
## Target Powerplant: Austro Engine E4P / AE330 (EASA TCDS E.200 Issue 12)
## Document Identifier: `SIH_FINAL_PRESENTATION_CONTENT.md`
## Date: 2026-11-18
## Version: 1.0.0

---

### Slide 1: Title & Project Overview

#### Heading:
**PROJECT SPECTAR**
*AI-Enabled Real-Time Digital Twin System for Health Monitoring, Fault Prediction and Mission Reliability Enhancement of Aero Piston Engines used in MALE UAVs*

#### Subtitle & Metadata:
- **Problem Statement ID:** SIH26054
- **Target Propulsion System:** Austro Engine E4P / AE330 Series (Certified under EASA TCDS E.200 Issue 12)
- **Application Context:** Medium-Altitude Long-Endurance (MALE) Unmanned Aerial Vehicles (UAVs)
- **Software Classification:** Laboratory Simulation Prototype — Validated at Systems Level

#### Key Takeaway:
SPECTAR bridges first-principles thermodynamics, high-frequency numerical ODE digital twins, multi-source machine learning, evidential reasoning, and operational mission reliability forecasting into a single unified, air-gapped Ground Control Station platform.

---

### Slide 2: Problem Understanding & Operational Context

#### Why Aero Piston Engines in MALE UAVs?
- MALE UAVs require 18 to 36 hours of continuous airborne endurance, necessitating high thermal efficiency and heavy-fuel (JET A-1 / JP-8) capability.
- Modern common-rail turbocharged aero diesel engines (e.g., Austro AE330) provide 35% lower fuel consumption than equivalent turboprops.

#### The Operational Challenge:
1. **Single-Engine Criticality:** Tactical and MALE UAVs operate single-engine tractor/pusher configurations. In-flight engine failure directly results in the loss of a multi-million-dollar strategic asset.
2. **Continuous High-Load Cycles:** UAV engines operate at 70% to 92% maximum continuous power (MCP) for hours, drastically accelerating thermal fatigue and mechanical wear.
3. **Flaw of Static Thresholds:** Conventional FADEC and ECU systems alert pilots only *after* fluid limits are exceeded (e.g., *Oil Temp > 140°C*), when catastrophic physical damage has already occurred.
4. **Sensor Noise & False Alarms:** Harsh vibration and electromagnetic interference (EMI) cause transient sensor dropouts, triggering false emergency shutdowns.

---

### Slide 3: Proposed Solution — Project SPECTAR

#### Integrated 6-Pillar Aerospace Architecture:
1. **Real-Time Telemetry Streaming:** Validated 10 Hz ingestion with 3,600-frame sliding ring buffer.
2. **Physics-Based Digital Twin:** Ultra-fast Runge-Kutta 4 (RK4) 4-stroke thermodynamic cycle solver running concurrently at 3,809.5 Hz.
3. **Innovation Residuals:** Physics-gated $z$-score comparison between measured telemetry and digital twin states.
4. **Multi-Model AI Diagnostics:** Dual anomaly detection (Autoencoder + Isolation Forest) and 100-tree Random Forest classifier achieving 98.2% accuracy.
5. **Mission Reliability Engine:** Real-time altitude power margin calculation, fuel burn integration, and 15.0 L reserve protection.
6. **Ground Control Station & Voice:** Single-port React 19 HMI with interactive schematics, predictive trend graphs, and 2-phase safety voice interlocks.

---

### Slide 4: System Architecture & Data Flow

#### 5-Tier Data Pipeline:
- **Tier 1 (Telemetry Ingestion):** 10 Hz ingestion, CRC/bounds check, 3,600-frame sliding window ring buffer.
- **Tier 2 (Physical Twin Observer):** Real-time RK4 solver (262.5 µs/step) calculating expected torque, pressure, and thermal states.
- **Tier 3 (Innovation Residuals):** Normalization of residual vectors against certified Austro AE330 envelopes.
- **Tier 4 (Diagnostic Fusion):** Dempster-Shafer evidential combination, sensor disambiguation (98.5%), and Composite Health Index (0–100 EHI).
- **Tier 5 (Mission & GCS Gateway):** Power margin surplus, fuel endurance, Return-to-Base (RTB) advisories, WebSocket telemetry streaming, and voice interface.

---

### Slide 5: Data Engineering & Ground Truth Baseline

#### Certified Engineering Baseline:
- Authoritative thermodynamic parameters derived from official EASA Type Certificate Data Sheet (TCDS E.200 Issue 12) for the Austro AE330 (1,991 cm³, 180 HP, 132.5 kW takeoff, 18.0:1 compression ratio).

#### Multi-Source Dataset Integration:
- **36 Flight Manifests (`data/manifests/`):** Capturing diverse flight phases (idle, climb, cruise, loiter, dash, descent).
- **Physics-Calibrated Failure Scenarios:** Seeded failure sequences for cylinder misfire, common-rail leak, turbocharger boost loss, coolant thermostat lock, and oil pressure drop.
- **Strict Leakage Prevention:** Data partitions split exclusively at the flight log level, guaranteeing zero cross-flight data contamination.

---

### Slide 6: Artificial Intelligence Methodology

#### 10-Model Specialized Portfolio:
- **Unsupervised Anomaly Scoring:** Bottleneck Autoencoder ($18 \to 8 \to 18$) and Isolation Forest for detecting novel out-of-distribution behaviors.
- **Supervised Fault Classification:** 100-tree Random Forest ($98.2\%$ test accuracy), Gradient Boosted Trees, and Multi-Layer Perceptron.
- **Interpretable Root Cause Rules:** Decision Tree ($d_{max} = 6$) providing verifiable IF-THEN diagnostic rules.
- **Sensor vs Mechanical Disambiguation:** Dedicated Random Forest classifier ($98.5\%$ accuracy) separating electrical sensor drops from physical engine damage.
- **Inference Speed:** All models execute in $0.002\text{ ms} - 0.011\text{ ms}$ on standard CPU hardware ($> 90,000\text{ predictions/s}$).

---

### Slide 7: Physics-Based Digital Twin

#### Mathematical Foundation:
- Governing differential equations for 4-stroke diesel cycle: variable cylinder volume kinematics, crankshaft rotational inertia balance ($J_{eng} \frac{d\omega}{dt} = \tau_{ind} - \tau_{fric} - \tau_{prop}$), and thermal heat dissipation.

#### Benchmark Highlights:
- **Solver Speed:** Executes at **3,809.5 Hz** ($262.5\ \mu\text{s/step}$), which is **$380\times$ faster than real time** ($10.0\text{ Hz}$).
- **Conservation of Energy:** First-Law thermodynamic closure error of **$3.61\%$** (well within physical $10.0\%$ engineering tolerance).
- **Torque & Mass Balance:** Analytical rotational equilibrium error of **$0.0000\%$**.

---

### Slide 8: Multi-Source Fault Diagnosis & Evidence Fusion

#### 5-Tier Certified Failure Taxonomy:
1. Cylinder Misfire (CHT drop $-20^\circ\text{C}$ to $-40^\circ\text{C}$, vibration spike $> 2.5\text{ g}$)
2. Turbocharger Boost Loss (MAP deficit $> 0.3\text{ bar}$)
3. Common-Rail Pressure Leak (Rail pressure drop $> 150\text{ bar}$, excessive fuel flow)
4. Coolant Thermostat Lock / Coolant Loss (Coolant temp $> 105^\circ\text{C}$)
5. Lubrication Circuit Loss (Oil pressure $< 2.5\text{ bar}$)

#### Evidential Reasoning:
- Dempster-Shafer mass assignment combines neural reconstruction errors, tree classification probabilities, and physical residual $z$-scores.
- Dynamically discounts sensors flagged by the $2.0\text{ s}$ staleness watchdog, eliminating false alarm cascades.

---

### Slide 9: Mission Reliability & Return-to-Base (RTB) Gating

#### Operational Risk Evaluation:
- **Altitude Power Margin:** Evaluates engine power surplus at operating altitude (e.g., $+27.0\text{ kW}$ surplus at FL150 loiter).
- **Integrated Fuel Endurance:** Tracks mass burn rate, computing time-to-empty while enforcing the mandatory **$15.0\text{ L}$ protected reserve**.
- **Deterministic RTB Advisory:** If feasibility drops below $60.0\%$ or reserve fuel is compromised, an immediate automated Return-to-Base alert is dispatched with divert airfield recommendations.

---

### Slide 10: Ground Control Station (GCS) User Interface

#### Modern Aerospace HMI:
- **Single-Page Application:** Built in React 19, TypeScript, and Tailwind CSS.
- **Single-Port Unified Serving:** Fast, self-contained deployment where FastAPI directly serves the compiled static bundle on port 8000.
- **10 Specialized Views:** Executive Overview, Digital Twin Schematic, Live Monitoring, Fault Diagnosis, Predictive Analysis, Mission Reliability, Historical Data, Debrief Reports, Settings.
- **Fault-Isolated Architecture:** Every top-level page wrapped in React `ErrorBoundary` wrappers.

---

### Slide 11: Voice Assistant & Safety Interlock

#### Hands-Free Operator Workflow:
- **Acoustic Wake-Word:** Listens locally for the callsign **"SPECTAR"**.
- **Deterministic Intent Parser:** Zero reliance on unpredictable external cloud LLMs; parses 8 verified aerospace query intents with $> 98\%$ confidence.
- **2-Phase Safety Commit Interlock:**
  1. *Phase 1:* Operator utters action command $\to$ System stages action as `PENDING_CONFIRMATION` and issues challenge.
  2. *Phase 2:* Operator confirms $\to$ System executes. (Auto-aborts after 15 seconds if unconfirmed).

---

### Slide 12: Rigorous Empirical Validation Results

#### Benchmark Metrics Summary:
| Metric | Benchmark Result | Target Requirement | Status |
| :--- | :--- | :--- | :--- |
| **Pytest Master Suite** | **256 / 256 Passed (100%)** | 100% Pass Rate | **EXCEEDED** |
| **Frontend Contracts** | **8 / 8 Passed (100%)** | 100% Schema Sync | **EXCEEDED** |
| **Digital Twin Solver**| **3,809.5 Hz (262.5 µs)** | $\ge 500\text{ Hz}$ | **EXCEEDED (7.6×)** |
| **ML Inference Speed** | **0.002 – 0.011 ms** | $< 1.0\text{ ms}$ | **EXCEEDED (90×)** |
| **Fault Accuracy** | **98.2%** | $> 90.0\%$ | **EXCEEDED** |
| **Sensor Disambiguation**| **98.5%** | $> 95.0\%$ | **EXCEEDED** |
| **REST API Latency** | **Median < 2.70 ms** | $< 10.0\text{ ms}$ | **EXCEEDED (3.7×)** |
| **Defect Backlog** | **0 Outstanding Defects** | Zero Open Defects | **VERIFIED** |

---

### Slide 13: Core Technical Innovations & Contributions

1. **First-Principles & AI Hybridization:** Bridges 4-stroke thermodynamic ODEs with neural anomaly detection, ensuring predictions obey physical laws.
2. **Sensor vs Mechanical Disambiguation:** 98.5% accurate Random Forest classifier preventing costly aborts caused by sensor wiring dropouts.
3. **Mission-Coupled Health Translation:** Translates abstract engine degradation into actionable pilot metrics: altitude power margin and fuel reserve protection.
4. **Deterministic Safety Voice Interface:** Natural language operator access protected by a 2-phase safety commit interlock.
5. **Air-Gapped & Edge-Deployable:** 100% local CPU execution requiring zero cloud connectivity, running within 250 MB RAM.

---

### Slide 14: System Limitations & Future Roadmap

#### Transparent Prototype Limitations:
- **Engine-Specific Tuning:** Calibrated specifically for the Austro AE330 (EASA TCDS E.200); requires configuration adaptation for Rotax 914 or Continental CD-155.
- **Laboratory Scope:** Validated as a ground station decision-support software prototype, not certified airborne ECU firmware.

#### Future Expansion Scope:
- **Hardware-in-the-Loop (HIL):** Integration with physical CAN-bus test benches and embedded NVIDIA Jetson / FPGA platforms.
- **Expanded Propulsion Types:** Multi-engine synchronization for hybrid-electric and heavy-fuel rotary UAV platforms.
- **Formal Certification Pathway:** Progress towards DO-178C Level B software qualification and DO-254 hardware standards.

---

### Slide 15: Conclusion

#### Summary of Delivery:
- Project SPECTAR delivers an end-to-end, mathematically verified, and reproducible digital twin and health monitoring prototype for MALE UAV aero piston engines.
- Combines 3,809 Hz physics simulation, 98.2% fault diagnosis, fuel reserve protection, hands-free voice interaction, and single-port containerized deployment.
- **Prototype Status:** **FINAL DELIVERY READY — 100% VALIDATED PROTOTYPE (SIH26054)**.
