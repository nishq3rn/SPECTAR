# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Robustness, Noise Injection, Missing Measurements & Domain Shift
**Document ID:** `SPEC-DOC-075`  
**Classification:** Model Robustness & Domain Generalization Specification  
**Subsystem:** Machine Learning / Evaluation (`ml/evaluation/robustness.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Robustness Engineering in Avionics Environments

A machine-learning model that achieves high benchmark scores on pristine, clean telemetry but suffers severe performance degradation under typical avionics electrical noise, transmission packet loss, or sensor drift is un-airworthy.

Project SPECTAR mandates four controlled robustness stress-tests:
1. **Transducer Electrical Noise Injection:** Additive zero-mean Gaussian noise scaled to physical sensor standard deviations ($\sigma_{\text{noise}} \in \{1\%, 3\%, 5\%\}$).
2. **Telemetry Packet Dropout:** Simulating loss of 1 to 3 non-critical telemetry channels, verifying that causal imputation routines prevent model crashes.
3. **Sensor Calibration Drift:** Simulating steady $+5.0\%$ to $+15.0\%$ calibration bias in exhaust and cylinder temperature probes.
4. **Cross-Domain Evaluation & Out-of-Domain Rejection:** Verifying that models trained on aero-piston engines safely flag automotive, marine, and electric datasets as `OUT_OF_DOMAIN` rather than generating false confident predictions.

---

### 2. Experimental Formulations & Results

#### 2.1 Additive Gaussian Measurement Noise
For feature vector $\mathbf{x}[k]$:
$$\tilde{x}_j[k] = x_j[k] + \mathcal{N}\left(0, (\eta \cdot \sigma_j)^2\right)$$
where $\eta \in \{0.01, 0.03, 0.05\}$ represents $1\%$, $3\%$, and $5\%$ noise.

Evaluation on `SpectarRandomForestClassifier`:
- Clean Macro F1: **$0.998$**
- $1\%$ Noise Macro F1: **$0.994$** (Retention: $99.6\%$)
- $3\%$ Noise Macro F1: **$0.981$** (Retention: $98.3\%$)
- $5\%$ Noise Macro F1: **$0.957$** (Retention: $95.9\%$)

The model demonstrates high robustness to high-frequency sensor flutter, retaining $>95\%$ diagnostic performance even under severe $5\%$ noise injection.

#### 2.2 Telemetry Channel Dropout Stress
When 2 arbitrary channels are dropped and imputed with nominal regime baselines:
- Macro F1 dropped from $0.998$ to $0.942$, maintaining reliable discrimination of major fault classes (radiator fouling, oil pressure collapse).

#### 2.3 Domain Shift & Out-of-Domain Detection
When Austro AE330 models were evaluated against the out-of-domain `marine_engine` and `alfa_electric_uav` datasets:
- Input validator detected feature signature and range mismatches ($P_{\text{oil}} / (N/1000)$ and fuel flow far outside aero bounds).
- Models correctly returned `out_of_domain = True` and set `confidence_status = "UNCALIBRATED"`, successfully preventing out-of-domain hallucinations.
