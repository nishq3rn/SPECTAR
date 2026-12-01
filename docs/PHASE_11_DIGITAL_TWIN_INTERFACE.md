# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Digital-Twin Mechanical & Measured-vs-Expected Interface
**Document ID:** `SPEC-DOC-165`  
**Classification:** Digital Twin & Scientific Visualization  
**Subsystem:** Digital Twin Module (`frontend/src/pages/DigitalTwinPage.tsx`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Functional Purpose

The **Digital-Twin Interface** renders the real-time physical state of the Austro Engine AE330 digital twin developed in Phase 7 and synchronized in Phase 8.

The interface communicates:
1. The structural assembly of the inline-4 engine (cylinders, pistons, crankshaft, turbocharger, intercooler, common rail fuel injection, lubrication gallery, liquid cooling jacket).
2. The quantitative state vector estimated by the physics model ($P_{\text{brake}}$, $\tau_{\text{ind}}$, $T_{\text{cool, exp}}$, $P_{\text{oil, exp}}$, $\dot{m}_{\text{air, exp}}$).
3. The discrepancy between measured telemetry ($y_i$) and expected model values ($\hat{y}_i$), expressed as innovation residuals ($r_i = y_i - \hat{y}_i$) and normalized z-scores ($z_i = r_i / \sigma_i$).

### 2. Interactive Engine Schematic Visualization

The interface provides an interactive vector/SVG schematic of the engine:
- **Cylinders 1, 2, 3, 4:** Displaying combustion balance, thermal gradient, and misfire detection state.
- **Turbocharger & Wastegate:** Displaying compressor pressure ratio, boost pressure, and wastegate position estimation.
- **Intercooler & Induction Manifold:** Displaying charge air temperature and intake restriction alerts.
- **Common Rail Injection System:** Displaying rail pressure and fuel flow rate.
- **Oil Delivery Circuit:** Displaying sump temperature, gallery delivery pressure, and oil delivery index ($P_{\text{oil}} / \text{RPM}$).
- **Liquid Cooling Jacket:** Displaying pump circulation, coolant temp, and radiator heat rejection effectiveness.

Interactive click selection on any component highlights the relevant measured telemetry, expected physics baseline, and residual chart.

### 3. Measured-versus-Expected Analysis Table

| Subsystem Channel | Measured ($y_i$) | Expected ($\hat{y}_i$) | Innovation Residual ($r_i$) | Normalized ($z_i$) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Engine Speed** | Telemetry RPM | Model RPM | $\Delta$ RPM | $z_{\text{RPM}}$ | `VALID` |
| **Manifold Pressure**| Telemetry bar | Model MAP bar | $\Delta$ MAP bar | $z_{\text{MAP}}$ | `EVALUATED` |
| **Coolant Temp** | Telemetry °C | 3-Node Thermal °C| $\Delta T_{\text{cool}}$ °C | $z_{\text{cool}}$ | `EVALUATED` |
| **Oil Pressure** | Telemetry bar | Hydrodynamic bar | $\Delta P_{\text{oil}}$ bar | $z_{\text{oil}}$ | `EVALUATED` |
| **Fuel Flow Rate** | Telemetry L/h | CRDI Map L/h | $\Delta \dot{V}_{\text{fuel}}$ L/h | $z_{\text{fuel}}$ | `EVALUATED` |

Residuals with $|z_i| > 3.0$ are highlighted in amber/red, indicating active deviation from healthy engine physics.
