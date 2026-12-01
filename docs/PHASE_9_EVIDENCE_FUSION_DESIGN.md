# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Multi-Source Evidence Fusion: Evidential Reasoning, Bayesian Updating & Correlation Management
**Document ID:** `SPEC-DOC-129`  
**Classification:** Mathematical Information Fusion & Uncertainty Reasoning  
**Subsystem:** Diagnostic Layer / Decision Fusion (`diagnostics/fusion/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Mathematical Fusion Objectives

Diagnostic evidence originates from disparate sensors, observer physics models, and AI algorithms that vary in reliability, sampling rate, and physical basis.
The Multi-Source Decision Fusion Engine must:
1. Combine heterogeneous evidence into a single calibrated belief for each candidate fault hypothesis.
2. Discount redundant information resulting from coupled physical states or shared ML features.
3. Quantify conflict when physics models contradict AI predictions or vice versa.
4. Scale confidence down in proportion to epistemic uncertainty.

---

### 2. Information Fusion Algorithms

Phase 9 implements three mathematically sound fusion strategies in [diagnostics/fusion/fusion_strategies.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/fusion/fusion_strategies.py):

#### A. Dempster-Shafer Evidential Reasoning
Combines basic belief assignments (mass functions $m_1, m_2$) over the frame of discernment $\Theta = \{\text{Fault}, \neg\text{Fault}\}$:

$$m_{1 \oplus 2}(F) = \frac{1}{1 - K} \Big( m_1(F)m_2(F) + m_1(F)m_2(\Theta) + m_1(\Theta)m_2(F) \Big)$$

Where $K$ measures the degree of mutual contradiction (conflict metric):

$$K = m_1(F)m_2(\neg F) + m_1(\neg F)m_2(F)$$

#### B. Weighted Bayesian Log-Odds Updating
Updates posterior log-odds from prior odds and weighted likelihood ratios:

$$\ln \text{Odds}(H \mid E) = \ln \text{Odds}(H) + \sum_{i=1}^n w_i \cdot \ln \text{LR}_i$$

$$\text{Posterior}(H \mid E) = \frac{\text{Odds}(H \mid E)}{1 + \text{Odds}(H \mid E)}$$

#### C. Consensus Hybrid Strategy (Production Default)
Combines weighted normalized support, explicitly penalizes conflicting evidence, and caps epistemic uncertainty:

$$\text{Fused Score} = \max\left(0,\, \frac{\sum w_i c_i \cdot \mathbb{I}_{\text{sup}}}{\sum w_i} - 0.70 \cdot \frac{\sum w_i c_i \cdot \mathbb{I}_{\text{con}}}{\sum w_i}\right)$$

---

### 3. Redundancy & Correlation Discounting

When multiple evidence sources observe tightly coupled states (e.g. coolant temperature and cylinder head temperature), naive fusion produces overconfident false positives ("double counting").

The `CorrelationManager` in [diagnostics/fusion/correlation_management.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/fusion/correlation_management.py) applies a pairwise discount factor:

$$w_{\text{eff}, j} = w_j \cdot \prod_{i < j} \Big(1.0 - 0.5 \cdot \rho(S_i, S_j)\Big)$$

Where $\rho(S_i, S_j) \in [0.0, 1.0]$ represents the empirical cross-correlation between evidence sources.

---

### 4. Implementation Reference

The orchestration pipeline is implemented in [diagnostics/fusion/fusion_engine.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/fusion/fusion_engine.py) via `DecisionFusionEngine.fuse_all_targets()`.
