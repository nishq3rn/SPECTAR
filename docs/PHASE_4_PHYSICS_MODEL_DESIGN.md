# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Phase 4 Deliverable 4: Physics-Based Mean Value Engine Model (MVEM) Design
**Document ID:** `SPEC-DOC-045`  
**Classification:** Proprietary / Aerospace Propulsion Engineering  
**Reference Engine:** Austro Engine AE330 (E4P-C) Common-Rail Turbocharged Aero-Diesel  
**Status:** Approved / Model Implemented

---

### 1. Executive Summary & Architectural Overview

The SPECTAR Physics-Based Engine Model is a zero-dimensional Mean Value Engine Model (MVEM) designed according to first-principles thermodynamics, gas dynamics, and rigid-body mechanics. Its core mission is to bridge critical telemetry gaps identified in Phase 2 and Phase 3 audits by generating physically authentic, continuous engine states and sensor observations across the full operational flight envelope of Medium Altitude Long Endurance (MALE) UAVs.

The simulation architecture decomposes the aero-piston propulsion system into eight coupled, modular submodels:
1. **Atmospheric Environment Model (ISA 1976):** Solves geopotential altitude lapse, static pressure, temperature deviation ($\Delta T_{\text{ISA}}$), and air density.
2. **Induction & Turbocharging Model:** Solves intake restriction, compressor pressure ratio, Charge Air Cooler (CAC) heat transfer, and speed-density Mass Air Flow (MAF).
3. **Common-Rail Combustion Model:** Computes injection mass, excess air ratio ($\lambda$), indicated thermal efficiency ($\eta_{\text{ind}}$), Indicated Mean Effective Pressure (IMEP), and indicated torque.
4. **Mechanical & Pumping Friction Model:** Evaluates Heywood quadratic hydrodynamic/boundary friction (FMEP), pumping work (PMEP), brake torque, shaft brake power, and Brake Specific Fuel Consumption (BSFC).
5. **Multi-Node Thermal Model:** Lumped-capacitance differential equations governing Cylinder Head Temperature (CHT), liquid coolant jacket with ram-air radiator dissipation, and sump/bearing oil thermal state.
6. **Lubrication Hydraulics Model:** Positive-displacement pump flow, Vogel dynamic oil viscosity, Hagen-Poiseuille bearing resistance, and spring-loaded pressure relief valve regulation.
7. **Propeller & Aircraft Performance Model:** Gearbox speed reduction (1:1.69), constant-speed propeller power absorption, and aircraft level flight drag and power reserve.
8. **Transducer & Sensor Observation Model:** Transducer noise, ADC quantization, calibration drift, and ground-truth state retention.

```mermaid
flowchart TD
    Atmosphere["ISA 1976 Atmosphere Model<br/>(P_amb, T_amb, rho_amb)"] --> Intake["Induction & Turbo Model<br/>(P_comp, CAC Cooling, eta_vol, MAF)"]
    Throttle["Throttle Command / FADEC"] --> Intake
    Throttle --> Combustion["Common-Rail Combustion Model<br/>(u_f, Fuel Flow, lambda, IMEP, T_ind)"]
    Intake --> Combustion
    Combustion --> Friction["Friction & Pumping Model<br/>(FMEP, PMEP, Brake Torque, P_brake)"]
    Friction --> Dynamics["Rotational Dynamics & Governor<br/>d(omega)/dt = (T_brake - T_load)/J"]
    Dynamics --> Propeller["Propeller & Airframe Model<br/>(P_prop, Thrust, P_req, Power Reserve)"]
    Dynamics --> Thermal["Multi-Node Thermal Model<br/>(CHT, Coolant, Oil, EGT ODEs)"]
    Combustion --> Thermal
    Thermal --> Lubrication["Lubrication Hydraulics Model<br/>(Viscosity mu(T), Oil Pressure)"]
    Lubrication --> Dynamics
```

---

### 2. Atmospheric Environment Submodel (ISA 1976)

The environmental solver implements the ICAO / U.S. Standard Atmosphere 1976 up to 11,000 meters (Troposphere):

#### 2.1 Temperature Lapse Rate
In the troposphere ($h \le 11,000\,\text{m}$), temperature decreases linearly at $L = 6.5\,\text{K/km}$:
$$T_{\text{ISA}}(h) = T_0 - L \cdot h$$
where $T_0 = 288.15\,\text{K}$ ($15.0\,^\circ\text{C}$). The ambient outside air temperature accounts for hot/cold day operational offsets:
$$T_{\text{amb}}(h) = T_{\text{ISA}}(h) + \Delta T_{\text{ISA}}$$

#### 2.2 Barometric Pressure
Static barometric pressure is governed by the hydrostatic equation and ideal gas law:
$$P_{\text{amb}}(h) = P_0 \left( 1 - \frac{L \cdot h}{T_0} \right)^{\frac{g_0}{R_{\text{spec}} L}}$$
where $P_0 = 101,325\,\text{Pa}$, $g_0 = 9.80665\,\text{m/s}^2$, and $R_{\text{spec}} = 287.058\,\text{J/(kg}\cdot\text{K)}$.

#### 2.3 Air Density & Dynamic Viscosity
Air density is evaluated directly via the equation of state:
$$\rho_{\text{amb}} = \frac{P_{\text{amb}}}{R_{\text{spec}} T_{\text{amb}}}$$
Dynamic viscosity $\mu_{\text{air}}$ follows Sutherland's empirical formula:
$$\mu_{\text{air}}(T) = \mu_0 \left( \frac{T_{\text{amb}}}{T_0} \right)^{3/2} \frac{T_0 + S}{T_{\text{amb}} + S}$$
where $\mu_0 = 1.716 \times 10^{-5}\,\text{Pa}\cdot\text{s}$ and Sutherland constant $S = 110.4\,\text{K}$.

---

### 3. Induction & Turbocharging Submodel

The Austro Engine AE330 utilizes a variable-geometry turbocharger (VGT) coupled with an air-to-air charge air cooler (CAC) to maintain full rated power (132 kW) up to a critical altitude of $3,352\,\text{m}$ ($11,000\,\text{ft}$).

#### 3.1 Air Filter & Intake Restriction
The pressure entering the turbocharger compressor reflects ambient pressure minus air intake induction duct and air filter losses:
$$P_{\text{comp,in}} = P_{\text{amb}} - \Delta P_{\text{filter}}$$
$$\Delta P_{\text{filter}} = \Delta P_{\text{clean}} + \Delta P_{\text{restriction}}$$
where nominal clean filter drop $\Delta P_{\text{clean}} = 1.5\,\text{kPa}$, and $\Delta P_{\text{restriction}}$ models particulate clogging or intake icing.

#### 3.2 Compressor Pressure Ratio & Boost Regulation
The FADEC schedules target Manifold Absolute Pressure (MAP) based on throttle lever demand $u_{\text{th}} \in [0, 1]$ and crankshaft rotational speed $N$:
$$\text{MAP}_{\text{target}} = 1.0 + \left[ 2.10 \cdot u_{\text{th}} \cdot \sqrt{\frac{N - N_{\text{idle}}}{N_{\text{rated}} - N_{\text{idle}}}} \right] \cdot f_{\text{alt}}(h)$$
where $f_{\text{alt}}(h) = 1.0$ for $h \le 3,352\,\text{m}$, and decays exponentially above critical altitude. The compressor pressure ratio is capped at $\pi_{c,\max} = 3.25$ to prevent aerodynamic choking and overspeed.

#### 3.3 Compressor Discharge Temperature
The isentropic thermodynamic compression process yields:
$$T_{\text{comp,out}} = T_{\text{amb}} \left[ 1 + \frac{\pi_c^{\frac{\gamma - 1}{\gamma}} - 1}{\eta_c} \right]$$
where $\gamma = 1.40$ (ratio of specific heats) and compressor isentropic efficiency $\eta_c = 0.74$.

#### 3.4 Charge Air Cooler (CAC / Intercooler) Heat Rejection
The intercooler cools the compressed air charge towards ambient outside air:
$$T_{\text{im}} = T_{\text{comp,out}} - \epsilon_{\text{cac}} \left( T_{\text{comp,out}} - T_{\text{amb}} \right)$$
where nominal CAC thermal effectiveness $\epsilon_{\text{cac}} = 0.78$, degraded under intercooler fouling.

#### 3.5 Speed-Density Volumetric Efficiency & Mass Air Flow (MAF)
Volumetric efficiency $\eta_{\text{vol}}$ is computed via Wahlström & Eriksson speed-density correlation:
$$\eta_{\text{vol}} = c_1 \sqrt{P_{\text{im}}} + c_2 \sqrt{N} + c_3$$
Mass air flow rate entering the engine cylinders is calculated from intake manifold charge density $\rho_{\text{im}} = P_{\text{im}} / (R_{\text{spec}} T_{\text{im}})$:
$$\dot{m}_{\text{air}} = \rho_{\text{im}} \cdot \left( \frac{V_d \cdot N}{120} \right) \cdot \eta_{\text{vol}}$$
where displacement volume $V_d = 0.001991\,\text{m}^3$.

---

### 4. Common-Rail Combustion & Indicated Work Submodel

#### 4.1 Fuel Injection Quantity & Mass Flow Rate
The high-pressure Bosch common-rail injection system delivers fuel mass per cylinder per cycle $u_f$ scheduled between $8.0\,\text{mg}$ (idle) and $67.4\,\text{mg}$ (takeoff):
$$u_{f,i} = \left[ u_{f,\min} + u_{\text{th}} \cdot (u_{f,\max} - u_{f,\min}) \right] \cdot s_{\text{inj},i}$$
where $s_{\text{inj},i}$ represents the nozzle flow health scale of cylinder $i$ ($1.0 = \text{healthy}$, $< 1.0 = \text{coked}$).
Total engine fuel mass consumption rate:
$$\dot{m}_{\text{fuel}} = \sum_{i=1}^{4} u_{f,i} \times 10^{-6} \times \left( \frac{N}{120} \right)$$
Volumetric fuel consumption rate in liters per hour:
$$\dot{V}_{\text{fuel}} = \left( \frac{\dot{m}_{\text{fuel}}}{\rho_{\text{fuel}}} \right) \cdot 3.6 \times 10^6 \quad [\text{L/h}]$$
where Jet A-1 density $\rho_{\text{fuel}} = 800.0\,\text{kg/m}^3$.

#### 4.2 Excess Air Ratio ($\lambda$)
Diesel combustion operates exclusively lean:
$$\lambda = \frac{\dot{m}_{\text{air}}}{\text{AFR}_{\text{stoich}} \cdot \dot{m}_{\text{fuel}}}$$
where stoichiometric air-fuel ratio $\text{AFR}_{\text{stoich}} = 14.7$. Under full rated load, $\lambda \approx 1.25$ to $1.35$; under cruise and loiter, $\lambda \approx 1.80$ to $2.40$.

#### 4.3 Indicated Thermal Efficiency & Torque
Indicated gross thermal efficiency $\eta_{\text{ig}}$ follows Heywood's fuel-air equivalence correlation:
$$\eta_{\text{ig}} = \eta_{\text{ig,peak}} - k_\phi \left( \frac{1}{\lambda} - \phi_{\text{opt}} \right)^2$$
where $\eta_{\text{ig,peak}} = 0.44$, $\phi_{\text{opt}} = 0.65$, and $k_\phi = 0.15$.
Indicated mechanical work and torque:
$$P_{\text{ind},i} = \dot{m}_{\text{fuel},i} \cdot Q_{\text{LHV}} \cdot \eta_{\text{ig}} \cdot \eta_{\text{comb},i}$$
$$T_{\text{ind},i} = \frac{P_{\text{ind},i}}{\omega} \quad \text{where } \omega = \frac{2\pi N}{60}$$
$$T_{\text{ind,total}} = \sum_{i=1}^{4} T_{\text{ind},i}$$
where Jet A-1 Lower Heating Value $Q_{\text{LHV}} = 43.1 \times 10^6\,\text{J/kg}$.

---

### 5. Mechanical Friction & Shaft Brake Power Submodel

#### 5.1 Heywood Quadratic Friction Mean Effective Pressure (FMEP)
Mechanical friction losses (bearings, piston skirts, rings, valvetrain) are modeled as a quadratic function of crank rotational speed:
$$\text{FMEP} = c_{\text{fr},1} \left( \frac{N}{1000} \right)^2 + c_{\text{fr},2} \left( \frac{N}{1000} \right) + c_{\text{fr},3} \quad [\text{bar}]$$
Empirical coefficients calibrated for the OM640/AE330 block:
- $c_{\text{fr},1} = 0.07822$
- $c_{\text{fr},2} = 0.12178$
- $c_{\text{fr},3} = 0.55000$

Friction torque opposing the crankshaft:
$$T_{\text{fric}} = \frac{\text{FMEP} \times 10^5 \cdot V_d}{4\pi}$$

#### 5.2 Pumping Mean Effective Pressure (PMEP)
Pumping work represents the gas exchange work during exhaust and intake strokes:
$$\text{PMEP} = \max(0, P_{\text{em}} - P_{\text{im}}) \quad [\text{bar}]$$
$$T_{\text{pump}} = \frac{\text{PMEP} \times 10^5 \cdot V_d}{4\pi}$$

#### 5.3 Net Flywheel Brake Torque & Shaft Power
Net usable mechanical brake torque delivered to the gearbox:
$$T_{\text{brake}} = \max\left( 0, T_{\text{ind,total}} - T_{\text{fric}} - T_{\text{pump}} \right)$$
Shaft brake power:
$$P_{\text{brake}} = T_{\text{brake}} \cdot \omega \quad [\text{W}]$$
Brake Specific Fuel Consumption:
$$\text{BSFC} = \frac{\dot{m}_{\text{fuel}} \times 3.6 \times 10^6}{P_{\text{brake}} / 1000} \quad [\text{g/kWh}]$$

---

### 6. Multi-Node Thermal Submodel

The thermal model tracks four interdependent temperatures using a lumped-capacitance network:

```mermaid
flowchart LR
    Combustion["Combustion Heat"] --> Head["Cylinder Head (M_head * c_p)<br/>T_cht"]
    Head -->|Conduction| Coolant["Coolant Jacket (M_cool * c_p)<br/>T_cool"]
    Coolant -->|Radiator Duct| AmbientAir["Ram Air Heat Rejection<br/>T_amb"]
    FrictionHeat["Friction Work"] --> Oil["Oil Gallery & Sump<br/>T_oil"]
    Oil -->|Oil-Water Cooler| Coolant
```

#### 6.1 Cylinder Head Temperature (CHT) ODE
$$M_{\text{head}} c_{p,\text{head}} \frac{dT_{\text{cht}}}{dt} = \dot{Q}_{\text{comb}\to\text{head}} - \dot{Q}_{\text{head}\to\text{cool}}$$
where:
$$\dot{Q}_{\text{comb}\to\text{head}} = k_{\text{comb}} \cdot \left( \frac{P_{\text{brake}}}{P_{\text{max}}} \right) \cdot \left( T_{\text{egt}} - T_{\text{cht}} \right)$$
$$\dot{Q}_{\text{head}\to\text{cool}} = k_{\text{hc}} \cdot (1 - f_{\text{leak}}) \cdot \left( T_{\text{cht}} - T_{\text{cool}} \right)$$

#### 6.2 Coolant Jacket Temperature ODE
$$M_{\text{cool}} c_{p,\text{cool}} (1 - f_{\text{leak}}) \frac{dT_{\text{cool}}}{dt} = \dot{Q}_{\text{head}\to\text{cool}} + \dot{Q}_{\text{oil}\to\text{cool}} - \dot{Q}_{\text{radiator}}$$
Heat rejected through the aircraft radiator:
$$\dot{Q}_{\text{radiator}} = \alpha_{\text{thermo}} \cdot \epsilon_{\text{rad}} \cdot (1 - f_{\text{foul}}) \cdot \dot{m}_{\text{ram}} \cdot c_{p,\text{air}} \cdot (T_{\text{cool}} - T_{\text{amb}})$$
where thermostat opening fraction $\alpha_{\text{thermo}}$ modulates between $80\,^\circ\text{C}$ and $90\,^\circ\text{C}$.

#### 6.3 Lubrication Oil Temperature ODE
$$M_{\text{oil}} c_{p,\text{oil}} \frac{dT_{\text{oil}}}{dt} = \dot{Q}_{\text{fric}\to\text{oil}} - \dot{Q}_{\text{oil}\to\text{cool}}$$
where friction heat input $\dot{Q}_{\text{fric}\to\text{oil}} = 0.70 \cdot P_{\text{fric}}$, and oil-water heat exchanger dissipation $\dot{Q}_{\text{oil}\to\text{cool}} = k_{\text{oc}} (T_{\text{oil}} - T_{\text{cool}})$.

#### 6.4 Exhaust Gas Temperature (EGT) Algebraic Formulation
Steady-state per-cylinder EGT is computed from manifold air temperature, stoichiometric combustion energy release, and cylinder combustion efficiency:
$$T_{\text{egt},i} = T_{\text{im}} + \Delta T_{\text{comb,base}} \cdot \left( \frac{1.30}{\lambda_i} \right) \cdot \eta_{\text{comb},i} \cdot \left( \frac{P_{\text{brake}}}{P_{\text{max}}} \right)^{0.35}$$

---

### 7. Lubrication Hydraulics Submodel

#### 7.1 Vogel Oil Dynamic Viscosity
Viscosity of SAE 5W-40 aero diesel oil varies nonlinearly with oil temperature $T_{\text{oil}}$:
$$\mu_{\text{oil}}(T) = A \cdot \exp\left( \frac{B}{T_{\text{oil,K}} - C} \right) \quad [\text{Pa}\cdot\text{s}]$$
where $A = 0.00018\,\text{Pa}\cdot\text{s}$, $B = 850.0\,\text{K}$, and $C = 180.0\,\text{K}$.

#### 7.2 Pump Delivery & Gallery Pressure Regulation
Volumetric flow delivered by the positive-displacement gear pump:
$$\dot{V}_{\text{pump}} = V_{\text{disp,pump}} \cdot \left( \frac{N}{60} \right) \cdot (1 - f_{\text{loss}})$$
Unregulated gallery pressure across bearing hydrodynamic clearances (Hagen-Poiseuille resistance):
$$P_{\text{unreg}} = R_{\text{bearings}} \cdot \mu_{\text{oil}} \cdot \dot{V}_{\text{pump}} \quad [\text{Pa}]$$
where $R_{\text{bearings}} = 4.5 \times 10^{10}\,\text{m}^{-3}$.
When $P_{\text{unreg}} > P_{\text{crack}} = 6.2\,\text{bar}$, the spring-loaded relief valve bypasses oil back to the sump:
$$P_{\text{oil,regulated}} = P_{\text{crack}} + 0.15 \ln\left( 1 + \max(0, P_{\text{unreg}} - P_{\text{crack}}) \right)$$
Under relief valve failure (stuck open), pressure collapses to $\sim 1.2\,\text{bar}$.

---

### 8. Propeller & Aircraft Aerodynamic Load Submodel

#### 8.1 Gearbox Speed Reduction & Advance Ratio
The AE330 spur gearbox features an integrated torsional damper and a $1:1.69$ reduction ratio:
$$N_{\text{prop}} = \frac{N_{\text{crank}}}{1.69}$$
Propeller advance ratio:
$$J = \frac{V_{\text{tas}}}{(N_{\text{prop}} / 60) \cdot D_{\text{prop}}}$$
where $D_{\text{prop}} = 1.90\,\text{m}$.

#### 8.2 Aircraft Drag & Level Flight Power Demand
Total aerodynamic drag of the MALE UAV in level unaccelerated flight:
$$D_{\text{total}} = D_{\text{parasite}} + D_{\text{induced}} = \frac{1}{2} \rho_{\text{amb}} V_{\text{tas}}^2 S \cdot C_{D0} + \frac{2 (m g_0)^2}{\rho_{\text{amb}} V_{\text{tas}}^2 S \cdot \pi \text{AR} e}$$
Level flight power demand at the propeller shaft:
$$P_{\text{req}} = \frac{D_{\text{total}} \cdot V_{\text{tas}}}{\eta_{\text{prop}}}$$
where propeller propulsive efficiency $\eta_{\text{prop}} = 0.84$.

#### 8.3 Power Reserve & Climb Reachability
$$P_{\text{reserve}} = P_{\text{brake}} - P_{\text{req}}$$
Maximum achievable rate of climb:
$$\text{RoC} = \frac{\max(0, P_{\text{reserve}}) \cdot \eta_{\text{prop}}}{m \cdot g_0} \quad [\text{m/s}]$$

---

### 9. Submodel Coupling & Numerical Consistency

All submodels are coupled in `digital_twin/simulation/engine_dynamics.py` and integrated forward in time using stabilized numerical schemes. Ground-truth physical variables and sensor observations are strictly segregated, ensuring absolute mathematical traceability and energy conservation.
