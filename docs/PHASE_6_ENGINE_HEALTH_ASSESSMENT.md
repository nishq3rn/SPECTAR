# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Engine Health Assessment, Composite Health Index (CHI) & Operational Limits
**Document ID:** `SPEC-DOC-072`  
**Classification:** Propulsion Health Monitoring & Airworthiness Advisory Specification  
**Subsystem:** Machine Learning / Health Assessment (`ml/health_assessment/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Executive Summary & Philosophy

In modern aerospace systems, displaying an ungrounded percentage (such as *"Engine Health: 94%"*) without a verifiable mathematical and physical formulation is hazardous. In real operations:
- A pilot or autonomous mission manager cannot interpret what a "6% health loss" physically signifies.
- If the calculation is opaque, it cannot be certified under FAA/EASA advisory circulars or integrated into airworthiness management systems.

The **SPECTAR Composite Health Index (CHI)** establishes a deterministic, multi-attribute index grounded in:
1. First-principles observer residuals against the certified Austro AE330 Mean Value Engine Model.
2. Distance to certified EASA TCDS E.200 operational temperature and pressure limits.
3. Multi-cylinder combustion and thermal parity margins.
4. Rotational governor stability and mechanical vibration energy.

---

### 2. Mathematical Formulation of the Composite Health Index (CHI)

The Composite Health Index $\text{CHI}[k] \in [0.0, 100.0]$ is computed as:
$$\text{CHI}[k] = \max\left(0.0, 100.0 - \sum_{i=1}^4 w_i \cdot \mathcal{P}_i[k]\right)$$
where the weights $w_i$ sum to $1.0$ ($\sum_{i=1}^4 w_i = 1.0$), and each penalty term $\mathcal{P}_i \in [0, 100]$ evaluates a dedicated physical degradation vector:

```
+----------------------------------------------------------------------------------------------------+
|                               COMPOSITE HEALTH INDEX (CHI) FORMULATION                             |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  1. OBSERVER RESIDUAL PENALTY (Weight w_1 = 0.30)                                                  |
|     P_obs = min(100, 35 * (|delta_N|/80 + |delta_MAP|/0.25 + |delta_Fuel|/2.5 + |delta_OilP|/0.5)) |
|     Evaluates discrepancy between live measurements and Austro AE330 first-principles model.       |
|                                                                                                    |
|  2. THERMAL ENVELOPE & DISPERSION PENALTY (Weight w_2 = 0.25)                                      |
|     P_thermal = min(100, Margin_CHT(140..170 °C) + Margin_Coolant(90..105 °C) + CHT_Spread(>20 °C))|
|     Penalizes approach to EASA TCDS maximum continuous temperature limits and cylinder imbalance.  |
|                                                                                                    |
|  3. LUBRICATION HYDRAULIC MARGIN PENALTY (Weight w_3 = 0.25)                                       |
|     P_lube = min(100, 100 * max(0, (2.2 - (Oil_P / (N/1000))) / (2.2 - 1.2)))                     |
|     Evaluates oil gallery pressure delivered per 1000 RPM relative to minimum relief valve bypass. |
|                                                                                                    |
|  4. MECHANICAL ROTATIONAL STABILITY PENALTY (Weight w_4 = 0.20)                                    |
|     P_mech = min(100, 100 * max(0, (CV_rpm - 0.015) / (0.040 - 0.015)))                           |
|     Penalizes crankshaft governor hunting and cyclic rotational speed instability.                 |
+----------------------------------------------------------------------------------------------------+
```

---

### 3. Operational Airworthiness Tiers & Interpretation

The CHI is mapped to five standardized operational health tiers:

| CHI Band | Health Status Tier | Physical Powerplant Condition | UAV Mission Commander Action |
| :---: | :---: | :--- | :--- |
| **$90.0 - 100.0$** | `OPTIMAL` | Powerplant operating strictly within nominal envelope; observer residuals negligible. | Continue scheduled mission profile |
| **$75.0 - 89.9$** | `GOOD` | Normal operational aging; small benign thermal/pressure deviations within limits. | Continue mission; routine post-flight log |
| **$50.0 - 74.9$** | `CAUTION` | Elevated thermal stress or partial component degradation (e.g., minor radiator fouling). | Restrict climb demand; monitor trend |
| **$25.0 - 49.9$** | `DEGRADED` | Significant mechanical failure (e.g., injector coking or intake restriction). | Abort secondary objectives; Return-To-Base |
| **$< 25.0$** | `CRITICAL` | Severe imminent failure (e.g., oil pressure loss or severe thermal runaway). | **IMMEDIATE:** Initiate emergency forced landing |

---

### 4. Non-Airworthiness Disclaimer

> [!IMPORTANT]
> The SPECTAR Composite Health Index is an advanced engineering predictive-maintenance tool and diagnostic aid. It does not replace certified type-certificate airworthiness directives, mandatory maintenance inspections, or official FADEC limit exceedance annunciators.
