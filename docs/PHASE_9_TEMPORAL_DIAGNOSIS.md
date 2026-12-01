# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Temporal Logic: Persistence, Hysteresis, Dynamic Trending & Degradation Rates
**Document ID:** `SPEC-DOC-131`  
**Classification:** Temporal Signal Processing & Dynamic Stability Specification  
**Subsystem:** Diagnostic Layer / Temporal (`diagnostics/temporal/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. The Necessity of Temporal Diagnostics

Static, snapshot-based evaluations are susceptible to momentary aerodynamic turbulence, sensor quantization steps, and transient throttle changes.
Temporal diagnosis adds the fourth dimension—**time**—to ensure:
1. Disturbance persistence across frames ($k \ge N_{\text{persist}}$).
2. Elimination of threshold boundary flicker via dual-threshold hysteresis.
3. Measurement of degradation velocity ($d(EHI)/dt$) to distinguish slow mechanical wear from acute catastrophic failures.

---

### 2. Dual-Threshold Schmitt-Trigger Hysteresis

To prevent alarm chattering when a signal oscillates around a critical limit, the `HysteresisFilter` in [diagnostics/temporal/hysteresis.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/temporal/hysteresis.py) enforces separated trip and reset thresholds:

#### Upper Trip (e.g. Coolant Overheating)
- **Trip Condition:** $T \ge T_{\text{trigger}} = 103.0^\circ\text{C}$
- **Clear Condition:** $T < T_{\text{clear}} = T_{\text{trigger}} \times 0.85 = 87.55^\circ\text{C}$

#### Lower Trip (e.g. Oil Pressure Loss)
- **Trip Condition:** $P \le P_{\text{trigger}} = 1.50\,\text{bar}$
- **Clear Condition:** $P > P_{\text{clear}} = \frac{P_{\text{trigger}}}{0.85} = 1.76\,\text{bar}$

---

### 3. Degradation Velocity Tracking ($d(EHI)/dt$)

The `TrendAnalyzer` in [diagnostics/temporal/trend_analysis.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/temporal/trend_analysis.py) maintains a circular buffer of $(t_i, EHI_i)$ observations over trailing 60-second windows and calculates the least-squares linear slope:

$$\frac{d(EHI)}{dt} = \frac{\sum_{i=1}^m (t_i - \bar{t})(EHI_i - \overline{EHI})}{\sum_{i=1}^m (t_i - \bar{t})^2}$$

Converted to velocity per minute:

$$v_{\text{degradation}} = \frac{d(EHI)}{dt} \times 60.0 \quad [\text{points / minute}]$$

- **Normal Wear:** $-1.0 \le v \le 0.0\,\text{pts/min}$
- **Rapid Degradation Alert:** $v \le -5.0\,\text{pts/min}$ (triggers automatic state escalation).

---

### 4. Implementation Reference

- Persistence Monitor: [diagnostics/temporal/persistence_monitor.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/temporal/persistence_monitor.py)
- Trend Analyzer: [diagnostics/temporal/trend_analysis.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/temporal/trend_analysis.py)
- Hysteresis Filter: [diagnostics/temporal/hysteresis.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/temporal/hysteresis.py)
