# Deliverable 2: Research Contribution and Novelty Report

**Project:** SPECTAR — Aero-Piston UAV Propulsion Digital Twin & Fault Diagnosis Framework  
**Author:** Nishant Prajapati (`nishantprajapati875@gmail.com`)  
**Institution:** Department of Computer Science and Engineering (AI/ML), Lovely Professional University, Punjab, India  

---

## 1. Strict Architectural Boundary Audit (What Is Live vs. Offline vs. Research Extension)

Before evaluating research originality, strict codebase inspection prevents misattributing offline packages or sibling workspace repositories to SPECTAR's online runtime:

| Layer / Component | Execution Status | Exact Location & Ground-Truth Behavior |
|---|---|---|
| **FastAPI / WebSocket / SQLite Runtime + React 19 GCS** | **Implemented Online** | `backend/app/main.py`, `telemetry/streaming/flight_orchestrator.py`, `frontend/` — Runs `ExpectedBehaviourModel` algebraic expectations, 3-frame threshold persistence (`NORMAL -> SUSPECT -> CONFIRMED`), factorized EHI, provisional mission margins, optional advisory `IsolationForest` inference, and wake-word `'Friday'` voice gating across 17 SQLite tables. |
| **`DigitalTwinCore` Coupled RK4 Thermal/Rotational ODEs** | **Implemented Standalone Offline** | `physics/digital_twin/twin_core.py`, `physics/thermodynamics/thermal_model.py`, `physics/dynamics/` — Not wired inside the live WebSocket playback tick. Uncalibrated against `digital_twin/simulation/` (`ExpectedBehaviourModel` assumes 5.20 bar oil vs. 1.66 bar in plant `LubricationModel`). |
| **`DecisionFusionEngine` (DS / Bayesian / Consensus)** | **Implemented Standalone Offline** | `diagnostics/fusion/fusion_engine.py`, `fusion_strategies.py` — Tested standalone (`pytest`) and benchmarked in `exp2`, not invoked inside live flight telemetry ticks. |
| **Legacy Model Artifacts & Parquets** | **Audit-Flagged (Do Not Reuse Uncleaned)** | `data/model_ready/fault_diagnosis_model_ready.parquet` contains 46 `*_gt` leaked columns (52 auditor flags) and 24.62% (`3,299 / 13,400`) pre-onset label contamination; `anomaly_detection_model_ready.parquet` has `233/267` NaN columns pooled across domains. |
| **Sibling External Archives (`rq-4-dragonfly-main`, `AeroTwin-UAV-main`)** | **Excluded Reference / Legacy Artifacts** | `rq-4-dragonfly-main` (Apache-2.0 Rust/React DroneCAN UKF+CUSUM monitor) is third-party open-source prior art, **not** SPECTAR code. `AeroTwin-UAV-main` is an earlier frontend prototype matching legacy offline CSV exports. |
| **3-Node Masked Thermal EKF, Leak-Free HGB+Isotonic & Cross-Dataset Validation** | **Formulated & Benchmarked in Study** | `research_paper/experiments/exp1_*.py`, `exp2_*.py`, `exp3_*.py` — Newly developed and rigorously validated across AE330 dynamic simulation, 600 real FAA/UND NGAFID piston flights, and real LiU-ICE hardware (`FTP-75 -> WLTP`). |

---

## 2. Defensible Original Research Contributions vs. Routine Integration

### Genuine Scientific Contributions Verified in This Study
1. **Availability-Gated 3-Node Closed-Loop Thermal EKF with Huber Innovation Damping for Heterogeneous Airframes (`Exp 1`):**
   - Replaces static algebraic MVEM surrogates—which suffer **79.96%–100.00%** nominal FAR during climb/descent thermal capacitance lags—with a continuous-discrete 3-node EKF (`[T_cht, T_cool, T_oil]`) guarded by Joseph covariance preservation, $|\nu/\sqrt{S}|$ Huber gain damping ($\gamma=1.8$) preventing fault energy absorption into the state estimate, and explicit $(H_t, R_t)$ matrix masking for sparse aircraft lacking `MAP` and `Coolant`.
   - Achieves **0.00%** nominal thermal FAR across 35 flights with $\pm 6\%$ observer plant-model mismatch, raising all-fault ROC-AUC to **0.9350** (PR-AUC **0.9447**) in `FULL` mode and **0.8791** (PR-AUC **0.9054**) without coolant/MAP probes, detecting `COOLANT_LEAK` 25.8 s earlier than EASA TCDS redlines (**21.45 s** vs. **47.28 s**) at **99.1 µs/step** (10.09 kHz CPU throughput).
2. **Tri-State Provenance Firewall Blocking Cross-Domain Contamination & Missingness Collapse (`Exp 3`):**
   - Enforces structural non-collapse between `CALIBRATED_AE330`, `PROVISIONAL_GA_REF`, and `QUARANTINED/UNAVAILABLE`, keeping jet-turbine `C-MAPSS FD001` proxies (`MAE 13.09 cycles`) strictly quarantined offline while recovering Isolation Forest ROC-AUC on `AERO_PISTON_TESTBED` from **0.5821** (214 NaN-padded columns) to **0.7294** (**0.7460 PR-AUC**).
3. **Physics-Conditioned Dispersion & Volumetric-Efficiency Invariance Validated Across Real Fleets and Hardware (`Exp 3`):**
   - Demonstrates on **600 real FAA/UND NGAFID GA piston flights** that operating-point thermal residuals and cylinder dispersion raise maintenance fault ROC-AUC over static POH redlines (**0.5412**) and raw statistics (**0.7131**) up to **0.7378 ± 0.0315** (`LogisticRegression`) and **0.7012** (`RandomForest`), while out-of-fold Isotonic calibration slashes HGB ECE from **0.0982** to **0.0385**.
   - Proves zero-shot drive-cycle transfer on real **LiU-ICE** hardware (`FTP-75` unboosted $\rightarrow$ `WLTP` boosted): dimensionless speed-density volumetric efficiency (`0.603` vs. `0.610`) stays invariant across cycles, yielding **0.7807** (`4 mm`) and **0.8608** (`6 mm`) zero-shot physical intake-leak ROC-AUC where raw Isolation Forest collapses (**0.2391–0.2868**).
4. **Leak-Free Causal Evaluation, Out-of-Fold Calibration, Conflict Fusion Characterization & Honest Negative Bounds (`Exp 2`):**
   - Quantifies why flight-level label propagation falsely flags **78.76%** of pre-onset healthy intervals (`43.01%` fault-flight frames), validates monotonic feature ablation gains (**0.6885 -> 0.7918 Macro-F1**; OOF Isotonic **ECE 0.1138 -> 0.0281**), demonstrates DS conflict dampening (**K = 0.6973** suppresses conflicting fault belief to **0.1560**), and exposes an honest negative result where unseen sensor-channel transfer collapses (**0.2905–0.4555 AUC**).

### What Must NOT Be Claimed as Novelty (Routine Engineering Integration)
- FastAPI REST/WebSocket streaming, SQLite persistence, React 19 UI panels, ReportLab PDF export, and calling standard `scikit-learn` algorithms (`IsolationForest`, `RandomForest`, `HistGradientBoostingClassifier`, `IsotonicRegression`) are software engineering integration—not standalone algorithmic inventions.
- Standard steady-state engine equations (Heywood MVEM speed-density, Millington–Hartles friction) and classical Dempster–Shafer / Murphy / Yager fusion formulas are established prior art; novelty lies in their *domain-firewalled, missingness-masked control-loop combination* and *empirically verified sparse/cross-cycle error characterization*.

---

## 3. Scholarly Research Gap Comparison

| Reference | Propulsion Target | Dynamic Thermal Observer | Missingness / Sparse Fleet Resilience | Leak-Free Group CV & Calibration | Real Hardware / Fleet Validation |
|---|---|---|---|---|---|
| **RQ-4 Dragonfly** (Open-Source) | AE330 Diesel UAV | Joint UKF + 10 Health Params | No (`DroneCAN` assumes full probe suite) | Heuristic thresholds; no calibrated probability | Simulated DroneCAN traces |
| **Yang & Desell** (*Zenodo / AAAI 2022*) | GA Avgas Piston (`NGAFID`) | None (pure data-driven CNN-Transformer) | Homogeneous GA piston schema | Group CV by flight; uncalibrated softmax | Yes (`NGAFID` real fleet) |
| **Jung et al.** (*arXiv:2408.13269*, `LiU-ICE`) | Auto SI/ICE Air-Path | Differential MVEM + structural parity | Dyno lab air-path only; no CHT/Oil | Residual hypothesis tests (`FTP-75/WLTP`) | Yes (`LiU-ICE` testbed) |
| **Shen et al.** (*Processes 2024; IEEE TR 2024*) | Piston Aero Testbench | None (vibration signal statistics) | High-rate vibration sensors required | MMD / generative imbalance transfer | Yes (Engine-I/II rig vibration) |
| **Hang 2020 / Zhou 2025** (*ICIEA / PHM-Xi'an*) | Aero Fuel Valve & Pump | AMESim / hydraulic pressure ODEs | Component test rig only | Parametric residual validation | Bench test data |
| **SPECTAR (This Study)** | **AE330 UAV + NGAFID GA + LiU-ICE** | **3-Node Masked Thermal EKF + ODE Audit** | **Explicit `CALIBRATED / PROVISIONAL / UNAVAILABLE` Masking + Cross-Cov** | **Strict Zero-`*_gt` GroupKFold + OOF Isotonic ECE + DS Conflict** | **600 NGAFID Flights + LiU-ICE Zero-Shot Leak + AE330 Dynamic Sim** |

---

## 4. Evidence Mapping Matrix & Remaining Scientific Uncertainties

- **All Claims Mapped to Evidence:**
  - *First-Law closure discrepancy (`6.80%` Takeoff vs. `11.94%` Cruise/Climb)* $\rightarrow$ `research_paper/results/exp1_observer_and_physics.json` (`first_law_audit`).
  - *Thermal EKF FAR `0.00%` vs. Algebraic `79.96%–100.0%` & Sparse AUC `0.8791`* $\rightarrow$ `exp1_observer_and_physics.json` (`observer_comparison`).
  - *5-Step Ablation (`0.6885 -> 0.7918`), Calibration (`ECE 0.1138 -> 0.0281`), Unseen-Channel collapse (`0.2905–0.4555`), DS Conflict (`K=0.6973`)* $\rightarrow$ `exp2_leakfree_ae330_ml.json`.
  - *NGAFID (`0.5412 -> 0.7378`), LiU-ICE Intake Leak (`0.7807–0.8608`), Anomaly Audit (`0.5821 -> 0.7294`), Quarantined C-MAPSS (`MAE 13.09`)* $\rightarrow$ `exp3_real_ngafid_and_liuice.json`.
  - *Software Integrity (`272/272 passed in 3.45 s`)* $\rightarrow$ executed `pytest -q`.
- **Remaining Uncertainties:**
  1. True physical Austro E4P/AE330 flight telemetry remains unavailable on disk; AE330 numbers rely on ODE forward simulation with injected $\pm 6\%$ mismatch.
  2. Live runtime orchestrator (`flight_orchestrator.py`) still runs legacy algebraic baselines and omits multi-frame clearing hysteresis until the EKF observer is promoted into production.
  3. Subtle low-magnitude boost sensor faults (`5–15%`) and early thermostat-compensated radiator fouling require parameter-tracking state estimation beyond residual magnitude thresholding.
