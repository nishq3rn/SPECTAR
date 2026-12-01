"""
PROJECT SPECTAR - Digital Twin State Transition & Numerical Updater
Integrates dynamic equations of motion, manifold thermodynamics, and thermal balances.
"""

from typing import Optional, Dict, Any, Tuple
import numpy as np

from physics.engine.engine_parameters import EngineParameters
from physics.engine.engine_state import EngineState, EngineInputs
from physics.numerical.integration import NumericalIntegrator, IntegratorType
from physics.intake.pressure_model import ManifoldPressureModel
from physics.intake.airflow_model import AirflowModel
from physics.fuel.fuel_model import FuelSystemModel
from physics.fuel.fuel_energy import FuelEnergyModel
from physics.dynamics.rotational_dynamics import RotationalDynamicsModel
from physics.dynamics.torque_model import TorqueModel
from physics.dynamics.power_model import PowerModel
from physics.dynamics.mechanical_losses import MechanicalLossesModel
from physics.thermodynamics.thermal_model import ThermalNetworkModel
from physics.constraints.physical_constraints import PhysicalConstraintChecker
from physics.uncertainty.validity_assessment import ValidityAssessment, ValidityState


class StateUpdater:
    """Coordinates multi-physics dynamic step updates for the aero-piston digital twin."""

    def __init__(self, params: Optional[EngineParameters] = None):
        self.params = params or EngineParameters()
        self.pressure_model = ManifoldPressureModel(self.params)
        self.airflow_model = AirflowModel(self.params)
        self.fuel_model = FuelSystemModel(self.params)
        self.fuel_energy_model = FuelEnergyModel(self.params)
        self.dynamics_model = RotationalDynamicsModel(self.params)
        self.torque_model = TorqueModel(self.params)
        self.power_model = PowerModel()
        self.losses_model = MechanicalLossesModel(self.params)
        self.thermal_model = ThermalNetworkModel(self.params)
        self.constraint_checker = PhysicalConstraintChecker(self.params)

    def step(
        self,
        current_state: EngineState,
        inputs: EngineInputs,
        dt: float,
        integrator_type: IntegratorType = IntegratorType.RK4,
    ) -> EngineState:
        """
        Advances the engine state forward by time interval dt seconds.
        State vector x = [omega_rad_s, map_bar, t_cht_c, t_coolant_c, t_oil_c]
        """
        if dt <= 0.0:
            return current_state

        # Initial continuous state vector
        omega_0 = max(0.0, current_state.engine_angular_velocity_rad_s)
        map_0 = max(0.1, current_state.manifold_pressure_bar)
        cht_0 = current_state.cylinder_head_temperature_c
        coolant_0 = current_state.coolant_temperature_c
        oil_0 = current_state.oil_temperature_c

        x0 = np.array([omega_0, map_0, cht_0, coolant_0, oil_0], dtype=float)

        # Context dictionary for ODE derivative evaluator
        ode_params = {
            "throttle_pct": inputs.throttle_pct,
            "target_rpm": inputs.target_rpm,
            "ambient_p_bar": inputs.ambient_pressure_bar,
            "ambient_t_c": inputs.ambient_temperature_c,
            "fuel_density": inputs.fuel_density_kg_m3,
            "airspeed_mps": inputs.indicated_airspeed_mps,
        }

        # Subcycled numerical integration of continuous state ODE
        x_next = NumericalIntegrator.step_with_subcycling(
            deriv_func=self._evaluate_derivatives,
            x=x0,
            params=ode_params,
            total_dt=dt,
            integrator_type=integrator_type,
            max_substep=0.02,
        )

        omega_next = max(0.0, float(x_next[0]))
        map_next = max(0.2, float(x_next[1]))
        cht_next = float(x_next[2])
        coolant_next = float(x_next[3])
        oil_next = float(x_next[4])

        rpm_next = (omega_next * 60.0) / (2.0 * np.pi)

        # Recompute derived performance variables
        intake_temp_k = inputs.ambient_temperature_c + 273.15 + 25.0 * (map_next / 1.01325 - 1.0)
        m_dot_air = self.airflow_model.calculate_cylinder_air_mass_flow(rpm_next, map_next, intake_temp_k)
        fuel_flow_lph = self.fuel_model.calculate_expected_fuel_flow(inputs.throttle_pct, rpm_next, map_next)
        m_dot_fuel = self.fuel_model.volumetric_to_mass_flow(fuel_flow_lph, inputs.fuel_density_kg_m3)

        afr = (m_dot_air / m_dot_fuel) if m_dot_fuel > 1e-6 else 24.0
        t_ind, imep, p_max = self.torque_model.calculate_indicated_torque(m_dot_fuel, rpm_next, map_next, afr)
        t_fric, fmep, pmep = self.losses_model.calculate_losses(rpm_next, p_max, map_next, oil_next)

        t_brake = max(0.0, t_ind - t_fric)
        p_brake_w, p_brake_kw = self.power_model.calculate_power(t_brake, rpm_next)

        eta_th, bsfc = self.fuel_energy_model.calculate_efficiency_and_bsfc(p_brake_w, m_dot_fuel)
        q_dot_fuel = self.fuel_energy_model.calculate_fuel_heat_release_rate(m_dot_fuel)

        egt_c = self.thermal_model.calculate_exhaust_gas_temperature(q_dot_fuel, m_dot_air, inputs.ambient_temperature_c)
        oil_press = self.thermal_model.calculate_oil_pressure(rpm_next, oil_next)

        # Turbo spool estimation based on throttle and RPM
        turbo_spool = min(1.0, max(0.1, (rpm_next / 3880.0) * (inputs.throttle_pct / 100.0) ** 0.5))

        # Assemble new EngineState candidate
        next_timestamp = current_state.timestamp_s + dt
        candidate_state = EngineState(
            timestamp_s=round(next_timestamp, 4),
            engine_speed_rpm=round(rpm_next, 2),
            engine_angular_velocity_rad_s=round(omega_next, 4),
            manifold_pressure_bar=round(map_next, 4),
            cylinder_head_temperature_c=round(cht_next, 2),
            coolant_temperature_c=round(coolant_next, 2),
            oil_temperature_c=round(oil_next, 2),
            oil_pressure_bar=round(oil_press, 2),
            turbo_spool_ratio=round(turbo_spool, 3),
            indicated_torque_nm=round(t_ind, 2),
            friction_torque_nm=round(t_fric, 2),
            brake_torque_nm=round(t_brake, 2),
            brake_power_kw=round(p_brake_kw, 2),
            fuel_flow_lph=round(fuel_flow_lph, 2),
            air_mass_flow_kg_s=round(m_dot_air, 5),
            bsfc_g_kwh=round(bsfc, 1),
            thermal_efficiency=round(eta_th, 4),
            exhaust_gas_temperature_c=round(egt_c, 1),
        )

        # Apply Physical Safety Clamps and Constraints Validation
        valid_state = self.constraint_checker.apply_safety_clamps(candidate_state)
        is_valid, violations = self.constraint_checker.check_state_constraints(valid_state)

        has_critical = any(v.severity == "CRITICAL" for v in violations)
        has_warning = any(v.severity == "WARNING" for v in violations)

        # Validity assessment
        validity_info = ValidityAssessment.assess_validity(
            has_critical_violations=has_critical,
            has_warning_violations=has_warning,
            altitude_m=0.0,
            ambient_temp_c=inputs.ambient_temperature_c,
        )

        valid_state.is_valid = is_valid
        v_state = validity_info.get("validity_state")
        valid_state.validity_status = v_state.value if hasattr(v_state, "value") else str(v_state)
        valid_state.uncertainty_score = 0.02 if is_valid else (0.15 if has_warning else 0.50)
        valid_state.constraint_flags = [f"{v.variable}: {v.message}" for v in violations]

        return valid_state

    def _evaluate_derivatives(self, x: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
        """
        Computes dx/dt vector:
        x[0]: omega (rad/s)
        x[1]: MAP (bar)
        x[2]: CHT (°C)
        x[3]: Coolant (°C)
        x[4]: Oil (°C)
        """
        omega = max(0.0, float(x[0]))
        map_bar = max(0.1, float(x[1]))
        cht_c = float(x[2])
        coolant_c = float(x[3])
        oil_c = float(x[4])

        rpm = (omega * 60.0) / (2.0 * np.pi)
        th_pct = params["throttle_pct"]
        amb_p = params["ambient_p_bar"]
        amb_t = params["ambient_t_c"]
        fuel_rho = params["fuel_density"]

        # 1. Intake manifold derivative
        intake_t_k = amb_t + 273.15 + 25.0 * max(0.0, (map_bar / 1.01325 - 1.0))
        turbo_spool = min(1.0, max(0.1, (rpm / 3880.0) * max(0.05, th_pct / 100.0) ** 0.5))
        m_dot_comp = self.pressure_model.calculate_compressor_flow(th_pct, rpm, turbo_spool, amb_p)
        m_dot_cyl = self.airflow_model.calculate_cylinder_air_mass_flow(rpm, map_bar, intake_t_k)
        d_map_dt = self.pressure_model.calculate_manifold_pressure_derivative(
            map_bar, intake_t_k, m_dot_comp, m_dot_cyl
        )

        # 2. Rotational dynamics derivative d_omega/dt
        ff_lph = self.fuel_model.calculate_expected_fuel_flow(th_pct, rpm, map_bar)
        m_dot_f = self.fuel_model.volumetric_to_mass_flow(ff_lph, fuel_rho)
        afr = (m_dot_cyl / m_dot_f) if m_dot_f > 1e-6 else 24.0

        t_ind, _, p_max = self.torque_model.calculate_indicated_torque(m_dot_f, rpm, map_bar, afr)
        t_fric, _, _ = self.losses_model.calculate_losses(rpm, p_max, map_bar, oil_c)
        t_prop = self.dynamics_model.calculate_propeller_load_torque(rpm)

        # FADEC closed-loop idle speed governor trims indicated torque at idle stop
        if th_pct <= 1.0:
            target_idle_rpm = params.get("target_rpm", self.params.idle_rpm)
            t_ind = t_fric + t_prop + 0.35 * (target_idle_rpm - rpm)

        d_omega_dt = self.dynamics_model.calculate_angular_acceleration(t_ind, t_fric, t_prop)

        # 3. Thermal derivatives [d_cht/dt, d_coolant/dt, d_oil/dt]
        q_dot_f = self.fuel_energy_model.calculate_fuel_heat_release_rate(m_dot_f)
        ram_factor = 1.0 + (params.get("airspeed_mps", 0.0) / 50.0)
        d_cht_dt, d_coolant_dt, d_oil_dt = self.thermal_model.calculate_derivatives(
            cht_c, coolant_c, oil_c, q_dot_f, t_fric, rpm, amb_t, ram_factor
        )

        return np.array([d_omega_dt, d_map_dt, d_cht_dt, d_coolant_dt, d_oil_dt], dtype=float)
