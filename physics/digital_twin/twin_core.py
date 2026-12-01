"""
PROJECT SPECTAR - Foundational Digital Twin Core & Observer
Orchestrates state propagation, telemetry ingestion, residual generation, and health indexing.
"""

from typing import Dict, Any, Optional, List
import numpy as np

from physics.engine.engine_parameters import EngineParameters
from physics.engine.engine_state import EngineState, EngineInputs, EngineOutputs
from physics.numerical.time_manager import SimulationTimeManager
from physics.digital_twin.state_updater import StateUpdater
from physics.digital_twin.expected_behaviour import ExpectedBehaviourModel
from physics.digital_twin.residual_engine import ResidualEngine


class DigitalTwinCore:
    """
    Central real-time digital twin runtime for aero-piston engines.
    Operates in dual modes:
    1. Simulation Mode: Propagates internal physical ODEs based on control inputs.
    2. Telemetry Observer Mode: Ingests live telemetry, estimates expected values, and generates residuals.
    """

    def __init__(
        self,
        params: Optional[EngineParameters] = None,
        initial_state: Optional[EngineState] = None,
    ):
        self.params = params or EngineParameters()
        self.current_state = initial_state or EngineState.create_ground_idle(0.0)
        self.time_manager = SimulationTimeManager()
        self.time_manager.reset(self.current_state.timestamp_s)
        self.state_updater = StateUpdater(self.params)
        self.expected_model = ExpectedBehaviourModel(self.params)
        self.residual_engine = ResidualEngine()

        self.state_history: List[EngineState] = [self.current_state]
        self.outputs_history: List[EngineOutputs] = []

    def reset(self, initial_state: Optional[EngineState] = None) -> None:
        """Resets the twin state and simulation clock to initial conditions."""
        self.current_state = initial_state or EngineState.create_ground_idle(0.0)
        self.time_manager.reset(self.current_state.timestamp_s)
        self.state_history = [self.current_state]
        self.outputs_history = []

    def step_simulation(self, inputs: EngineInputs, dt: float) -> EngineOutputs:
        """
        Advances the digital twin forward purely via physics-based numerical integration.
        Used for synthetic mission rehearsal, forward prediction, and baseline generation.
        """
        valid_dt, time_status = self.time_manager.validate_and_advance(self.current_state.timestamp_s + dt)

        # Update physical state vector via ODE solver
        self.current_state = self.state_updater.step(self.current_state, inputs, valid_dt)
        self.state_history.append(self.current_state)

        # Compute baseline expected behavior
        expected = self.expected_model.calculate_expected_state(
            throttle_pct=inputs.throttle_pct,
            ambient_pressure_bar=inputs.ambient_pressure_bar,
            ambient_temperature_c=inputs.ambient_temperature_c,
            current_rpm=self.current_state.engine_speed_rpm,
        )

        # For pure simulation, residuals compare twin state to steady-state map expectation
        observed_map = {
            "engine_speed_rpm": self.current_state.engine_speed_rpm,
            "manifold_pressure_bar": self.current_state.manifold_pressure_bar,
            "fuel_flow_lph": self.current_state.fuel_flow_lph,
            "coolant_temperature_c": self.current_state.coolant_temperature_c,
            "oil_temperature_c": self.current_state.oil_temperature_c,
            "cylinder_head_temperature_c": self.current_state.cylinder_head_temperature_c,
            "exhaust_gas_temperature_c": self.current_state.exhaust_gas_temperature_c,
            "oil_pressure_bar": self.current_state.oil_pressure_bar,
        }

        residuals, z_residuals, advisory = self.residual_engine.calculate_residuals(observed_map, expected)
        health_idx = self._calculate_health_index(z_residuals)

        output = EngineOutputs(
            timestamp_s=self.current_state.timestamp_s,
            state=self.current_state,
            residuals=residuals,
            normalized_z_residuals=z_residuals,
            health_index=health_idx,
            diagnostic_advisory=advisory,
        )
        self.outputs_history.append(output)
        return output

    def update_from_telemetry(self, telemetry_packet: Dict[str, Any]) -> EngineOutputs:
        """
        Ingests a telemetry record from real or simulated flight streams, tracks state,
        and computes innovation residuals r(t) = y_obs(t) - y_exp(t).
        """
        t_incoming = float(telemetry_packet.get("timestamp_s", telemetry_packet.get("timestamp", self.current_state.timestamp_s + 0.1)))
        dt, time_status = self.time_manager.validate_and_advance(t_incoming)

        # Extract telemetry inputs or fallback to defaults
        th_pct = float(telemetry_packet.get("throttle_pct", telemetry_packet.get("throttle_pos", 50.0)))
        amb_p = float(telemetry_packet.get("ambient_pressure_bar", 1.01325))
        amb_t = float(telemetry_packet.get("ambient_temperature_c", 15.0))
        obs_rpm = float(telemetry_packet.get("engine_speed_rpm", telemetry_packet.get("engine_rpm", self.current_state.engine_speed_rpm)))

        inputs = EngineInputs(
            throttle_pct=th_pct,
            ambient_pressure_bar=amb_p,
            ambient_temperature_c=amb_t,
            target_rpm=obs_rpm,
        )

        # In observer mode, telemetry provides current observations
        expected = self.expected_model.calculate_expected_state(
            throttle_pct=th_pct,
            ambient_pressure_bar=amb_p,
            ambient_temperature_c=amb_t,
            current_rpm=obs_rpm,
        )

        observed_channels = {
            "engine_speed_rpm": obs_rpm,
            "manifold_pressure_bar": float(telemetry_packet.get("manifold_pressure_bar", telemetry_packet.get("manifold_air_pressure_bar", expected["expected_manifold_pressure_bar"]))),
            "fuel_flow_lph": float(telemetry_packet.get("fuel_flow_lph", telemetry_packet.get("fuel_mass_flow_rate_gps", expected["expected_fuel_flow_lph"]))),
            "coolant_temperature_c": float(telemetry_packet.get("coolant_temperature_c", telemetry_packet.get("engine_coolant_temperature_c", expected["expected_coolant_temperature_c"]))),
            "oil_temperature_c": float(telemetry_packet.get("oil_temperature_c", telemetry_packet.get("engine_oil_temperature_c", expected["expected_oil_temperature_c"]))),
            "cylinder_head_temperature_c": float(telemetry_packet.get("cylinder_head_temperature_c", telemetry_packet.get("cylinder_head_temp_1_c", expected["expected_cylinder_head_temperature_c"]))),
            "exhaust_gas_temperature_c": float(telemetry_packet.get("exhaust_gas_temperature_c", telemetry_packet.get("exhaust_gas_temperature_1_c", expected["expected_exhaust_gas_temperature_c"]))),
            "oil_pressure_bar": float(telemetry_packet.get("oil_pressure_bar", telemetry_packet.get("engine_oil_pressure_bar", expected["expected_oil_pressure_bar"]))),
        }

        residuals, z_residuals, advisory = self.residual_engine.calculate_residuals(observed_channels, expected)
        health_idx = self._calculate_health_index(z_residuals)

        # Advance internal physics observer state
        self.current_state = self.state_updater.step(self.current_state, inputs, dt)
        self.state_history.append(self.current_state)

        output = EngineOutputs(
            timestamp_s=t_incoming,
            state=self.current_state,
            residuals=residuals,
            normalized_z_residuals=z_residuals,
            health_index=health_idx,
            diagnostic_advisory=advisory,
        )
        self.outputs_history.append(output)
        return output

    def _calculate_health_index(self, z_residuals: Dict[str, float]) -> float:
        """
        Derives an aggregate physical health score (0 - 100) from normalized innovation Z-scores.
        Weights critical engine sub-systems: oil pressure (0.25), CHT/coolant (0.25), MAP (0.20), RPM (0.15), EGT (0.15).
        """
        if not z_residuals:
            return 100.0

        weights = {
            "oil_pressure_bar": 0.25,
            "cylinder_head_temperature_c": 0.15,
            "coolant_temperature_c": 0.10,
            "manifold_pressure_bar": 0.20,
            "engine_speed_rpm": 0.15,
            "exhaust_gas_temperature_c": 0.10,
            "fuel_flow_lph": 0.05,
        }

        penalty = 0.0
        for channel, z in z_residuals.items():
            w = weights.get(channel, 0.05)
            # Soft penalty beyond 2.0 sigma threshold
            excess_z = max(0.0, abs(z) - 2.0)
            penalty += w * min(100.0, (excess_z ** 1.2) * 10.0)

        return round(float(max(0.0, min(100.0, 100.0 - penalty))), 1)

    def get_current_state(self) -> EngineState:
        """Returns the latest engine state vector."""
        return self.current_state

    def get_latest_output(self) -> Optional[EngineOutputs]:
        """Returns the latest observer output record."""
        return self.outputs_history[-1] if self.outputs_history else None
