# PROJECT SPECTAR — SPEC-DOC-086
## Multi-Node Lumped-Capacitance Thermal Network Specification
**Document ID:** SPEC-DOC-086  
**Phase:** 7 (Physics-Based Aero-Piston Engine Modelling & Digital Twin Core)  
**Status:** Approved / Implemented  
**Classification:** Aerospace Propulsion Engineering Specification  
**Reference Engine:** Austro Engine AE330 / E4P (EASA TCDS E.200)

---

### 1. Overview and Thermal Modelling Objectives

In MALE UAV operation (loiter altitudes up to 18,000 ft, ambient temperatures from $-30\,^\circ\text{C}$ to $+45\,^\circ\text{C}$), thermal management represents one of the most failure-critical subsystems of turbocharged compression-ignition aero-piston engines. Uncontrolled thermal growth leads directly to piston scuffing, cylinder head micro-cracking, lubricating oil thermal breakdown, and catastrophic power loss.

`SPEC-DOC-086` defines the lumped-capacitance 3-node thermal network governing the Project SPECTAR digital twin, implemented in [thermal_model.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/thermodynamics/thermal_model.py) and [heat_balance.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/thermodynamics/heat_balance.py).

---

### 2. Lumped-Capacitance Node Definitions

The thermal model discretizes the complex 4-cylinder engine structure into three coupled thermal nodes:

| Node | Structural Element | State Variable | Thermal Capacitance $C_i$ | Physical Representation |
| :--- | :--- | :--- | :--- | :--- |
| **Node 1** | Cylinder Head Structure | $T_{\text{cht}}$ ($^\circ\text{C}$) | $C_{\text{head}} = 45,000\,\text{J/K}$ | Aluminum alloy cylinder head, valve bridges, combustion bowl |
| **Node 2** | Liquid Coolant Jacket | $T_{\text{coolant}}$ ($^\circ\text{C}$) | $C_{\text{cool}} = 60,000\,\text{J/K}$ | 50/50 Water-Glycol coolant mixture, block jacket, thermostat |
| **Node 3** | Lubricating Oil Circuit | $T_{\text{oil}}$ ($^\circ\text{C}$) | $C_{\text{oil}} = 35,000\,\text{J/K}$ | 10W-40 / 15W-40 synthetic oil sump, galleries, oil-water heat exchanger |

---

### 3. Governing Differential Equations

The dynamic energy balance for each node follows the First Law of Thermodynamics:

$$C_{\text{head}} \frac{dT_{\text{cht}}}{dt} = \dot{Q}_{\text{comb}\to\text{head}} - \dot{Q}_{\text{head}\to\text{cool}} - \dot{Q}_{\text{head}\to\text{amb}}$$

$$C_{\text{cool}} \frac{dT_{\text{coolant}}}{dt} = \dot{Q}_{\text{head}\to\text{cool}} + \dot{Q}_{\text{oil}\to\text{cool}} - \dot{Q}_{\text{rad}\to\text{amb}}$$

$$C_{\text{oil}} \frac{dT_{\text{oil}}}{dt} = \dot{Q}_{\text{fric}\to\text{oil}} + \dot{Q}_{\text{piston}\to\text{oil}} - \dot{Q}_{\text{oil}\to\text{cool}}$$

#### 3.1 Heat Source and Exchange Formulations

1. **Combustion Heat to Head:**
   $$\dot{Q}_{\text{comb}\to\text{head}} = \chi_{\text{head}} \cdot \dot{Q}_{\text{fuel}} = 0.18 \cdot (\dot{m}_{\text{fuel}} \cdot \text{LHV})$$
   where $\text{LHV} = 43.1\,\text{MJ/kg}$ (Jet A-1).

2. **Head to Coolant Heat Transfer:**
   $$\dot{Q}_{\text{head}\to\text{cool}} = G_{\text{hc}} \cdot (T_{\text{cht}} - T_{\text{coolant}})$$
   where $G_{\text{hc}} = 850.0\,\text{W/K}$ (calibrated convective conductance).

3. **Oil Heat Generation:**
   $$\dot{Q}_{\text{fric}\to\text{oil}} + \dot{Q}_{\text{piston}\to\text{oil}} = 0.75 \cdot P_{\text{friction}} + 0.04 \cdot \dot{Q}_{\text{fuel}}$$
   where $P_{\text{friction}} = T_{\text{fric}} \cdot \omega$.

4. **Oil-to-Coolant Heat Exchanger:**
   $$\dot{Q}_{\text{oil}\to\text{cool}} = G_{\text{oc}} \cdot (T_{\text{oil}} - T_{\text{coolant}})$$
   where $G_{\text{oc}} = 320.0\,\text{W/K}$ plate heat exchanger conductance.

5. **Radiator Heat Rejection:**
   $$\dot{Q}_{\text{rad}\to\text{amb}} = \alpha_{\text{thermostat}}(T_{\text{coolant}}) \cdot (U_{\text{rad}} \cdot A_{\text{rad}} \cdot f_{\text{ram}}) \cdot (T_{\text{coolant}} - T_{\text{amb}})$$
   where the thermostat opening fraction $\alpha_{\text{thermostat}}$ modulates smoothly between $75\,^\circ\text{C}$ and $90\,^\circ\text{C}$:
   $$\alpha_{\text{thermostat}} = \text{clamp}\left(\frac{T_{\text{coolant}} - 75.0}{15.0}, 0.05, 1.0\right)$$

---

### 4. Oil Pressure and Turbine Exhaust Gas Temperature (EGT)

1. **Hydrodynamic Oil Pressure:**
   $$P_{\text{oil}} = \min\left(P_{\text{relief}}, 1.35 \cdot \left(\frac{N}{1000}\right) \cdot \mu_{\text{rel}}(T_{\text{oil}})\right)$$
   where $P_{\text{relief}} = 6.0\,\text{bar}$ and $\mu_{\text{rel}} = \text{clamp}\left(1.0 + \frac{90.0 - T_{\text{oil}}}{60.0}, 0.65, 2.50\right)$.

2. **Exhaust Gas Temperature (EGT):**
   $$T_{\text{egt}} = T_{\text{amb}} + \frac{0.35 \cdot \dot{Q}_{\text{fuel}}}{\max(0.01, \dot{m}_{\text{air}} \cdot c_{p,\text{exh}})}$$
   where $c_{p,\text{exh}} = 1150\,\text{J/(kg}\cdot\text{K)}$.

---

### 5. Statutory Limits and Failure Triggers

Under EASA TCDS E.200 (Austro AE330):
- **Maximum CHT:** $250.0\,^\circ\text{C}$ (Structural aluminum softening boundary).
- **Maximum Coolant Temperature:** $105.0\,^\circ\text{C}$ (Coolant boil-off / pressure cap limit).
- **Maximum Oil Temperature:** $140.0\,^\circ\text{C}$ (Base oil cracking limit).
- **Minimum Oil Temperature for Takeoff:** $50.0\,^\circ\text{C}$ (Adequate hydrodynamic bearing film limit).
