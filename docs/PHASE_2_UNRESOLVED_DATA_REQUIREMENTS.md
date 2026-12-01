# Project SPECTAR — Unresolved Data Requirements & Synthetic Specification
**Document ID:** `SPEC-DOC-029`  
**Phase:** `Phase 2: Real Dataset Discovery, Inspection, & Engineering Audit`  
**Classification:** Gap Analysis & Phase 3 Synthetic Data Requirements  
**Revision:** `1.0.0`  
**Date of Audit:** `2026-11-16`

---

## 1. Unresolved Empirical Data Requirements

While Phase 2 successfully verified that over 82% of core engine parameters and fault modes are substantiated by physical datasets (`ngafid_fleet`, `liu_ice`, `engine_fault_db`, `marine_engine`, `alfa_uav`), four critical empirical gaps remain that cannot be resolved using the current physical datasets alone:

```
+---------------------------------------------------------------------------------------------------------------+
|                                     UNRESOLVED EMPIRICAL DATA GAPS                                            |
+----+------------------------------------+--------------------------+------------------------------------------+
| No | Unresolved Data Requirement        | Affected Subsystems      | Physical Cause of Absence                |
+----+------------------------------------+--------------------------+------------------------------------------+
| 01 | High-Altitude Boost & Air Density  | Turbocharger, MAP, BSFC  | Test benches operate at sea-level stand  |
| 02 | Run-to-Catastrophic-Failure Traj.  | Prognostics, RUL Models  | Aviation preventative maintenance safety |
| 03 | High-Pressure CRDI Injector Wear   | Common Rail Direct Inj.  | Fleet logs only record post-hoc repairs  |
| 04 | Liquid Cooling Radiator Equilibrium| CHT, Radiator Coolant    | NGAFID fleet uses air-cooled engines     |
+----+------------------------------------+--------------------------+------------------------------------------+
```

---

## 2. Technical Justification for Synthetic Data Generation in Phase 3

In strict compliance with **Non-Negotiable Principle 2.4** (*Physical Justification for Synthetic Data*), synthetic data generation in Phase 3 is **not** an improvised shortcut. It is a scientifically mandatory engineering bridge anchored to documented empirical gaps.

### 2.1 Gap 1: High-Altitude Atmospheric Operating Envelope (0 to 25,000 ft)
- **Physical Problem:** Both `liu_ice` and `marine_engine` operate exclusively at sea level ($P_{\text{amb}} \approx 101.3$ kPa). A MALE UAV operates predominantly between 10,000 ft ($P_{\text{amb}} \approx 69.7$ kPa) and 25,000 ft ($P_{\text{amb}} \approx 37.6$ kPa).
- **Physical Phenomenon to Model:**
  - Turbocharger compressor pressure ratio must scale inversely with ambient pressure to maintain manifold density:
    $$\Pi_c = \frac{P_{\text{manifold}}}{P_{\text{ambient}}(h)}$$
  - As density altitude increases, the wastegate closes to spin the turbine faster, elevating compressor discharge temperature and testing intercooler heat rejection limits.
- **Phase 3 Requirement:** A calibrated International Standard Atmosphere (ISA) thermodynamic module coupled to an MVEM turbocharger map calibrated with LiU-ICE sea-level baseline pressure ratios.

### 2.2 Gap 2: Continuous Run-to-Catastrophic-Failure Degradation Trajectories
- **Physical Problem:** General aviation flight data (NGAFID) records flights that were safely serviced before in-flight failure occurred. No civil aviation dataset records flights operated to catastrophic engine seizure.
- **Physical Phenomenon to Model:**
  - Component wear follows three distinct phases (bathtub curve):
    1. Infant mortality / break-in (burn-in period).
    2. Useful life (steady-state low degradation rate $\kappa$).
    3. Wear-out phase (exponential degradation rate preceding seizure).
- **Phase 3 Requirement:** Calibrated parametric degradation functions (Weibull hazard rates, Paris-Erdogan crack propagation analogs, and friction coefficient decay) anchored to the empirical failure rates recorded in NGAFID `flight_header.csv`.

### 2.3 Gap 3: High-Pressure Common Rail Injector Coking & Orifice Restriction
- **Physical Problem:** Marine diesel provides multi-stage coking data, but at 600 RPM. The Austro AE330 common rail system operates at 1,600 bar injection pressure at 3,880 RPM.
- **Physical Phenomenon to Model:**
  - Carbon deposit accumulation on micro-hole nozzle orifices reduces effective discharge area ($A_{\text{eff}}$), altering spray penetration and combustion delay:
    $$\dot{m}_{\text{fuel}} = C_d A_{\text{eff}} \sqrt{2 \rho_{\text{fuel}} \Delta P_{\text{rail}}}$$
  - Results in fuel delivery starvation, localized leaning, and inter-cylinder EGT dispersion.
- **Phase 3 Requirement:** Progressive simulated reduction of $A_{\text{eff}}$ over 50 flight hours, generating realistic inter-cylinder thermal signatures for CHT/EGT anomaly models.

### 2.4 Gap 4: Liquid-Cooled Cylinder Head Heat Exchanger Dynamics
- **Physical Problem:** NGAFID data comes from air-cooled engines (Lycoming/Continental). The Austro AE330 is liquid-cooled with a thermostatic bypass valve and radiator.
- **Physical Phenomenon to Model:**
  - Heat transfer from combustion gas to cylinder wall to liquid coolant:
    $$\dot{Q}_{\text{coolant}} = h_{\text{coolant}} A_{\text{jacket}} (T_{\text{wall}} - T_{\text{coolant}})$$
  - Thermostatic valve opening at 80°C to route coolant to the forward radiator.
- **Phase 3 Requirement:** Calibrated lumped-parameter thermal network simulating cylinder head, coolant loop, and radiator heat rejection.

---

## 3. Recommended Protocol for Future Real Hardware Flight Test Ingestion

If a physical Austro Engine AE330 bench or operational MALE UAV flight test becomes accessible in future phases, the following minimum telemetry channel configuration should be recorded:

| Transducer Type | Recommended Channel | Sampling Rate | Primary Diagnostic Role |
| :--- | :--- | :--- | :--- |
| **Piezoelectric Pressure** | In-cylinder pressure $P(\theta)$ Cyl 1–4 | 20 kHz (Cranksync)| Direct indicated mean effective pressure (IMEP) and knock |
| **Piezoresistive Pressure**| Common rail fuel pressure (0–2,000 bar)| 100 Hz | High-pressure fuel pump and rail pulsation monitoring |
| **Fast Thermocouple** | Intercooler in/out air temperature | 10 Hz | Turbocharger compressor efficiency & intercooler fouling |
| **Triaxial Accelerometer** | Crankcase / Gearbox casing vibration | 10 kHz | Gear mesh frequency (GMF) and bearing race defect frequencies |
| **CAN-bus Logger** | FADEC ECU internal error registers | 10 Hz | Active fault codes and dual-channel ECU status |

---

## 4. Phase 3 Synthetic Generation Readiness

With these unresolved data requirements explicitly defined, bounded, and mathematically justified, the project has satisfied all prerequisites to proceed to **Phase 3: Physics-Based Engine Modeling & Synthetic Data Generation**.
