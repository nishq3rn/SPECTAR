"""
Project SPECTAR - Continuous-Time Dynamic Engine Simulation Core
Phase 4: Physics-Based Engine Simulation Foundation

Integrates differential equations of motion for crankshaft angular acceleration,
intake manifold filling dynamics, lumped structural heat transfer, and lubrication hydraulic flow.
Provides stable numerical ODE integration across startup, transient load steps, and high-altitude flight.
"""

from typing import Dict, Any, List, Optional, Tuple
import numpy as np

from digital_twin.simulation.reference_engine import ReferenceEngineAE330
from digital_twin.simulation.atmosphere_model import ISAAtmosphereModel
from digital_twin.simulation.intake_model import IntakeModel
from digital_twin.simulation.combustion_model import CombustionModel
from digital_twin.simulation.friction_model import FrictionModel
from digital_twin.simulation.thermal_model import ThermalModel
from digital_twin.simulation.lubrication_model import LubricationModel
from digital_twin.simulation.propeller_model import PropellerModel
from digital_twin.simulation.fault_models import FaultInjectionEngine, FaultConfig
from digital_twin.simulation.sensor_models import SensorMeasurementModel


class EngineDynamicSimulator:
    """Master continuous-time dynamic physics simulator for the Austro AE330 aero-diesel propulsion system."""

    def __init__(
        self,
        engine: Optional[ReferenceEngineAE330] = None,
        fault_engine: Optional[FaultInjectionEngine] = None,
        delta_t_isa_k: float = 0.0,
        random_seed: int = 42,
    ):
        self.engine = engine or ReferenceEngineAE330()
        self.fault_engine = fault_engine or FaultInjectionEngine()
        self.atmosphere = ISAAtmosphereModel(delta_t_isa_k=delta_t_isa_k)
        self.intake = IntakeModel(self.engine)
        self.combustion = CombustionModel(self.engine)
        self.friction = FrictionModel(self.engine)
        self.thermal = ThermalModel(self.engine)
        self.lubrication = LubricationModel(self.engine)
        self.propeller = PropellerModel(self.engine)
        self.sensor_model = SensorMeasurementModel(random_seed=random_seed)

        # Total rotational inertia reflected to crankshaft (kg*m^2)
        # J_tot = J_crank + J_prop / (i_gb^2)
        self.j_total_crank = self.engine.crankshaft_inertia_kg_m2 + self.engine.propeller_inertia_kg_m2 / (
            self.engine.gearbox_ratio ** 2
        )

        # Internal Continuous State Vector [omega, t_cht_k, t_cool_k, t_oil_k, current_time_sec]
        self.time_sec: float = 0.0
        self.crank_rpm: float = self.engine.idle_rpm
        self.omega_rad_s: float = self.engine.idle_rpm * (2.0 * np.pi / 60.0)
        self.t_cht_k: float = 380.0  # ~ 107 °C warm idle
        self.t_cool_k: float = 358.15  # ~ 85 °C nominal coolant
        self.t_oil_k: float = 363.15  # ~ 90 °C nominal oil

    def set_settled_operating_point(
        self,
        altitude_m: float,
        airspeed_mps: float,
        throttle_pct: float,
        target_rpm: Optional[float] = None,
    ):
        """Initializes internal states to settled steady-state equilibrium for the given flight condition."""
        if target_rpm is not None:
            self.crank_rpm = float(target_rpm)
        else:
            th = np.clip(throttle_pct / 100.0, 0.0, 1.0)
            self.crank_rpm = self.engine.idle_rpm + (self.engine.takeoff_rpm - self.engine.idle_rpm) * (th ** 0.5)

        self.omega_rad_s = self.crank_rpm * (2.0 * np.pi / 60.0)

        # Pre-settle thermal states according to load
        th_ratio = throttle_pct / 100.0
        self.t_cht_k = 380.0 + 90.0 * th_ratio  # 107 °C to 197 °C
        self.t_cool_k = 355.0 + 15.0 * th_ratio  # 82 °C to 97 °C
        self.t_oil_k = 355.0 + 25.0 * th_ratio  # 82 °C to 107 °C

    def step(
        self,
        dt_sec: float,
        altitude_m: float,
        airspeed_mps: float,
        throttle_pct: float,
    ) -> Tuple[Dict[str, float], Dict[str, float], Dict[str, Any]]:
        """
        Executes one numerical time integration step of the continuous dynamic physics model.

        Returns:
            Tuple of (ground_truth_states, noisy_observed_measurements, metadata)
        """
        dt = max(0.001, float(dt_sec))

        # 1. Evaluate environmental atmosphere
        amb = self.atmosphere.evaluate(altitude_m)

        # 2. Get active physical fault multipliers
        fault_phys = self.fault_engine.get_physical_fault_parameters(self.time_sec)

        # 3. Induction submodel
        induction = self.intake.evaluate_induction(
            ambient_state=amb,
            crank_rpm=self.crank_rpm,
            throttle_pct=throttle_pct,
            intake_restriction_bar=fault_phys["intake_restriction_bar"],
            intercooler_fouling_factor=fault_phys["intercooler_fouling"],
        )

        # 4. Combustion submodel
        comb = self.combustion.evaluate_combustion(
            m_dot_air_kg_s=induction["mass_air_flow_kg_s"],
            crank_rpm=self.crank_rpm,
            throttle_pct=throttle_pct,
            injector_scales=fault_phys["injector_scales"],
            combustion_efficiencies=fault_phys["combustion_efficiencies"],
        )

        # 5. Friction and net brake output
        brake = self.friction.evaluate_brake_output(
            indicated_torque_nm=comb["indicated_torque_nm"],
            crank_rpm=self.crank_rpm,
            p_im_bar=induction["manifold_pressure_bar"],
            p_em_bar=induction["manifold_pressure_bar"] + 0.20,  # Exhaust manifold pressure
            fuel_mass_flow_kg_s=comb["fuel_mass_flow_kg_s"],
        )

        # 6. Propeller load & aircraft aerodynamic interaction
        prop = self.propeller.compute_propeller_load(
            crank_rpm=self.crank_rpm,
            p_brake_w=brake["brake_power_w"],
            rho_amb_kg_m3=amb["air_density_kg_m3"],
            airspeed_mps=airspeed_mps,
        )

        ac_power = self.propeller.compute_aircraft_power_demand(
            airspeed_mps=airspeed_mps,
            altitude_m=altitude_m,
            rho_amb_kg_m3=amb["air_density_kg_m3"],
            p_brake_w=brake["brake_power_w"],
        )

        # 7. Thermal submodel & derivative evaluation
        egt_states = self.thermal.compute_steady_egt(
            t_im_k=induction["manifold_temp_k"],
            lambda_val=comb["lambda_ratio"],
            p_brake_kw=brake["brake_power_kw"],
            cyl_lambdas=comb["cyl_lambdas"],
            combustion_efficiencies=fault_phys["combustion_efficiencies"],
        )

        thermal_derivs = self.thermal.compute_thermal_derivatives(
            t_cht_k=self.t_cht_k,
            t_cool_k=self.t_cool_k,
            t_oil_k=self.t_oil_k,
            t_amb_k=amb["ambient_temp_k"],
            airspeed_mps=airspeed_mps,
            air_density_kg_m3=amb["air_density_kg_m3"],
            p_brake_kw=brake["brake_power_kw"],
            p_fric_w=brake["friction_torque_nm"] * self.omega_rad_s,
            avg_egt_k=egt_states["avg_egt_k"],
            radiator_fouling_factor=fault_phys["radiator_fouling_factor"],
            coolant_leak_factor=fault_phys["coolant_leak_factor"],
        )

        # 8. Lubrication submodel
        lub = self.lubrication.evaluate_lubrication(
            crank_rpm=self.crank_rpm,
            t_oil_k=self.t_oil_k,
            oil_loss_factor=fault_phys["oil_loss_factor"],
            relief_valve_stuck_open=fault_phys["relief_valve_stuck"],
        )

        # 9. Dynamic integration (Forward Euler with physical damping)
        # Rotational acceleration: d(omega)/dt = (T_brake - T_load) / J
        # In a constant-speed governed propeller, the propeller governor maintains
        # target RPM by matching load torque to net brake torque with small lag:
        th_ratio = throttle_pct / 100.0
        gov_target_rpm = self.engine.idle_rpm + (self.engine.takeoff_rpm - self.engine.idle_rpm) * (th_ratio ** 0.5)
        # First-order governor tracking:
        d_omega_dt = ((gov_target_rpm * 2.0 * np.pi / 60.0) - self.omega_rad_s) / 0.80

        # Advance state vector
        self.omega_rad_s += d_omega_dt * dt
        self.crank_rpm = float(np.clip(self.omega_rad_s * (60.0 / (2.0 * np.pi)), 600.0, 4500.0))
        self.omega_rad_s = self.crank_rpm * (2.0 * np.pi / 60.0)

        self.t_cht_k += thermal_derivs["d_cht_dt_k_per_s"] * dt
        self.t_cool_k += thermal_derivs["d_cool_dt_k_per_s"] * dt
        self.t_oil_k += thermal_derivs["d_oil_dt_k_per_s"] * dt

        # State bounds safety clamping
        self.t_cht_k = float(np.clip(self.t_cht_k, 250.0, 600.0))
        self.t_cool_k = float(np.clip(self.t_cool_k, 250.0, 420.0))
        self.t_oil_k = float(np.clip(self.t_oil_k, 250.0, 450.0))

        self.time_sec += dt

        # 10. Construct Ground-Truth Physical State Dictionary
        ground_truth = {
            "time_sec": self.time_sec,
            "altitude_m": altitude_m,
            "altitude_ft": amb["altitude_ft"],
            "ambient_temp_c": amb["ambient_temp_c"],
            "ambient_pressure_bar": amb["ambient_pressure_bar"],
            "air_density_kg_m3": amb["air_density_kg_m3"],
            "indicated_airspeed_mps": airspeed_mps,
            "throttle_pct": throttle_pct,
            "engine_rpm": self.crank_rpm,
            "propeller_rpm": prop["propeller_rpm"],
            "manifold_pressure_bar": induction["manifold_pressure_bar"],
            "manifold_temp_c": induction["manifold_temp_c"],
            "mass_air_flow_kg_s": induction["mass_air_flow_kg_s"],
            "volumetric_efficiency": induction["volumetric_efficiency"],
            "turbo_speed_rpm": induction["turbo_speed_rpm"],
            "fuel_flow_lph": comb["fuel_flow_lph"],
            "fuel_mass_flow_kg_s": comb["fuel_mass_flow_kg_s"],
            "u_f_mg_per_cyl": comb["u_f_mg_per_cyl"],
            "lambda_ratio": comb["lambda_ratio"],
            "imep_bar": comb["imep_bar"],
            "bmep_bar": brake["bmep_bar"],
            "indicated_torque_nm": comb["indicated_torque_nm"],
            "brake_torque_nm": brake["brake_torque_nm"],
            "brake_power_kw": (brake["brake_torque_nm"] * self.omega_rad_s) / 1000.0,
            "brake_power_hp": (brake["brake_torque_nm"] * self.omega_rad_s) / 745.699872,
            "bsfc_g_per_kwh": brake["bsfc_g_per_kwh"],
            "mechanical_efficiency": brake["mechanical_efficiency"],
            "thrust_newtons": prop["thrust_newtons"],
            "power_required_kw": ac_power["power_required_kw"],
            "power_reserve_kw": ac_power["power_reserve_kw"],
            "max_climb_rate_fpm": ac_power["max_climb_rate_fpm"],
            "egt_avg_c": egt_states["avg_egt_c"],
            "egt_1_c": egt_states["cyl_egt_c"][0],
            "egt_2_c": egt_states["cyl_egt_c"][1],
            "egt_3_c": egt_states["cyl_egt_c"][2],
            "egt_4_c": egt_states["cyl_egt_c"][3],
            "cht_avg_c": self.t_cht_k - 273.15,
            # Per-cylinder CHT distributions tracking cylinder indicated torque imbalance
            "cht_1_c": (self.t_cht_k - 273.15) * (comb["cyl_torques_nm"][0] / max(1.0, comb["indicated_torque_nm"] / 4.0)),
            "cht_2_c": (self.t_cht_k - 273.15) * (comb["cyl_torques_nm"][1] / max(1.0, comb["indicated_torque_nm"] / 4.0)),
            "cht_3_c": (self.t_cht_k - 273.15) * (comb["cyl_torques_nm"][2] / max(1.0, comb["indicated_torque_nm"] / 4.0)),
            "cht_4_c": (self.t_cht_k - 273.15) * (comb["cyl_torques_nm"][3] / max(1.0, comb["indicated_torque_nm"] / 4.0)),
            "coolant_temp_c": self.t_cool_k - 273.15,
            "oil_temperature_c": self.t_oil_k - 273.15,
            "oil_pressure_bar": lub["oil_pressure_bar"],
            "oil_viscosity_pa_s": lub["oil_viscosity_pa_s"],
            "vibration_g": 1.2 + 0.8 * (self.crank_rpm / 3880.0) + (0.5 if abs(comb["cyl_torques_nm"][0] - comb["cyl_torques_nm"][2]) > 5.0 else 0.0),
        }

        # 11. Generate noisy observed measurements via Sensor Model
        measurements = self.sensor_model.observe(ground_truth)

        # 12. Apply sensor-specific faults (if any active)
        corrupted_measurements, active_sensor_faults = self.fault_engine.apply_sensor_faults(
            measurements, self.time_sec
        )

        metadata = {
            "active_physical_faults": fault_phys["active_physical_faults"],
            "active_sensor_faults": active_sensor_faults,
            "is_anomaly": int(len(fault_phys["active_physical_faults"]) > 0 or len(active_sensor_faults) > 0),
        }

        return ground_truth, corrupted_measurements, metadata
