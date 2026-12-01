"""
PROJECT SPECTAR - Mission Scenario Manager
Constructs and evaluates defined operational mission scenarios (Baseline, In-Flight Faults,
Degraded Observability) under explicit simulation labels.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import uuid

from mission_reliability.profiles.mission_profile import MissionProfile


@dataclass
class MissionScenario:
    scenario_id: str
    name: str
    description: str
    mission_profile_id: str
    injected_fault_codes: List[str]
    degraded_sensor_channels: List[str]
    initial_ehi: float
    is_synthetic: bool = True
    assumptions: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "name": self.name,
            "description": self.description,
            "mission_profile_id": self.mission_profile_id,
            "injected_fault_codes": self.injected_fault_codes,
            "degraded_sensor_channels": self.degraded_sensor_channels,
            "initial_ehi": self.initial_ehi,
            "is_synthetic": self.is_synthetic,
            "assumptions": self.assumptions,
        }


class ScenarioManager:
    """Provides standard benchmark scenarios for mission risk and reliability evaluation."""

    def __init__(self):
        self.scenarios: Dict[str, MissionScenario] = {}
        self._load_baseline_scenarios()

    def _load_baseline_scenarios(self):
        scenarios = [
            MissionScenario(
                scenario_id="SCENARIO_A_BASELINE",
                name="Baseline Nominal Patrol",
                description="All engine subsystems nominal within certified EASA TCDS envelopes. Zero sensor dropouts.",
                mission_profile_id="MISSION_PATROL_001",
                injected_fault_codes=[],
                degraded_sensor_channels=[],
                initial_ehi=100.0,
                is_synthetic=False,
                assumptions=["Ideal ISA conditions", "Full telemetry observability", "Nominal fuel consumption"],
            ),
            MissionScenario(
                scenario_id="SCENARIO_B_THERMAL_DEVIATION",
                name="Radiator Heat Exchanger Fouling during Climb",
                description="Simulated radiator fouling causing positive coolant temperature residual exceedance during climb.",
                mission_profile_id="MISSION_PATROL_001",
                injected_fault_codes=["FAULT_RAD_FOULING"],
                degraded_sensor_channels=[],
                initial_ehi=78.5,
                is_synthetic=True,
                assumptions=["Ram air cooling reduced by 30%", "Climb power setting 115 kW maintained"],
            ),
            MissionScenario(
                scenario_id="SCENARIO_C_OIL_LOSS_EMERGENCY",
                name="Acute Lubrication Delivery Pressure Loss",
                description="Severe oil delivery pressure drop to 1.3 bar, triggering emergency power reduction.",
                mission_profile_id="MISSION_PATROL_001",
                injected_fault_codes=["FAULT_OIL_PRESS_LOSS"],
                degraded_sensor_channels=[],
                initial_ehi=34.0,
                is_synthetic=True,
                assumptions=["Relief valve stuck open", "High mechanical friction escalation"],
            ),
            MissionScenario(
                scenario_id="SCENARIO_D_DEGRADED_OBSERVABILITY",
                name="Multiple Critical Sensor Dropout",
                description="Simulated loss of oil pressure and manifold pressure sensor channels.",
                mission_profile_id="MISSION_PATROL_001",
                injected_fault_codes=["FAULT_SENSOR_DROPOUT_OR_STUCK"],
                degraded_sensor_channels=["oil_pressure_bar", "manifold_pressure_bar"],
                initial_ehi=85.0,
                is_synthetic=True,
                assumptions=["Transducer wiring fault", "Diagnostic layer epistemic uncertainty elevated"],
            ),
        ]
        for s in scenarios:
            self.scenarios[s.scenario_id] = s
        # Aliases for convenience
        self.scenarios["BASELINE_HEALTHY"] = self.scenarios["SCENARIO_A_BASELINE"]
        self.scenarios["MODERATE_THERMAL_DEGRADATION"] = self.scenarios["SCENARIO_B_THERMAL_DEVIATION"]
        self.scenarios["OIL_PRESSURE_EMERGENCY"] = self.scenarios["SCENARIO_C_OIL_LOSS_EMERGENCY"]
        self.scenarios["SENSOR_STARVATION"] = self.scenarios["SCENARIO_D_DEGRADED_OBSERVABILITY"]

    def get_scenario(self, scenario_id: str) -> Optional[MissionScenario]:
        return self.scenarios.get(scenario_id)

    def list_all(self) -> List[MissionScenario]:
        return list(self.scenarios.values())

    def register(self, scenario: MissionScenario):
        self.scenarios[scenario.scenario_id] = scenario


default_scenario_manager = ScenarioManager()
