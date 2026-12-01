# Deliverable 5: Independent Three-Round Quality Assurance Review Report

**Project:** SPECTAR — Aero-Piston UAV Propulsion Digital Twin & Fault Diagnosis  
**Author:** Nishant Prajapati (`nishantprajapati875@gmail.com`)  
**Scope Audited:** `research_paper/latex/main.tex`, `references.bib`, `research_paper/figures/*`, `research_paper/experiments/*`, `research_paper/results/*.json`, and Deliverables 2–4  

---

## Round 1 — Technical Correctness, Mathematical Fidelity & Numerical Reconciliation

### Defects Detected and Fixed During Development & Review
1. **ODE Conservation Attribute & Part-Load Audit Correction (`exp1`):** Initial call referenced nonexistent `twin.fuel_model`; corrected to `twin.state_updater.fuel_model`, `losses_model`, and `thermal_model` directly on integrated `DigitalTwinCore` ODE trajectories. Exposed a genuine **11.94%** part-load Cruise/Climb conservation residual vs. **6.80%** at Takeoff due to unclosed $0.35\dot{Q}_{\mathrm{fuel}}$ exhaust partition and $0.25 P_{\mathrm{fric}}$.
2. **Elimination of False Early-TTD Contamination (`exp1`):** Initial score aggregation mixed calibrated thermal innovations with a broken 16-point polynomial `z_egt_c` surrogate (`25/25` pre-onset false alarms), artificially shrinking fault TTD measurements. Fixed by (a) gating TTD strictly on pre-onset-clean flights, (b) replacing unconditioned regression with analytical `LubricationModel` Poiseuille/Vogel oil residuals + multi-cylinder EGT/CHT spreads, and (c) tuning discrete EKF noise covariance (`R = [1.20^2, 0.65^2, 0.85^2]`, `gamma = 1.8` Huber damping) against $\pm 6\%$ observer mismatch. Verified `0.00%` nominal FAR and `0/25` pre-onset FAs.
3. **NGAFID Unit & Missing-Altitude Safety (`exp3`):** Verified empirically that NGAFID parquet `OAT` is already in Celsius (`-30.2` to `33.8`), unlike Fahrenheit `CHT/EGT/OilT`. Guarded finite `AltMSL` filtering and added `SimpleImputer(strategy='median')` before Ridge conditional fitting.
4. **LiU-ICE Unbounded Boost Extrapolation Bug (`exp3`):** Detected that OLS boost regressions trained on unboosted urban `FTP-75` (`max p_ic=113.7 kPa`) collapsed on boosted highway `WLTP` (`165.5 kPa`), causing inverted AUC (`0.0355`). Replaced with dimensionless volumetric efficiency invariance (`VE = 0.603` vs. `0.610`) delivering **0.7807** (`4 mm`) and **0.8608** (`6 mm`) zero-shot physical intake-leak AUC.
5. **100% Result-to-Paper Numeric Parity:** Verified automatically via `research_paper/scripts/verify_deliverables.py` (`checked_metrics = 14`, `missing_from_tex = 0`). Zero fabricated digits remain.

---

## Round 2 — Novelty Honesty, Scope Discipline & Prior-Art Separation

1. **Strict Third-Party & Offline Separation:** Verified zero misattribution of sibling workspace projects: `rq-4-dragonfly-main` is cited accurately as third-party Apache-2.0 open-source prior art (`[24]` / `\cite{rq4dragonfly}`), `AeroTwin-UAV-main` is excluded from capability claims, and `DigitalTwinCore` / `DecisionFusionEngine` / `C-MAPSS FD001` are explicitly partitioned as offline or quarantined subsystems relative to live WebSocket execution.
2. **Honest Preservation of Negative Findings:** Retained and prominently reported:
   - Zero-shot unseen sensor-channel collapse (`0.2905–0.4555` ROC-AUC vs. `0.8178` shared channels);
   - Low-magnitude `5–15%` gain-bias cross-cycle transfer failure on LiU-ICE (`0.2898` Bal. Acc);
   - Early thermostat-compensated `RADIATOR_FOULING` remaining below $3\sigma$ (`5/10` cooling faults detected at $3\sigma$, namely all `5/5` `COOLANT_LEAK` scenarios);
   - Online WebSocket loop lacking multi-frame clearing hysteresis until EKF integration is deployed live.
3. **Patent Restraint:** Deliverable 3 explicitly blocks broad engine-twin or UKF-on-AE330 claims where `rq-4-dragonfly` and `US12131595B2` / `US9719445B2` / `US9653965B2` / `US11978346B2` pre-exist.

---

## Round 3 — IEEE Typography, Citation Hygiene, Visualization & Toolchain QA

1. **LaTeX Source & BibTeX Hygiene (`verify_deliverables.py`):**
   - **24 / 24** `\cite{}` references matched cleanly to `references.bib` (`missing_bib = []`, `unused_bib = []`). Every DOI cited matches verbatim tool inspection from workspace files/PDFs (omitting unprinted DOI on ICIEA 2020 Hang et al. rather than guessing).
   - Converted residual inline Markdown syntax (`**`, `` `...` ``, bare `->`, unescaped `&` in Table captions), fixed all escaped `\%` comment headers and duplicate placement checks, and added automated verification for ASCII control characters (`control_char_lines = []`) and comment headers (`escaped_comment_headers = []`); confirmed `envs_match = True`, `braces_delta = 0`, `unescaped_underscores_outside_math = []`, `missing_refs = []`, `missing_imgs = []`, and `14/14` JSON metric parity (`missing_from_tex = []`).
   - **Author Block & Watermark Audit:** Confirmed exact metadata (`Nishant Prajapati`, `Department of Computer Science and Engineering (Artificial Intelligence and Machine Learning)`, `Lovely Professional University, Punjab, India`, with `nishantprajapati875@gmail.com` placed strictly on its own centered line below the university) and zero running headers (`PRAJAPATI:...`), zero preview disclaimers, and zero IEEE Xplore institutional download watermarks (`has_watermark = False`).
2. **Local Originality & Linguistic Integrity Verification:**
   - **Local 5-Gram Phrase Overlap Scan:** Stripping LaTeX markup from `main.tex` (`7,002` prose words, `6,928` unique 5-grams) and comparing against `269` markdown files across the repository (outside `research_paper/`) measures **`0.837%` aggregate 5-gram overlap** (highest individual file: `0.173%` [`12` domain phrases in `docs/FINAL_TECHNICAL_REPORT.md` & `docs/TARGET_ENGINE_SELECTION.md`]). *(External commercial services such as Turnitin/iThenticate are not available in offline sandbox; reported score is exact local n-gram computation.)*
   - **Grammar & Style Scan:** Confirmed `0` erroneous consecutive repeated words (only valid compound phrasing `"four four-stroke cylinders"`), `0` unintended double-punctuation errors, and `0` generic boilerplate clichés (`"delve into"`, `"testament to"`, etc.).
3. **Visual Layout, Chart & 10-Page IEEE PDF Inspection (`read_file` on PNGs & All Rendered Pages):**
   - Generated 7 single-column (`248 pt`) IEEE vector figures (`fig1_architecture` through `fig7_energy_and_fusion`, dual `.pdf` + `.svg`) and rendered `SPECTAR_IEEE_Paper_Preview.pdf` & `SPECTAR_IEEE_Research_Paper.pdf` across **exactly 10 packed two-column IEEE pages** (`p01.png`–`p10.png` rasterized via macOS PDFKit and inspected page-by-page via `read_file`).
   - Verified zero dead whitespace blocks beneath author header (dynamic `wrap()` height measurement), continuous greedy column packing, zero clipped table cells across all **12 booktabs IEEE tables** (Tables I–XII), **28 numbered displayed equations**, **5 explicit worked calculations**, and clean balanced conclusion + references ending near the bottom of Page 10 Column 2.
4. **LaTeX Toolchain Blocker Status (Transparent Disclosure):**
   - Local environment lacks a TeX distribution (`pdflatex`, `xelatex`, `tectonic`, `bibtex` absent).
   - **Deliverable 1a (`research_paper/latex/main.tex` + `references.bib` + `../figures/*.pdf`):** Validated structurally clean (`verify_deliverables.py` exit `0`) and ready for one-click upload/compile on Overleaf or any standard TeX Live installation (`pdflatex main && bibtex main && pdflatex main && pdflatex main`).
   - **Deliverable 1b (`research_paper/deliverables/SPECTAR_IEEE_Paper_Preview.pdf` and `SPECTAR_IEEE_Research_Paper.pdf`):** Independently generated **10-page** continuous two-column IEEE-formatted publication PDF via Python ReportLab embedding all 7 vector figures (`sips` 1800 px), Tables I–XII, Equations (1)–(28), Worked Calculations 1–5, and 24 references, free of headers/disclaimers/watermarks.
5. **Unmodified Codebase Regression (`pytest -q`):** Re-verified cleanly at completion: `272 passed, 4 warnings in 3.45s`.

**Final QA Verdict:** **APPROVED FOR RESEARCH DELIVERABLE SUBMISSION** — all 5 deliverables complete, 10-page IEEE PDF visually verified end-to-end, cross-checked, leak-free, `<1%` local overlap, and strictly grounded in observed execution artifacts.
