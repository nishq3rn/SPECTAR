"""
Project SPECTAR - Reference Engine Definition Module
Phase 4: Physics-Based Engine Simulation Foundation

Encapsulates the verified engineering specifications, geometry, thermodynamic parameters,
and certified operational redlines for the primary baseline engine:
Austro Engine E4P (sales name AE330), certified under EASA TCDS E.200 Issue 12.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any


@dataclass(frozen=True)
class ReferenceEngineAE330:
    """Verified specifications and calibrated parameters for the Austro Engine E4P / AE330."""

    # 1. Physical Architecture & Geometry
    name: str = "Austro Engine E4P / AE330"
    certification_basis: str = "EASA TCDS E.200 Issue 12"
    architecture: str = "In-line 4-cylinder, 4-stroke, liquid-cooled, DOHC 16-valve"
    combustion_cycle: str = "Compression Ignition (Diesel)"
    aspiration: str = "Turbocharged with Charge Air Cooler (Intercooler)"
    num_cylinders: int = 4
    bore_m: float = 0.083  # 83.0 mm
    stroke_m: float = 0.092  # 92.0 mm
    displacement_m3: float = 1.991e-3  # 1991 cm3
    compression_ratio: float = 18.0
    gearbox_ratio: float = 1.69  # Crankshaft to propeller shaft

    # 2. Ratings & Operating Limitations
    takeoff_power_w: float = 132000.0  # 132 kW / 177 hp
    takeoff_rpm: float = 3880.0  # 2300 prop RPM
    max_continuous_power_w: float = 126000.0  # 126 kW / 169 hp
    max_continuous_rpm: float = 3880.0
    idle_rpm: float = 890.0
    max_overspeed_rpm: float = 4200.0
    takeoff_torque_nm: float = 324.9  # 550 N.m at prop shaft

    # 3. Certified Thermal and Pressure Redlines
    oil_temp_max_c: float = 139.0  # 412.15 K
    oil_temp_min_takeoff_c: float = 50.0
    oil_press_min_bar: float = 2.5  # 2.5 bar at continuous
    oil_press_max_bar: float = 6.5  # 6.5 bar
    oil_press_idle_min_bar: float = 1.0
    coolant_temp_max_c: float = 100.0  # 373.15 K
    egt_max_c: float = 850.0  # 1123.15 K (turbine inlet limit)
    cht_max_c: float = 250.0  # 523.15 K (head metal strength limit)

    # 4. Fuel & Combustion Properties
    fuel_type: str = "Jet A-1 / Jet A (ASTM D1655)"
    fuel_lhv_j_per_kg: float = 43.1e6  # 43.1 MJ/kg
    stoichiometric_afr: float = 14.7  # Kerosene stoichiometric ratio
    fuel_density_kg_m3: float = 800.0  # Nominal at 15 C
    u_f_max_mg: float = 67.4  # Max injected fuel mass per cylinder per cycle at rated takeoff
    injector_flow_g_per_s: float = 17.0  # Common-rail solenoid at 1600 bar

    # 5. Intake & Manifold Dynamics
    v_im_m3: float = 3.0e-3  # Intake manifold + intercooler piping volume (approx 18 ms filling)
    v_em_m3: float = 1.0e-3  # Exhaust manifold runner volume
    c_vol: List[float] = field(default_factory=lambda: [6.0e-5, -0.0125, 1.1400])
    eta_vol_max: float = 0.98

    # 6. Friction & Mechanical Losses
    # FMEP in bar as quadratic in crank speed (thousands of RPM): c_fr[0]*N^2 + c_fr[1]*N + c_fr[2]
    c_fr: List[float] = field(default_factory=lambda: [0.07822, 0.12178, 0.5500])

    # 7. Rotating Inertias
    crankshaft_inertia_kg_m2: float = 0.18
    propeller_inertia_kg_m2: float = 0.85
    turbo_inertia_kg_m2: float = 1.2e-5

    # 8. Thermal Masses & Heat Capacitances
    head_mass_kg: float = 18.0
    head_cp_j_per_kg_k: float = 900.0  # Aluminium alloy
    coolant_mass_kg: float = 7.5
    coolant_cp_j_per_kg_k: float = 3800.0  # 50/50 Water-Glycol
    oil_mass_kg: float = 6.0  # Sump capacity
    oil_cp_j_per_kg_k: float = 2000.0  # Synthetic aero diesel oil

    # 9. Aircraft Airframe Baseline (MALE UAV / DA42 MPP Class)
    aircraft_mass_kg: float = 1800.0
    wing_area_m2: float = 16.29
    aspect_ratio: float = 10.0
    cd0: float = 0.024
    oswald_e: float = 0.82
    propeller_diameter_m: float = 1.90
