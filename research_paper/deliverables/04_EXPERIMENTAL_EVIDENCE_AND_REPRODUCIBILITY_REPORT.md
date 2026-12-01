# Deliverable 4: Experimental Evidence and Reproducibility Report

**Project:** SPECTAR — Aero-Piston UAV Propulsion Digital Twin & Fault Diagnosis  
**Author:** Nishant Prajapati (`nishantprajapati875@gmail.com`)  
**Institution:** Department of Computer Science and Engineering (AI/ML), Lovely Professional University, Punjab, India  

---

## 1. Environment, Software Versions, and Verified Hardware State

All benchmarks executed locally on the unmodified repository with isolation under `research_paper/`:
- **Platform:** macOS (Apple Silicon `arm64`, `/Library/Frameworks/Python.framework/Versions/3.14/bin/python3` — Python 3.14)
- **Installed Core Packages:** `numpy`, `pandas`, `scipy`, `scikit-learn`, `pyarrow`, `reportlab`, `fastapi`, `PyYAML`, `joblib`
- **Absent Packages / Compilers (Explicitly Disclosed):** No TeX compiler (`pdflatex`, `xelatex`, `tectonic`) on host; no `matplotlib`, `xgboost`, or `torch` installed. All LaTeX sources (`main.tex` + `references.bib` + 7 column-width vector PDF figures) are compiler-ready for Overleaf/TeX Live, while the dense 10-page `SPECTAR_IEEE_Paper_Preview.pdf` / `SPECTAR_IEEE_Research_Paper.pdf` are rendered deterministically via ReportLab (`sips` 1800 px figure conversion) and visually inspected across all 10 pages (`p01`–`p10`).
- **Automated Codebase Regression Suite:** Verified directly against the unmodified repository after all paper experiments and script updates:
  ```bash
  python3 -m pytest -q
  # Result: 272 passed, 4 warnings in 3.45s
  ```
- **SQLite Schema & Single-Step Component CPU Latency (`Darwin arm64`):**
  - `data/spectar.db`: `4,300,800` bytes (`4.30 MB`), 17 SQLite WAL tables (`PRAGMA journal_mode=WAL; synchronous=NORMAL;`), 180-frame circular memory buffer, monotonic `time.perf_counter()` clock, `45 ms` (`~22.2 Hz`) WebSocket throttle cap.
  - Component single-step benchmarks: `DecisionFusionEngine.fuse_all_targets`: `2.85 us` (`350,411 Hz`); `ExpectedBehaviourModel`: `3.63 us` (`275,595 Hz`); `HistGradientBoosting` (58 features): `25.59 us` (`39,078 Hz`); `3-Node Thermal EKF` (5 Heun sub-steps): `99.10 us` (`10,091 Hz`); `Cal. Alg MVEM` (Deg-2): `485.33 us` (`2,060 Hz`); `DigitalTwinCore` (RK4): `1,095.22 us` (`913 Hz`); `FlightStreamOrchestrator.step()` full tick: `1,832.84 us` (`545.6 Hz`).
  - Cross-module structural divergence at Cruise reference (`T_cht=168.3 C`, `Q_fuel=264.14 kW`, `P_b=72.30 kW`): `ThermalNetworkModel` injects `47.55 kW` combustion flux vs `68.60 kW` jacket conduction into `C_cht=45.0 kJ/K` (`-0.468 K/s`), whereas `digital_twin/simulation/ThermalModel` computes `10.15 kW` vs `22.60 kW` into `C_cht=16.2 kJ/K` (`-0.768 K/s`).

---

## 2. Dataset Manifests, Normalization, and Parameter Audit

| Dataset / Archive | Disk Footprint / Files | Verified Schema & Domain Notes |
|---|---|---|
| **FAA/UND NGAFID (`all_flights/`)** | 401 parquet files + `flight_header.csv` (`28,935` labeled entries; `12,140` before, `10,291` after, `6,504` same; 36 maintenance labels) | Indexed by `Master Index`. Raw Imperial units (`CHT/EGT/OilT` °F, `OilP` psi, `FFlow` gph, `IAS` kt, `AltMSL` ft), **except `OAT` which is stored directly in °C** (`min -30.2`, `max 33.8`). No `MAP`, coolant, or vibration channels. |
| **Linköping Univ. LiU-ICE (`trainingdata/`, `testdata/`)** | 41 train CSVs (`19` FTP-75 + `22` WLTP, `190.3 MB`) + 17 WLTP test CSVs (`103.1 MB`), 20 Hz | SI units (`Intercooler_pressure` Pa, `intake_manifold_pressure` Pa, `air_mass_flow` kg/s, `engine_speed` rad/s, `intercooler_temperature` K). Urban FTP-75 naturally aspirated (`max p_ic=113.7 kPa`) vs. Highway WLTP boosted (`max p_ic=165.5 kPa`). |
| **AE330 Dynamic Forward Simulation (`EngineDynamicSimulator`)** | On-demand seeded simulation (`35` flights Exp 1, `56` flights Exp 2) | Reference EASA TCDS E.200 Issue 12 (30 June 2020) AE330/E4P parameters (`132 kW @ 3880 RPM` takeoff, `126 kW @ 3720 RPM` MCP, `100 °C` coolant, `139 °C` oil, `0.9/2.5/6.5 bar` oil). Audited conflict: `configs/reference_engine.yaml` mixed E4 `105/140 °C` limits. |
| **EngineFaultDB (`EngineFaultDB-main/`)** | `55,999 x 15` (`Fault`: `0=16,000`, `1=10,998`, `2=15,000`, `3=14,001`) | Automotive spark-ignition testbed + emissions (`CO`, `O2`, `HC`, `AFR`); quarantined offline. |
| **ALFA UAV (`ALFA dataset/`)** | 1,902 files (`11.96 GB`) | Fixed-wing electric UAV (`CarbonZ`) lacking internal combustion sensors (`Cat A-` negative missingness gate). |
| **Marine Engine (`Marine_Engine_Fault_Data/`)** | 22 files (`76.1 MB`) | Large marine diesel bench (`AC_Fouling`, `AF_Clogging`, `Injector_Nozzle`, `Pump_Cavitation`, `Turbine_Degradation`). |
| **3500-DEFault (`Diesel Engine Faults.../`)** | 4 `.mat` files (`2500RPM_{0,15,30,60}dB`) | Acoustic/vibration features (`DataBase_table`). |
| **NASA C-MAPSS (`6. Turbofan.../`)** | 29 files (`98.3 MB`, FD001–004) | Gas-turbine turbofan proxy; **quarantined & blocked** from AE330 runtime. |
| **Legacy `data/model_ready/` Audit** | 4 parquets (`fault_diagnosis`, `sensor_disambiguation`, `anomaly_detection`, `rul_prognostics`) | **Forensic Failures Proven:** `fault_diagnosis_model_ready.parquet` (`13400x175`) retains **46** `*_gt` leaked columns (52 auditor findings) and **3,299 (24.62%)** pre-onset mislabeled rows. `anomaly_detection_model_ready.parquet` (`13000x267`) has **233/267** NaN columns with `GENERAL_AVIATION_FLEET` & `SYNTHETIC` 100% labeled `0` while positives reside only in `AERO_PISTON_TESTBED`. |

---

## 3. Consolidated Reproducible Experimental Results

### Experiment 1: True First-Law Conservation & 35-Flight Dynamic Observer Comparison
*Command:* `python3 research_paper/experiments/exp1_observer_and_physics.py` $\rightarrow$ `research_paper/results/exp1_observer_and_physics.json` (`22.34 s`).
- **Exp 1a (First-Law ODE Accounting without hardcoded constants):**
  - Takeoff (`100%`, SL, `112.5s`): `Q_fuel = 373.88 kW`, `P_brake = 118.92 kW`, `Q_rad+block = 26.26 kW`, `Q_exh = 130.86 kW`, `Q_stored = 72.43 kW` $\rightarrow$ **6.80%** closure error (`within_10pct_gate: true`).
  - Cruise (`75%`, 2000 m, `112.5s` / `600s`): `Q_fuel = 264.14 kW`, unclosed residual `31.55 kW` = **11.94%** (`within_10pct_gate: false`).
  - Climb (`90%`, 1500 m, `112.5s`): `Q_fuel = 321.51 kW`, unclosed residual `38.40 kW` = **11.94%** (`within_10pct_gate: false`).
- **Exp 1b (35-Flight Observer Benchmark, $\pm 6\%$ observer mismatch):**
  - `FULL_AE330_SENSORS`: Redline (`0.00%` FAR, `0.8200` All-AUC, `0.7695` Cool-AUC, `47.28 s` TTD on `3/10`), Uncal. MVEM (`100.0%` FAR, `25/25` pre-onset FA), Cal. Alg-MVEM (`79.96 ± 12.20%` FAR, `25/25` pre-onset FA, `0.6000` All-AUC), **3-Node Thermal EKF (`0.00%` FAR, `0/25` pre-onset FA, `0.9350` All-AUC, `0.9447` All-PR, `0.8622` Cool-AUC, `21.45 s` TTD on `5/10` — `99.1 µs/step`, `10,090.7 Hz`)**.
  - `SPARSE_NO_MAP_NO_COOLANT`: **3-Node Thermal EKF retains `0.00%` FAR, `0/25` pre-onset FA, `0.8791` All-AUC (`0.9054` PR-AUC), `0.7303` Cool-AUC (`0.6967` PR-AUC), `35.05 s` mean (`26.93 s` median) TTD on `5/10`**.

### Experiment 2: Leak-Free 56-Flight AE330 ML, Calibration, Sparsity & Fusion
*Command:* `python3 research_paper/experiments/exp2_leakfree_ae330_ml.py` $\rightarrow$ `research_paper/results/exp2_leakfree_ae330_ml.json` (`170.63 s`).
- **Contamination Audit Proof:** `0` leaked columns via `FeatureLeakageAuditor`; prevented `4,353 / 10,120` (`43.01%`) pre-onset fault-flight row contamination. Flight-level label propagation caused **78.76%** erroneous pre-onset alerts on healthy intervals.
- **5-Fold `StratifiedGroupKFold(flight_id)` Classifier Comparison (58 Clean Features, 12,040 Rows):**
  - `HistGradientBoosting`: Acc `0.8116±0.0437`, Bal. Acc `0.7938±0.0327`, **Macro-F1 `0.7918±0.0399`**, ROC-AUC `0.9556±0.0180`, PR-AUC **`0.9525±0.0240`**, Latency `25.59 µs`. (Class F1s: `MISFIRE 0.9984`, `COKING 0.9768`, `RADIATOR 0.8889`, `NOMINAL 0.8748`, `COOLANT 0.8664`, `OILP 0.8139`, `SENSOR 0.5397`, `INTAKE 0.3966`).
  - `RandomForest`: Macro-F1 `0.7906±0.0436`, PR-AUC `0.9503`, `11.56 µs`. `ExtraTrees`: `0.7614`. `LogisticRegression`: `0.7474`. `DecisionTree`: `0.7334`. `MLP`: `0.6711`.
- **5-Step Ablation:** Raw (`19`, F1 `0.6885±0.1095`) $\rightarrow$ +Rolling (`35`, `0.6825±0.0530`) $\rightarrow$ +Alg MVEM (`41`, `0.7279±0.0218`) $\rightarrow$ +EKF (`50`, `0.7432±0.0492`) $\rightarrow$ +Multi-Cyl (`58`, **`0.7918±0.0399`**, ROC `0.9556`).
- **Calibration (`CalibrationEvaluator`, 10 bins):** Raw HGB (`Brier=0.1224`, `ECE=0.1138`) $\rightarrow$ Out-of-Fold Isotonic HGB (**`Brier=0.0928`**, **`ECE=0.0281`**), matching `RF` (`0.0926 / 0.0375`).
- **Sparse Degradation (`15` Cool/MAP cols masked `NaN`):** Naive Zero-Impute `0.6629` F1 / `0.9286` AUC; HGB Native `NaN` routing `0.6369` F1 / `0.9236` AUC $\rightarrow$ Missingness-Augmented HGB **`0.6738` F1 / `0.9290` AUC**.
- **Sensor-vs-Physical Isolation:** Shared channels `GroupKFold` rises **`0.6646 -> 0.8178` ROC-AUC** (`F1: 0.4868 -> 0.5338`); **Zero-Shot Unseen-Channel Holdout** fails (**`0.2905–0.4555` ROC-AUC**), confirming channel-specificity limitation.
- **Evidential Fusion Scenarios:** Unanimous Fault (`DS=0.9893`, `Bayes=0.9379`, `Consensus=0.7827`, `K=0.0`) vs. Conflicting Sensor Drift (**`K=0.6973`**, dampening `DS` to `0.1560`, `Bayes` `0.0072`, `Consensus` `0.0075`).

### Experiment 3: Real NGAFID Fleet & LiU-ICE Hardware Transfer
*Command:* `python3 research_paper/experiments/exp3_real_ngafid_and_liuice.py` $\rightarrow$ `research_paper/results/exp3_real_ngafid_and_liuice.json` (`32.39 s`).
- **FAA/UND NGAFID (600 distinct `Master Index` flights: 300 pre vs. 300 post maintenance):**
  - Static POH Redline: `0.5412 ROC-AUC`, `0.5407 PR-AUC`.
  - Raw Stats `LogReg` `0.7131` / `RF` `0.6753` / `HGB` `0.6719` $\rightarrow$ **Physics-Conditioned `LogReg` `0.7378±0.0315` (`PR-AUC 0.7252±0.0158`, `F1 0.6690±0.0398`, `Brier 0.2112`)**, `RF` `0.7012±0.0343`, `HGB` `0.6868` (`Iso ECE 0.0982 -> 0.0385`).
- **LiU-ICE Real Hardware (`FTP-75` train [19 files, 33,320 rows] $\rightarrow$ `WLTP` test [18 files, 64,993 rows]):**
  - Volumetric Efficiency `VE` invariance verified: `FTP_NF = 0.603 ± 0.066` vs. `WLTP_NF2 = 0.610 ± 0.092`.
  - **Zero-Shot Unseen Intake Leak Detection:** `wltp_f_iml_4mm` (`Raw IsoForest 0.2868` $\rightarrow$ **`Speed-Density MAF Residual 0.7807 ROC-AUC / 0.7044 PR-AUC`**); `wltp_f_iml_6mm` (`Raw IsoForest 0.2391` $\rightarrow$ **`0.8608 ROC-AUC / 0.8444 PR-AUC`**).
  - *Negative Hardware Limit:* Pointwise 4-class $\pm 5\%$--$15\%$ boost/sensor gain isolation stays at `0.2898` Bal. Acc (`FTP-75 -> WLTP`) and `0.2577` within-`WLTP`, confirming the need for sequential state observers.
- **Anomaly Domain Isolation & C-MAPSS:** Dropping 214 NaN cols raises `AERO_PISTON_TESTBED` Isolation Forest ROC-AUC **`0.5821 -> 0.7294` (`PR-AUC 0.7460`)**; Quarantined `C-MAPSS FD001` achieves **`13.09` cycles MAE / `18.17` cycles RMSE** (`test_units = 100`).

---

## 4. Exact Reproduction Pipeline & Missing Physical Hardware Tests

Run in sequence from workspace root without modifying source code:
```bash
/Library/Frameworks/Python.framework/Versions/3.14/bin/python3 -m pytest -q
/Library/Frameworks/Python.framework/Versions/3.14/bin/python3 research_paper/experiments/exp1_observer_and_physics.py
/Library/Frameworks/Python.framework/Versions/3.14/bin/python3 research_paper/experiments/exp2_leakfree_ae330_ml.py
/Library/Frameworks/Python.framework/Versions/3.14/bin/python3 research_paper/experiments/exp3_real_ngafid_and_liuice.py
/Library/Frameworks/Python.framework/Versions/3.14/bin/python3 research_paper/scripts/generate_paper_figures.py
/Library/Frameworks/Python.framework/Versions/3.14/bin/python3 research_paper/scripts/verify_deliverables.py
/Library/Frameworks/Python.framework/Versions/3.14/bin/python3 research_paper/latex/build_local_preview.py
```

**Missing Physical Hardware Experiments:** (1) Live flight/test-cell telemetry from a real Austro Engine E4P/AE330 UAV powerplant with ground-truth radiator fouling and coolant-leak onset logs; (2) HIL DroneCAN / RS-232 latency and EKF jitter profiling on embedded flight-control SoCs; and (3) Closed-loop human-factors evaluation of `'Friday'` voice gating with UAV safety pilots under simulated emergency cockpit alarms.
