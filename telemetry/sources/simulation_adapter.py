"""
PROJECT SPECTAR - Simulation Telemetry Source Adapter
Connects Phase 7 first-principles physics models to the telemetry ingestion pipeline.
"""

from typing import List, Dict, Any, Optional, Iterator, Callable
import time

from physics.digital_twin.simulation_runner import SimulationRunner
from physics.engine.engine_parameters import EngineParameters
from physics.engine.engine_state import EngineOutputs
from telemetry.ingestion.message_parser import TelemetryMessage


class SimulationAdapter:
    """Streams simulated physics states tagged strictly as Mode B: 'simulated'."""

    def __init__(self, params: Optional[EngineParameters] = None):
        self.params = params or EngineParameters()
        self.runner = SimulationRunner(self.params)

    def generate_scenario_messages(
        self,
        scenario_name: str = "takeoff_climb",
        duration_s: float = 30.0,
        dt: float = 0.1,
        engine_id: str = "AE330_SIM_001",
    ) -> List[TelemetryMessage]:
        """Runs physics scenario and returns list of TelemetryMessages."""
        outputs: List[EngineOutputs] = self.runner.run_scenario(
            scenario_name=scenario_name,
            duration_s=duration_s,
            dt=dt,
        )

        messages = []
        for idx, out in enumerate(outputs):
            state = out.state
            payload = {
                "engine_speed_rpm": state.engine_speed_rpm,
                "manifold_pressure_bar": state.manifold_pressure_bar,
                "fuel_flow_lph": state.fuel_flow_lph,
                "coolant_temperature_c": state.coolant_temperature_c,
                "oil_temperature_c": state.oil_temperature_c,
                "cylinder_head_temperature_c": state.cylinder_head_temperature_c,
                "exhaust_gas_temperature_c": state.exhaust_gas_temperature_c,
                "oil_pressure_bar": state.oil_pressure_bar,
                "throttle_pct": self.runner._get_scenario_throttle(scenario_name, out.timestamp_s, duration_s),
            }

            msg = TelemetryMessage(
                message_id=f"SIM_{scenario_name.upper()}_{idx:05d}",
                source_id="PHYSICS_SIM_CORE",
                source_mode="simulated",
                timestamp=out.timestamp_s,
                payload=payload,
                engine_id=engine_id,
                sequence_number=idx,
                provenance_metadata={"scenario": scenario_name, "is_synthetic": True},
            )
            messages.append(msg)

        return messages
