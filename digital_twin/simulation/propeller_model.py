"""
Project SPECTAR - Propeller & Aircraft Aerodynamic Load Model
Phase 4: Physics-Based Engine Simulation Foundation

Models propeller power absorption, reduction gearbox kinematics (1:1.69),
airframe drag in level flight, required power demand, and surplus power reserve.
"""

from typing import Dict, Any, Optional
import numpy as np
from digital_twin.simulation.reference_engine import ReferenceEngineAE330


class PropellerModel:
    """Calculates propeller load torque opposing the crankshaft and aircraft level flight power demand."""

    def __init__(self, engine: Optional[ReferenceEngineAE330] = None):
        self.engine = engine or ReferenceEngineAE330()
        self.eta_propeller = 0.84  # MT-Propeller 3-blade composite propeller propulsive efficiency
        self.g0 = 9.80665

    def compute_propeller_load(
        self,
        crank_rpm: float,
        p_brake_w: float,
        rho_amb_kg_m3: float,
        airspeed_mps: float,
    ) -> Dict[str, float]:
        """
        Calculates propeller rotational speed, absorbed power, and opposing torque at the crankshaft.

        Args:
            crank_rpm: Engine crankshaft speed in RPM.
            p_brake_w: Brake power delivered by engine in Watts.
            rho_amb_kg_m3: Ambient air density in kg/m^3.
            airspeed_mps: True airspeed in m/s.
        """
        rpm = max(100.0, crank_rpm)
        omega_crank = rpm * (2.0 * np.pi / 60.0)

        # Propeller speed through 1.69 reduction gearbox
        prop_rpm = rpm / self.engine.gearbox_ratio
        prop_rev_per_s = prop_rpm / 60.0

        # Propeller advance ratio J = V / (n * D)
        j_advance = airspeed_mps / max(1.0, prop_rev_per_s * self.engine.propeller_diameter_m)

        # In a constant-speed governor, the governor modulates blade pitch to absorb
        # the engine's available power at the commanded governor RPM set-point
        # Power absorbed by prop matches engine output in steady-state
        p_prop_w = max(0.0, p_brake_w)

        # Opposing torque on the crankshaft: T_load = P_prop / omega_crank
        t_load_crank_nm = p_prop_w / omega_crank

        # Propeller thrust generation: T_thrust = (P_prop * eta_prop) / V
        v_eff = max(10.0, airspeed_mps)
        thrust_n = (p_prop_w * self.eta_propeller) / v_eff

        return {
            "propeller_rpm": prop_rpm,
            "advance_ratio_j": j_advance,
            "propeller_power_w": p_prop_w,
            "propeller_power_hp": p_prop_w / 745.699872,
            "crank_load_torque_nm": t_load_crank_nm,
            "thrust_newtons": thrust_n,
        }

    def compute_aircraft_power_demand(
        self,
        airspeed_mps: float,
        altitude_m: float,
        rho_amb_kg_m3: float,
        p_brake_w: float,
    ) -> Dict[str, float]:
        """
        Calculates level flight power requirement (parasite + induced drag) and power reserve.

        Args:
            airspeed_mps: True airspeed in m/s.
            altitude_m: Geometric altitude in meters.
            rho_amb_kg_m3: Ambient air density in kg/m^3.
            p_brake_w: Current engine brake power in Watts.
        """
        v = max(15.0, airspeed_mps)
        rho = max(0.2, rho_amb_kg_m3)
        m = self.engine.aircraft_mass_kg
        s = self.engine.wing_area_m2
        ar = self.engine.aspect_ratio
        cd0 = self.engine.cd0
        e = self.engine.oswald_e

        # 1. Parasite drag: D_0 = 0.5 * rho * V^2 * S * CD0
        d_parasite_n = 0.5 * rho * (v ** 2) * s * cd0

        # 2. Induced drag: D_i = 2 * (m * g)^2 / (rho * V^2 * S * pi * AR * e)
        weight_n = m * self.g0
        d_induced_n = (2.0 * (weight_n ** 2)) / (rho * (v ** 2) * s * np.pi * ar * e)

        # Total aerodynamic drag in level unaccelerated flight
        total_drag_n = d_parasite_n + d_induced_n

        # Required shaft brake power to overcome drag: P_req = (D * V) / eta_prop
        p_req_w = (total_drag_n * v) / self.eta_propeller
        p_req_kw = p_req_w / 1000.0

        # Power reserve: P_reserve = P_brake - P_req
        p_reserve_w = p_brake_w - p_req_w
        p_reserve_kw = p_reserve_w / 1000.0

        # Maximum possible climb rate: V_c = (P_reserve * eta_prop) / (m * g)
        climb_rate_mps = (max(0.0, p_reserve_w) * self.eta_propeller) / weight_n
        climb_rate_fpm = climb_rate_mps * 196.85  # Feet per minute

        return {
            "parasite_drag_n": d_parasite_n,
            "induced_drag_n": d_induced_n,
            "total_drag_n": total_drag_n,
            "power_required_w": p_req_w,
            "power_required_kw": p_req_kw,
            "power_reserve_kw": p_reserve_kw,
            "max_climb_rate_mps": climb_rate_mps,
            "max_climb_rate_fpm": climb_rate_fpm,
        }
