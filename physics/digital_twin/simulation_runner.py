"""
PROJECT SPECTAR - Physics Twin Scenario & Mission Simulation Runner
Executes multi-step flight mission profiles and collects state trajectory histories.
"""

from typing import List, Dict, Any, Optional
import numpy as np

from physics.engine.engine_parameters import EngineParameters
from physics.engine.engine_state import EngineState, EngineInputs, EngineOutputs
from physics.engine.engine_outputs import EngineOutputSummary
from physics.digital_twin.twin_core import DigitalTwinCore


class SimulationRunner:
    """Orchestrates multi-phase flight mission simulations on the digital twin."""

    def __init__(self, params: Optional[EngineParameters] = None):
        self.params = params or EngineParameters()
        self.twin = DigitalTwinCore(self.params)

    def run_scenario(
        self,
        scenario_name: str,
        duration_s: float = 60.0,
        dt: float = 0.1,
        ambient_pressure_bar: float = 1.01325,
        ambient_temperature_c: float = 15.0,
    ) -> List[EngineOutputs]:
        """
        Runs predefined standard engine test regimes:
        - "ground_idle": warm engine stabilized at 890 RPM
        - "throttle_step": 0 to 50% step at t=5s, 50 to 100% step at t=25s
        - "takeoff_climb": 100% WOT takeoff for 15s then 92% MCP climb
        - "thermal_soak": sustained 100% WOT monitoring CHT/oil temperature asymptote
        """
        self.twin.reset(EngineState.create_ground_idle(0.0))
        outputs: List[EngineOutputs] = []
        n_steps = int(duration_s / dt)

        for step_idx in range(n_steps):
            current_time = step_idx * dt

            # Compute throttle command based on scenario
            throttle_pct = self._get_scenario_throttle(scenario_name, current_time, duration_s)

            inputs = EngineInputs(
                throttle_pct=throttle_pct,
                ambient_pressure_bar=ambient_pressure_bar,
                ambient_temperature_c=ambient_temperature_c,
                target_rpm=890.0 + (3880.0 - 890.0) * (throttle_pct / 100.0),
                indicated_airspeed_mps=min(60.0, 15.0 + (throttle_pct / 100.0) * 45.0),
            )

            out = self.twin.step_simulation(inputs, dt)
            outputs.append(out)

        return outputs

    def _get_scenario_throttle(self, scenario_name: str, t: float, total_duration: float) -> float:
        """Determines throttle position for the given scenario profile at time t."""
        if scenario_name == "ground_idle":
            return 0.0

        elif scenario_name == "throttle_step":
            if t < 5.0:
                return 0.0
            elif t < 25.0:
                return 50.0
            else:
                return 100.0

        elif scenario_name == "takeoff_climb":
            if t < 5.0:
                return 20.0  # Taxi / runup
            elif t < 25.0:
                return 100.0 # Takeoff power (WOT)
            else:
                return 92.0  # Max Continuous Power (MCP)

        elif scenario_name == "thermal_soak":
            return 100.0

        else:
            # Default ramp from 0 to 75%
            return min(75.0, (t / total_duration) * 75.0)

    def run_custom_profile(
        self,
        time_points: List[float],
        throttle_points: List[float],
        dt: float = 0.1,
    ) -> List[EngineOutputs]:
        """Runs an arbitrary piecewise linear throttle profile."""
        if not time_points or not throttle_points or len(time_points) != len(throttle_points):
            raise ValueError("time_points and throttle_points must be non-empty and of equal length")

        total_duration = time_points[-1]
        self.twin.reset(EngineState.create_ground_idle(time_points[0]))
        outputs: List[EngineOutputs] = []
        n_steps = int(total_duration / dt)

        for step_idx in range(n_steps):
            t = step_idx * dt
            th = float(np.interp(t, time_points, throttle_points))
            inputs = EngineInputs(throttle_pct=th)
            out = self.twin.step_simulation(inputs, dt)
            outputs.append(out)

        return outputs

    @staticmethod
    def get_summary(outputs: List[EngineOutputs]) -> Dict[str, Any]:
        """Generates summary diagnostics from scenario output trajectory."""
        states = [out.state for out in outputs]
        summary = EngineOutputSummary.generate_trajectory_summary(states)
        if outputs:
            min_health = min(out.health_index for out in outputs)
            summary["minimum_health_index"] = min_health
            summary["final_advisory"] = outputs[-1].diagnostic_advisory
        return summary
