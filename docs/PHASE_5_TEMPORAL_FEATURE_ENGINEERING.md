# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Temporal Dynamics, Causal Rates of Change & Trend Estimation
**Document ID:** `SPEC-DOC-056`  
**Classification:** Signal Processing & Temporal Feature Engineering  
**Subsystem:** Machine Learning / Feature Engineering (`ml/features/temporal_features.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 16, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Engineering Motivation & Role in Prognostics

In an aero-piston powerplant, static instantaneous values alone are frequently insufficient to diagnose evolving failure modes. Many critical degradation signatures manifest not as out-of-limit absolute values, but as **abnormal temporal trajectories**:

1. **Slow Thermal Runaway (Coolant Radiator Fouling):** Coolant temperature may remain within nominal operating limits ($80 - 95\,^\circ\text{C}$), but exhibits a persistent positive rate of change ($+0.15\,^\circ\text{C/s}$) during steady level cruise, forecasting boiling point exceedance 15 minutes before an alert fires.
2. **Compressor Wastegate Hunting:** Engine speed and manifold pressure oscillate sinusoidally around the target operating point due to mechanical stiction or pneumatic actuator leak.
3. **Sensor Sticking / Freeze Fault:** A thermocouple or pressure transducer failure where the sensor reading ceases to vary, maintaining an exact identical float value despite engine throttle transients.
4. **Sudden Structural Fracture:** A step collapse in oil gallery pressure ($dx/dt \le -2.0\,\text{bar/s}$) indicating ruptured oil lines or catastrophic bearing failure.

The **SPECTAR Temporal Feature Subsystem** extracts these temporal dynamics using strictly causal backward-looking operators.

---

### 2. Mathematical Formulations & Causal Operators

#### 2.1 First Backward Difference
Captures instantaneous step increments between consecutive discrete observations:
$$\Delta x[k] = x[k] - x[k-1], \quad \Delta x[0] = 0.0$$

#### 2.2 Causal Physical Rate of Change ($dx/dt$)
In real flight telemetry, elapsed time between successive packets ($\Delta t_k = t_k - t_{k-1}$) can fluctuate due to avionics bus jitter, datalink latency, or transmission dropouts. Calculating $dx/dt$ requires robust handling of irregular time steps:
$$\left.\frac{dx}{dt}\right|_k = \frac{x[k] - x[k-1]}{\max(\Delta t_k, \epsilon_{\text{dt}})}$$
where $\epsilon_{\text{dt}} = 0.001\,\text{s}$ protects against numerical division by zero or duplicate timestamps.

#### 2.3 Causal Exponential Moving Average (EMA)
Provides low-pass filtering to isolate underlying macroscopic thermodynamic drifts from high-frequency measurement flutter:
$$\hat{x}_{\text{ema}}[k] = \alpha x[k] + (1 - \alpha)\hat{x}_{\text{ema}}[k-1], \quad \hat{x}_{\text{ema}}[0] = x[0]$$
where $\alpha = 0.15$ yields an effective time constant corresponding to approximately 6.2 samples (smoothing high-frequency noise while tracking engine thermal inertia).

#### 2.4 Causal Rolling Linear Trend (OLS Slope)
Estimates the deterministic trajectory slope over the past $W$ samples ($W \ge 3$):
$$\beta_1[k] = \frac{\sum_{i=0}^{W-1} (i - \bar{i})\big(x[k - W + 1 + i] - \bar{x}_W\big)}{\sum_{i=0}^{W-1} (i - \bar{i})^2}$$
where:
$$\bar{i} = \frac{W - 1}{2}, \quad \bar{x}_W = \frac{1}{W}\sum_{i=0}^{W-1} x[k - W + 1 + i]$$
A positive $\beta_1$ denotes a persistent upward drift; a value near zero indicates steady-state cruise equilibrium.

#### 2.5 Abnormal Persistence (Sensor Freezing)
Tracks the cumulative consecutive duration that a transducer reading has remained unchanged:
$$P[k] = \begin{cases} P[k-1] + 1 & \text{if } |x[k] - x[k-1]| < \delta_{\text{deadband}} \\ 0 & \text{otherwise} \end{cases}$$
In physical engine operation, continuous analog signals (RPM, oil pressure, temperatures) exhibit small micro-fluctuations. A persistence count exceeding threshold ($P > 30$ continuous samples) is a definitive indicator of an avionics ADC freeze or telemetry bus drop.

---

### 3. Proof of Strict Temporal Causality

To verify zero future leakage, the test suite executes an automated perturbation check (`test_statistical_features_causality` in `tests/ml/features/test_feature_engineering.py`):
1. Compute temporal features on sequence $X = [x_0, x_1, \dots, x_k, x_{k+1}, \dots, x_N]$.
2. Perturb future values $X_{\text{perturbed}} = [x_0, x_1, \dots, x_k, 999.0, \dots, 999.0]$.
3. Verify that for all $j \le k$, feature values on $X$ and $X_{\text{perturbed}}$ match identically to machine precision ($10^{-5}$):
   $$\forall j \le k, \quad f_j(X) \equiv f_j(X_{\text{perturbed}})$$

All temporal extractors adhere strictly to this mathematical contract.
