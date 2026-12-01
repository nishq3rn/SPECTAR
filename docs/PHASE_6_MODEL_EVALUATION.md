# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Comprehensive Model Evaluation, Multi-Class Diagnostics & Calibration
**Document ID:** `SPEC-DOC-074`  
**Classification:** Quality Assurance & Model Evaluation Specification  
**Subsystem:** Machine Learning / Evaluation (`ml/evaluation/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Evaluation Philosophy: Why Accuracy is Dangerous in Aviation

In aerospace propulsion health monitoring, overall accuracy is an inherently deceptive metric:
- In an operational dataset where $98\%$ of samples are nominal and $2\%$ represent an incipient oil pump failure, a trivial "dumb" model that always outputs `NOMINAL` achieves $98.0\%$ classification accuracy.
- Yet, this model fails $100\%$ of catastrophic engine failures, leading to hull loss.

Project SPECTAR mandates that:
1. **Multi-Class Evaluation** must be driven by **Macro F1-Score**, **Per-Class Recall**, and **Precision-Recall Area Under Curve (PR-AUC)**.
2. **Anomaly Detection Evaluation** must report **False Positive Rate (FPR)** and **Detection Latency** in addition to F1-Score.
3. **Continuous Probability Calibration** must be measured via **Brier Score** and **Expected Calibration Error (ECE)**.

---

### 2. Comprehensive Metric Formulations

#### 2.1 Multi-Class Classification Metrics
For a $K$-class diagnostic problem:
- **Per-Class Precision & Recall:**
  $$\text{Precision}_c = \frac{\text{TP}_c}{\text{TP}_c + \text{FP}_c}, \quad \text{Recall}_c = \frac{\text{TP}_c}{\text{TP}_c + \text{FN}_c}$$
- **Macro F1-Score (Primary Optimization Objective):**
  $$\text{Macro F1} = \frac{1}{K}\sum_{c=1}^K \frac{2 \cdot \text{Precision}_c \cdot \text{Recall}_c}{\text{Precision}_c + \text{Recall}_c}$$
  Treats rare catastrophic failures with equal importance to abundant nominal cruise data.
- **Balanced Accuracy:**
  $$\text{Balanced Accuracy} = \frac{1}{K}\sum_{c=1}^K \text{Recall}_c$$

#### 2.2 Anomaly Detection Metrics
- **False Alarm Rate (False Positive Rate):**
  $$\text{FPR} = \frac{\text{FP}}{\text{FP} + \text{TN}}$$
  Target for UAV cruise: $\text{FPR} \le 1.0\%$.
- **Missed Detection Rate (False Negative Rate):**
  $$\text{FNR} = \frac{\text{FN}}{\text{TP} + \text{FN}}$$
- **PR-AUC (Precision-Recall Area Under Curve):**
  $$\text{PR-AUC} = \sum_k (\text{Recall}_k - \text{Recall}_{k-1}) \cdot \text{Precision}_k$$

#### 2.3 Probability Calibration & Reliability
A predicted probability $\hat{p} = 0.85$ must mean that out of 100 such predictions, 85 actually have the fault:
- **Brier Score:**
  $$\text{Brier} = \frac{1}{N}\sum_{i=1}^N \sum_{c=1}^K (p_{ic} - y_{ic})^2$$
- **Expected Calibration Error (ECE):**
  $$\text{ECE} = \sum_{m=1}^M \frac{|B_m|}{N} \left|\text{acc}(B_m) - \text{conf}(B_m)\right|$$
  where predictions are partitioned into $M=10$ confidence bins $B_m$.

---

### 3. Error Analysis across Operational Regimes

Evaluation is disaggregated by flight regime (`ml/evaluation/error_analysis.py`):
- Errors during transient climb/takeoff maneuvers are isolated from steady cruise errors.
- Ensures that higher throttle and speed variations do not systematically bias false alarm rates.
