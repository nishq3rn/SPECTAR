# Deliverable 3: Patent-Oriented Prior-Art and Pre-Publication Disclosure Report

**Project:** SPECTAR — Aero-Piston UAV Propulsion Digital Twin & Fault Diagnosis  
**Author:** Nishant Prajapati (`nishantprajapati875@gmail.com`)  
**Institution:** Department of Computer Science and Engineering (AI/ML), Lovely Professional University, Punjab, India  

> **IMPORTANT LEGAL DISCLAIMER:** This report summarizes a technical prior-art and patentability assessment conducted for research planning based strictly on verified published patent records and open-source software artifacts inspected in this session. It does **not** constitute formal legal advice, an attorney Freedom-to-Operate (FTO) clearance opinion, or a statutory novelty guarantee. Patent strategy decisions should be reviewed with a registered patent attorney prior to any commercial filing or public disclosure.

---

## 1. Verified Closest Prior-Art Landscape

Prior art divides cleanly into **four technical clusters**:

### A. Engine Digital Twins, Virtual Sensors & Residual FDI
1. **`US12131595B2` (Cummins Inc., 2024):** Exhaust/aftertreatment and internal combustion engine virtual sensors + dynamic thermal/state estimation computing residuals between physical engine sub-models and telemetry measurements. *Relevance:* Anticipated standalone virtual thermal sensor modeling and ODE residual differencing in ground/mobile diesels.
2. **`US20170286572A1` / `US9719445B2` (General Electric Co., 2017):** Aircraft propulsion digital twin tracking component thermal and degradation parameters updated via telemetry calibration across operational regimes. *Relevance:* Broad aircraft propulsion digital twin architecture and model-parameter updating.
3. **`US20220349358A1` (Cummins Inc.):** Reciprocating engine virtual sensing and intake/combustion sensor plausibility checks.
4. **`US8453431B2` & `US6486661B2`:** Classical Kalman-filter / state-observer residual FDI and bank-of-filters schemes for engine actuator and sensor fault isolation.

### B. UAV Propulsion Health, Remaining Mission Margin & Return-to-Base (RTB)
5. **`US9653965B2` (Rolls-Royce Corp., 2017):** Aircraft/UAV propulsion system health degradation assessment mapped dynamically to flight-envelope power capability and mission contingency planning. *Relevance:* Overlaps SPECTAR's mission power-margin and flight-endurance risk calculation under engine degradation.
6. **`US10112730B2` (DLR / M. A. A. M. Ismail, 2018):** Autonomous UAV fault detection paired with trajectory re-planning / degraded mission risk estimation.
7. **`US11755041B2` & `WO2024035883A1`:** Modern UAV autonomous fault health management, endurance re-computation, and automated diagnostic triage.

### C. Safety-Gated Voice / Multimodal Cockpit & GCS Interfaces
8. **`US11978346B2` (Rockwell Collins / RTX, 2024):** Avionics / flight-deck voice command recognition integrated with safety confirmation states and pilot alert non-interference constraints.
9. **`US9550578B2` & `US9471059B1`:** Time-windowed / mode-locked voice confirmation workflows preventing unintended safety-critical actions from speech false triggers.

### D. Open-Source AE330 Compression-Ignition Specific Prior Art
10. **`rq-4-dragonfly-main` (Apache-2.0 Open-Source Reference in Workspace, `vyse.site`):** Specifically targets the **Austro Engine AE330** on MALE UAVs, implementing an **Unscented Kalman Filter (UKF)** tracking 10 engine health parameters, sequential **CUSUM** change detection, and a 9-fault analytical signature isolation matrix over DroneCAN v0. *Critical Impact:* Eliminates broad novelty for general Kalman-filter state/health monitoring specifically on the Austro AE330 platform!

---

## 2. Classification of SPECTAR Technical Features

| Category | Features / Subsystems | Assessment & Rationale |
|---|---|---|
| **Already Anticipated by Prior Art (Do NOT Claim Broadly)** | • Coupled thermodynamic MVEM/ODE AE330 twin<br>• Kalman/UKF thermal residual FDI on AE330<br>• Power-margin & endurance de-rating under engine fault<br>• Standard Dempster–Shafer, Yager, or Weighted Bayesian fusion rules<br>• Standalone `HistGradientBoosting` / `IsolationForest` + Isotonic Calibration | Directly anticipated by `rq-4-dragonfly`, Heywood/Eriksson MVEMs, `US12131595B2`, `US9719445B2`, `US9653965B2`, and Shafer/Yager/Guo foundational publications. |
| **Pure Engineering Integration (Non-Patentable Software Plumbings)** | • FastAPI + WebSocket flight replay loop & 17-table SQLite logging<br>• React 19 / Vite GCS dashboard tabs & ReportLab PDF exports<br>• Unit conversion (`°F -> °C`, `psi -> bar`) & dataset ingestion scripts<br>• Removing `*_gt` leakage columns & `GroupKFold` validation | Routine software architecture, UI presentation, and standard ML hygiene; lacks patentable technical step under USPTO `35 U.S.C. § 101/103` & EPO problem-solution approach. |
| **Narrow Potentially Protectable Technical Combinations (Draft Only Carefully Around Specific Synergy)** | **Candidate 1 — Tri-State Provenance-Locked Dynamic Matrix Masking for Mixed-Fleet Thermal Observers:** A real-time observer controller that prevents absent-sensor zero-padding across non-uniform piston aircraft by attaching hardware provenance tokens (`CALIBRATED` / `PROVISIONAL` / `UNAVAILABLE`) per channel, dynamically shrinking observation & noise matrices $(H_t, R_t)$ on missing probes while retaining latent node cross-covariance ($P_{t\|t-1}[1,0], P_{t\|t-1}[1,2]$) and Huber-gated Joseph updates ($\gamma$-bounded gain damping) tied directly to mission-risk confidence locking in GCS telemetry.<br>**Candidate 2 — Dual-Constraint Advisory Voice Confirmation Gate with Hardware-Command Exclusion (`Friday`):** Binding GCS speech queries/alert acknowledgments simultaneously to (a) wake-word mode locking + fixed 15 s expiring confirmation token + (b) invariant structural block against alert silencing or engine/actuator writes while dynamically echoing sensor provenance flags.<br>**Candidate 3 — Conflict-Threshold-Conditioned Evidential Fusion Gating (`K > tau`):** Suppressing spurious single-transducer AI false alerts by cross-checking multi-cylinder physical invariance and dampening belief masses only when epistemic conflict $K$ exceeds conflict-isolation gates paired with cross-covariance Kalman state residuals. | **Status:** *Narrowly technical / uncertain inventiveness.* Even Candidate 1 faces strong `§ 103` obviousness combinations pairing Kalman missing-measurement handling (classical control textbook) with `US9719445B2` / `US11978346B2`. Candidate 2 faces strong overlap with `US11978346B2` unless tied explicitly to telemetry provenance states. Recommend filing provisional claims only on exact synergistic state-machine + missingness-cross-covariance mechanisms if commercialized. |

---

## 3. Critical Pre-Publication Disclosure & Sensitivity Flags

Before publishing source code, public preprints, or conference slides, inspect the following sensitive flags:

1. **Grace Period / Statutory Bar Risk:** Publishing `research_paper/latex/main.tex` publicly on IEEE Xplore / arXiv triggers a **1-year US grace period** (`35 U.S.C. § 102(b)(1)`) and creates **immediate absolute-novelty forfeiture in EPO, India (`Section 29–34`), China, and Japan** unless a provisional patent application is filed *prior* to submission or public repository hosting!
2. **Code Disclosure Overlap:** Exposing exact Huber gain-damping coefficients, specific $(H_t, R_t)$ sparse cross-covariance state-masking formulas (`exp1_observer_and_physics.py`), and `voice_assistant/` safety interlock guards in open GitHub repositories constitutes public prior art upon commit date.
3. **Dataset License & Attribution Hygiene:** Ensure NGAFID (`CC BY` / Zenodo DOE/UND attribution), LiU-ICE, ALFA (`IJRR` citation), and EngineFaultDB attributions remain strictly intact without redistributing third-party proprietary or non-commercial data slices under proprietary claims.
4. **External Prior Art Non-Contamination Note:** Do not assert inventorship over `rq-4-dragonfly-main` Apache-2.0 mechanisms or legacy `AeroTwin-UAV-main` UI assets stored inside the same workspace directory.
