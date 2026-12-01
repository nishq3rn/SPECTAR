# PROJECT SPECTAR: TARGET ENGINE SELECTION & PHYSICAL SPECIFICATION

**Document ID:** SPECTAR-DOC-005  
**Phase:** Phase 0 (Problem Understanding, Requirements & System Architecture)  
**Classification:** Propulsion Engineering Specification  
**Revision:** 1.0.0  
**Date:** November 2026  

---

## 1. Executive Selection Summary

Project SPECTAR establishes the **Austro Engine E4P (AE330)**—a 4-cylinder, 4-stroke, turbocharged, common-rail liquid-cooled aero-diesel engine certified under **EASA Type-Certificate Data Sheet (TCDS) No. E.200 Issue 12**—as the **Primary Baseline Target Propulsion System**.

The **Rotax 914 F / 915 iS** horizontally opposed turbocharged aero-piston engine is designated as the **Secondary Gasoline Reference Model** for cross-verifying spark-ignition cylinder telemetry against the NGAFID aviation database.

```mermaid
graph TD
    subgraph Selection Evaluation Framework
        A["MALE UAV Mission Alignment (Heavy-Fuel / High Efficiency)"]
        B["Regulatory & Certification Grounding (EASA TCDS E.200)"]
        C["Physics Model Tractability & Pre-Calibrated Curves"]
        D["Dataset Analog Alignment (NGAFID, LiU-ICE, Marine)"]
    end

    A & B & C & D --> DECISION{"Target Engine Decision"}

    DECISION -->|PRIMARY TARGET| AE330["Austro Engine E4P (AE330)<br>180 hp Turbocharged Aero-Diesel<br>(EASA TCDS E.200 Issue 12)"]
    DECISION -->|SECONDARY REFERENCE| ROTAX["Rotax 914 F / 915 iS<br>115-141 hp Turbo Spark-Ignition<br>(MQ-1 / General Aviation Baseline)"]
```

---

## 2. Selection Evaluation Framework

The target engine was evaluated across five critical aerospace engineering criteria:

### 2.1 MALE UAV Operational Relevance & Fuel Policy
- **Military & Tactical Doctrine:** Modern Medium Altitude Long Endurance (MALE) UAV operations mandate adherence to the **NATO Single Fuel Policy**, which bans volatile aviation gasoline (Avgas 100LL) from forward operating bases and naval vessels due to flashpoint safety risks and logistical overhead.
- **Fuel Economy & Mission Endurance:** Diesel / Jet-A1 compression ignition engines deliver **30–40% lower Brake Specific Fuel Consumption (BSFC)** than comparable spark-ignition engines ($210\text{–}230\text{ g/kWh}$ vs $310\text{–}350\text{ g/kWh}$), directly enabling 24+ hour loiter endurance on identical fuel tank volume.
- **Operational Platforms:** The Austro E4/AE300/AE330 engine family powers modern long-endurance unmanned aerial systems including the Aeronautics Dominator MALE UAV, Schiebel Camcopter S-100 heavy-fuel variants, and Diamond DA42 MPP special-mission airborne surveillance platforms.

### 2.2 Availability of Certification Data
In the existing project environment, the exact regulatory certification document—**`EASA TCDS E200 issue 12.pdf`**—is present. This provides certified, legally binding operational envelopes, redline limits, gearbox reduction ratios, fluid specifications, and temperature limits.

### 2.3 Physics Modeling Tractability & Baseline Availability
The project repository contains pre-calibrated thermodynamic specifications in `rq-4-dragonfly-main/crates/engine-model/src/engines/ae330.toml` and verified power-altitude sweeps (`power_altitude.svg`, `turbo_altitude.svg`, `bsfc.svg`), providing a mathematically mature foundation for digital twin state synchronization.

---

## 3. Candidate Engines Comparison Matrix

| Engineering Metric | Primary: Austro Engine E4P (AE330) | Secondary: Rotax 914 F | Tertiary: Continental CD-155 |
|---|---|---|---|
| **Engine Architecture** | In-line 4, 4-stroke, DOHC, 16-valve | Flat-4 boxer, 4-stroke | In-line 4, 4-stroke, DOHC |
| **Combustion Cycle** | Compression Ignition (Diesel) | Spark Ignition (Otto) | Compression Ignition (Diesel) |
| **Fuel Specification** | Jet A-1, Jet A, TS-1, Diesel EN 590 | Avgas 100LL, Mogas (Min RON 95) | Jet A-1, Diesel EN 590 |
| **Fuel Delivery** | Common Rail Direct Injection (1600 bar) | Dual carburetors / turbo boost | Common Rail Direct Injection |
| **Aspiration** | Turbocharged with Charge Air Cooler | Turbocharged with wastegate | Turbocharged with intercooler |
| **Displacement** | $1,991\text{ cm}^3$ ($121.5\text{ in}^3$) | $1,211\text{ cm}^3$ ($73.9\text{ in}^3$) | $1,991\text{ cm}^3$ ($121.5\text{ in}^3$) |
| **Bore x Stroke** | $83.0\text{ mm} \times 92.0\text{ mm}$ | $79.5\text{ mm} \times 61.0\text{ mm}$ | $83.0\text{ mm} \times 92.0\text{ mm}$ |
| **Compression Ratio**| $18.0 : 1$ | $9.0 : 1$ | $18.0 : 1$ |
| **Max Take-Off Power**| $132.0\text{ kW}$ ($180.0\text{ hp}$) @ 3880 RPM | $84.5\text{ kW}$ ($115\text{ hp}$) @ 5800 RPM | $114.0\text{ kW}$ ($155\text{ hp}$) @ 3900 RPM |
| **Max Continuous** | $126.0\text{ kW}$ ($171.3\text{ hp}$) @ 3880 RPM | $73.5\text{ kW}$ ($100\text{ hp}$) @ 5500 RPM | $114.0\text{ kW}$ ($155\text{ hp}$) @ 3900 RPM |
| **Gearbox Ratio** | $1.69 : 1$ (Propeller @ 2300 RPM) | $2.43 : 1$ (Propeller @ 2387 RPM) | $1.69 : 1$ (Propeller @ 2300 RPM) |
| **BSFC at Cruise** | $214\text{ g/kWh}$ ($0.352\text{ lb/hp}\cdot\text{h}$) | $285\text{ g/kWh}$ ($0.468\text{ lb/hp}\cdot\text{h}$) | $220\text{ g/kWh}$ |
| **Certified Ceiling**| $20,000\text{ ft}$ (Extended to $30\text{k ft}$) | $16,000\text{ ft}$ | $18,000\text{ ft}$ |
| **Regulatory TCDS** | EASA.E.200 (Issue 12, June 2020) | FAA E00058NE / EASA.E.122 | EASA.E.055 |
| **Selection Status** | **SELECTED: PRIMARY BASELINE** | **SELECTED: SECONDARY REFERENCE**| Rejected (Redundant with E4P) |

---

## 4. Deep Technical Specification: Austro Engine E4P (AE330)

*Source: EASA Type-Certificate Data Sheet No. E.200 Issue 12 & Manufacturer Engine Manual.*

### 4.1 Mechanical & Geometric Parameters
- **Number of Cylinders:** 4 in-line, vertical
- **Bore:** $83.0\text{ mm}$ ($3.268\text{ in}$)
- **Stroke:** $92.0\text{ mm}$ ($3.622\text{ in}$)
- **Total Swept Displacement:** $1,991\text{ cm}^3$
- **Firing Order:** 1 – 3 – 4 – 2
- **Crankshaft Rotation:** Counter-clockwise (viewed from front)
- **Propeller Drive:** Integrated spur gearbox with centrifugal vibration damper, ratio $i = 1.69 : 1$

### 4.2 Operating Envelopes & EASA Redline Limits
```
+----------------------------------------------------------------------------------------------------+
|                                 EASA TCDS E.200 CERTIFIED OPERATING LIMITS                         |
+------------------------------+-------------------+---------------------------+---------------------+
| Parameter                    | Minimum Limit     | Normal Operating Range    | Maximum Redline     |
+------------------------------+-------------------+---------------------------+---------------------+
| Crankshaft Speed (Take-Off)  | -                 | 3880 RPM (5 min max)      | 3900 RPM            |
| Crankshaft Speed (Continuous)| -                 | 3880 RPM                  | 3880 RPM            |
| Propeller Speed (Take-Off)   | -                 | 2296 RPM                  | 2300 RPM            |
| Oil Pressure (Idle)          | 1.0 bar (14.5 PSI)| -                         | -                   |
| Oil Pressure (Normal Ops)    | 2.5 bar (36.3 PSI)| 2.5 – 6.0 bar             | 6.5 bar (94.3 PSI)  |
| Oil Temperature              | -30°C (Cold Start)| 80°C – 120°C              | 140°C (284°F)       |
| Coolant Temperature          | -30°C (Cold Start)| 80°C – 100°C              | 105°C (221°F)       |
| Fuel Feed Pressure           | 2.5 bar (36.3 PSI)| 3.0 – 5.0 bar             | 6.0 bar (87.0 PSI)  |
| Fuel Temperature (Tank/Feed) | -22°C (JET A-1)   | 10°C – 50°C               | +60°C (140°F)       |
| Manifold Absolute Pressure   | -                 | 100 – 240 kPa             | 255 kPa (Take-off)  |
+------------------------------+-------------------+---------------------------+---------------------+
```

### 4.3 High-Altitude Turbocharging Envelopes
- **Critical Altitude:** The turbocharger holds rated take-off power ($180.0\text{ hp}$ at $250\text{ kPa}$ MAP) up to **11,000 ft** density altitude.
- **Power Roll-off Mechanism:** Above 11,000 ft, compressor shaft speed approaches the maximum certified tip speed limit ($N_{\text{tc}} \approx 185,000\text{ RPM}$). The electronic wastegate modulates open to prevent overspeed, causing manifold pressure and power to decline gradually:
  - At **11,000 ft:** $180.0\text{ hp}$ ($100\%$ rated power)
  - At **20,000 ft (Certified Ceiling):** $142.5\text{ hp}$ ($79\%$ rated power)
  - At **25,000 ft (MALE Cruise):** $121.0\text{ hp}$ ($67\%$ rated power)
  - At **32,000 ft (MALE Maximum Envelope):** $96.5\text{ hp}$ ($54\%$ rated power)

---

## 5. Mathematical Formulations of the Digital Twin Physics

The digital twin maintains a real-time thermodynamic state vector updating at 10 Hz:

### 5.1 Atmospheric Boundary Model
Using the barometric formula for the troposphere ($h < 11,000\text{ m}$):
$$T_{\text{amb}}(h) = T_0 - L \cdot h \quad [K]$$
$$P_{\text{amb}}(h) = P_0 \cdot \left(1 - \frac{L \cdot h}{T_0}\right)^{\frac{g \cdot M}{R \cdot L}} \quad [Pa]$$
$$\rho_{\text{amb}}(h) = \frac{P_{\text{amb}}(h)}{R_{\text{spec}} \cdot T_{\text{amb}}(h)} \quad [kg/m^3]$$
Where $T_0 = 288.15\text{ K}$, $P_0 = 101,325\text{ Pa}$, $L = 0.0065\text{ K/m}$, $g = 9.80665\text{ m/s}^2$, $R_{\text{spec}} = 287.05\text{ J/(kg}\cdot\text{K)}$.

### 5.2 Induction Manifold Filling & Air Mass Flow
The cylinder intake air mass flow $\dot{m}_{\text{cyl}}$ is determined by speed-density equations with volumetric efficiency $\eta_v$:
$$\dot{m}_{\text{cyl}} = \eta_v(N, P_{\text{map}}, T_{\text{mat}}) \cdot \frac{P_{\text{map}} \cdot V_d \cdot N}{2 \cdot R_{\text{spec}} \cdot T_{\text{mat}}}$$
Where:
- $V_d = 1.991 \times 10^{-3}\text{ m}^3$
- $N$ is engine rotational speed in rad/s ($N = \frac{\text{RPM} \cdot 2\pi}{60}$)
- $\eta_v$ is calibrated as a 2D polynomial surface:
  $$\eta_v(N, P_{\text{map}}) = a_0 + a_1 N + a_2 P_{\text{map}} + a_3 N^2 + a_4 P_{\text{map}}^2 + a_5 N P_{\text{map}}$$

### 5.3 Common Rail Fuel Metering & Injected Energy
Fuel mass flow $\dot{m}_f$ is calculated from electronic injection duration and rail pressure $P_{\text{rail}}$:
$$\dot{m}_f = N_{\text{cyl}} \cdot \frac{N}{4\pi} \cdot C_d \cdot A_{\text{nozzle}} \cdot \sqrt{2 \rho_f (P_{\text{rail}} - P_{\text{cyl}})} \cdot \Delta t_{\text{inj}}$$
Chemical energy input rate:
$$\dot{Q}_{\text{in}} = \dot{m}_f \cdot \text{LHV}_{\text{fuel}} \quad (\text{with } \text{LHV}_{\text{Jet-A1}} \approx 43.1\text{ MJ/kg})$$

### 5.4 Indicated Power, Friction, and Brake Output
Indicated power:
$$P_{\text{ind}} = \dot{Q}_{\text{in}} \cdot \eta_{\text{th}}(CR, \lambda)$$
Friction Mean Effective Pressure (Chen-Flynn friction formulation):
$$\text{FMEP} = c_0 + c_1 \cdot P_{\text{max}} + c_2 \cdot \bar{S}_p + c_3 \cdot \bar{S}_p^2$$
Where $\bar{S}_p = 2 \cdot \text{Stroke} \cdot \frac{\text{RPM}}{60}$ is mean piston speed.  
Brake power delivered to the gearbox:
$$P_{\text{brake}} = P_{\text{ind}} - \text{FMEP} \cdot V_d \cdot \frac{N}{4\pi}$$

### 5.5 Lumped-Capacitance Thermal State Equations
Cylinder head metal temperature $T_{\text{cht}}$ and engine oil temperature $T_{\text{oil}}$ are governed by coupled ordinary differential equations:
$$C_{\text{head}} \frac{dT_{\text{cht}}}{dt} = \dot{Q}_{\text{comb}\to\text{head}} - \dot{Q}_{\text{head}\to\text{coolant}} - \dot{Q}_{\text{head}\to\text{air}}$$
$$C_{\text{oil}} \frac{dT_{\text{oil}}}{dt} = \dot{Q}_{\text{friction}} + \dot{Q}_{\text{piston}\to\text{oil}} - \dot{Q}_{\text{oil}\to\text{cooler}}$$
Where:
- $\dot{Q}_{\text{head}\to\text{coolant}} = h_{\text{cool}} A_{\text{cool}} (T_{\text{cht}} - T_{\text{coolant}})$
- $\dot{Q}_{\text{oil}\to\text{cooler}} = \dot{m}_{\text{oil}} c_p \epsilon_{\text{cooler}} (T_{\text{oil}} - T_{\text{coolant\_in}})$

These physical equations generate the deterministic expectation vectors $\hat{\mathbf{y}}_{\text{physics}}$ against which telemetry residuals are computed.
