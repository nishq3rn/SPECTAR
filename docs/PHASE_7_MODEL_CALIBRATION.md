# PROJECT SPECTAR — SPEC-DOC-094
## Model Parameter Estimation, Sensitivity Analysis, and Calibration Specification
**Document ID:** SPEC-DOC-094  
**Phase:** 7 (Physics-Based Aero-Piston Engine Modelling & Digital Twin Core)  
**Status:** Approved / Implemented  
**Classification:** Computational Science & Engine Calibration Specification  
**Reference Engine:** Austro Engine AE330 / E4P (EASA TCDS E.200)

---

### 1. Overview and Calibration Objective

A physics-based aero-engine model is only as credible as its physical parameters. While fundamental geometric parameters (bore $83\,\text{mm}$, stroke $99\,\text{mm}$, displacement $1,991\,\text{cm}^3$, compression ratio $18.0:1$) are strictly fixed by manufacturer type certificates, empirical parameters (such as convective heat conductance $G_{\text{hc}}$, Millington-Hartles friction multipliers $C_i$, and radiator heat transfer coefficient $U_{\text{rad}}$) must be calibrated to match observed engine ground-run and flight-test data.

`SPEC-DOC-094` specifies the bounded optimization, goodness-of-fit metrics, and centered finite-difference sensitivity analysis implemented in [parameter_estimation.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/calibration/parameter_estimation.py) and [sensitivity_analysis.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/calibration/sensitivity_analysis.py).

---

### 2. Parameter Sensitivity Formulation

To identify which physical parameters most strongly influence digital twin outputs, normalized sensitivity coefficients $S_{ij}$ are computed via centered finite differences:

$$S_{ij} = \frac{\partial y_i}{\partial p_j} \cdot \frac{p_j}{y_i} \approx \frac{y_i(p_j + \delta p_j) - y_i(p_j - \delta p_j)}{2 \cdot \delta p_j} \cdot \frac{p_j}{y_i}$$

where perturbation $\delta p_j = 0.01 \cdot p_j$ ($1\%$ variation around nominal baseline).

#### 2.1 Calibrated Parameter Sensitivity Ranking
Empirical ranking across cruise operating condition ($3,550\,\text{RPM}, 65\%\,\text{throttle}, 1,013\,\text{mbar}$):

| Rank | Parameter ($p_j$) | Primary Influenced Output ($y_i$) | Sensitivity $S_{ij}$ | Physical Mechanism |
| :--- | :--- | :--- | :--- | :--- |
| **1** | $\text{LHV}_{\text{fuel}}$ ($43.1\,\text{MJ/kg}$) | Brake Power ($P_{\text{brake}}$) | $+0.98$ | Direct chemical energy conversion scale |
| **2** | $\eta_{v0}$ ($0.88$) | Manifold Airflow ($\dot{m}_{\text{air}}$) | $+0.92$ | Speed-density volumetric displacement scaling |
| **3** | $G_{\text{hc}}$ ($850.0\,\text{W/K}$) | Cylinder Head Temp ($T_{\text{cht}}$) | $-0.64$ | Convective heat rejection to coolant jacket |
| **4** | $C_0$ ($0.40\,\text{bar}$) | Friction Torque ($T_{\text{fric}}$) | $+0.42$ | Hydrodynamic journal bearing base drag |
| **5** | $J_{\text{eff}}$ ($0.6227\,\text{kg}\cdot\text{m}^2$)| Angular Acceleration ($d\omega/dt$)| $-0.99$ | Rotordynamic inertia resistance to speed changes |

---

### 3. Bounded Loss Function & Calibration Algorithm

The calibration objective minimizes the weighted root mean squared error (RMSE) between predicted digital twin states and ground-truth flight-test observations:

$$\mathcal{L}(\mathbf{p}) = \sqrt{\frac{1}{N} \sum_{k=1}^N \sum_{m=1}^M w_m \left(\frac{y_{\text{model},m}(t_k, \mathbf{p}) - y_{\text{obs},m}(t_k)}{\sigma_m}\right)^2}$$

subject to physical parameter bounds:
$$\mathbf{p}_{\min} \le \mathbf{p} \le \mathbf{p}_{\max}$$

#### 3.1 Goodness-of-Fit Validation Metrics
Calibration quality is evaluated using standard metrics across all 8 residual channels:
- **Root Mean Squared Error (RMSE):**
  $$\text{RMSE} = \sqrt{\frac{1}{N} \sum_{k=1}^N (y_k - \hat{y}_k)^2}$$
- **Coefficient of Determination ($R^2$):**
  $$R^2 = 1.0 - \frac{\sum (y_k - \hat{y}_k)^2}{\sum (y_k - \bar{y})^2}$$
  Target requirement: $R^2 \ge 0.92$ for all continuous thermal and power channels.
