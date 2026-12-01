"""
PROJECT SPECTAR - Engine-Health-to-Mission Impact Registry
Defines causal mappings from engine faults to operational mission impacts.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import yaml
from pathlib import Path


class MissionImpactType(str, Enum):
    IMMEDIATE_ABORT_REQUIRED = "IMMEDIATE_ABORT_REQUIRED"
    SUSTAINED_LOAD_RESTRICTION = "SUSTAINED_LOAD_RESTRICTION"
    POWER_MARGIN_DEFICIT = "POWER_MARGIN_DEFICIT"
    FUEL_CONSUMPTION_UNCERTAINTY = "FUEL_CONSUMPTION_UNCERTAINTY"
    PRECISION_STATION_KEEPING_CONSTRAINT = "PRECISION_STATION_KEEPING_CONSTRAINT"
    CONFIDENCE_DEGRADATION = "CONFIDENCE_DEGRADATION"


@dataclass
class HealthImpactDefinition:
    """Defined relationship between an engine fault and mission consequence."""
    mapping_id: str
    fault_code: str
    subsystem: str
    affected_segments: List[str]
    impact_type: MissionImpactType
    operational_constraint: str
    engineering_rationale: str
    severity_level: str
    uncertainty_multiplier: float = 0.20

    def to_dict(self) -> Dict[str, Any]:
        return {
            "mapping_id": self.mapping_id,
            "fault_code": self.fault_code,
            "subsystem": self.subsystem,
            "affected_segments": self.affected_segments,
            "impact_type": self.impact_type.value,
            "operational_constraint": self.operational_constraint,
            "engineering_rationale": self.engineering_rationale,
            "severity_level": self.severity_level,
            "uncertainty_multiplier": self.uncertainty_multiplier,
        }


class HealthImpactRegistry:
    """Registry of verified engine health to mission impact mappings."""

    def __init__(self, config_path: Optional[str] = None):
        self.mappings: Dict[str, HealthImpactDefinition] = {}
        self._load_defaults()
        if config_path:
            self.load_from_yaml(config_path)

    def _load_defaults(self):
        defaults = [
            HealthImpactDefinition(
                mapping_id="IMPACT_OIL_PRESS_LOSS",
                fault_code="FAULT_OIL_PRESS_LOSS",
                subsystem="LUBRICATION",
                affected_segments=["ALL_SEGMENTS"],
                impact_type=MissionImpactType.IMMEDIATE_ABORT_REQUIRED,
                operational_constraint="Immediate in-flight power reduction; declare emergency; execute forced landing or RTB.",
                engineering_rationale="Bearing hydrodynamic film collapse leads to mechanical seizure within 60-120 seconds.",
                severity_level="EMERGENCY",
                uncertainty_multiplier=0.10,
            ),
            HealthImpactDefinition(
                mapping_id="IMPACT_RAD_FOULING",
                fault_code="FAULT_RAD_FOULING",
                subsystem="COOLING",
                affected_segments=["CLIMB", "TAKEOFF"],
                impact_type=MissionImpactType.SUSTAINED_LOAD_RESTRICTION,
                operational_constraint="Prohibit prolonged climb; step-climb with cooling level-offs; increase airspeed.",
                engineering_rationale="Degraded heat rejection causes coolant temperature to breach 105 C limit under continuous load.",
                severity_level="WARNING",
                uncertainty_multiplier=0.20,
            ),
            HealthImpactDefinition(
                mapping_id="IMPACT_COOLANT_LEAK",
                fault_code="FAULT_COOLANT_LEAK",
                subsystem="COOLING",
                affected_segments=["ALL_SEGMENTS"],
                impact_type=MissionImpactType.IMMEDIATE_ABORT_REQUIRED,
                operational_constraint="Immediate precautionary descent; throttle to minimum continuous; divert to nearest airfield.",
                engineering_rationale="Fluid depletion causes rapid steam pocket formation and uncooled cylinder head thermal runaway.",
                severity_level="CRITICAL",
                uncertainty_multiplier=0.15,
            ),
            HealthImpactDefinition(
                mapping_id="IMPACT_INTAKE_RESTRICTION",
                fault_code="FAULT_INTAKE_RESTRICTION",
                subsystem="INDUCTION",
                affected_segments=["TAKEOFF", "CLIMB"],
                impact_type=MissionImpactType.POWER_MARGIN_DEFICIT,
                operational_constraint="Takeoff power unobtainable; derate payload capacity; engage alternate air door.",
                engineering_rationale="Negative MAP residual limits mass airflow, reducing maximum achievable brake power.",
                severity_level="CAUTION",
                uncertainty_multiplier=0.25,
            ),
            HealthImpactDefinition(
                mapping_id="IMPACT_INJECTOR_COKING",
                fault_code="FAULT_INJECTOR_COKING",
                subsystem="FUEL",
                affected_segments=["CRUISE", "LOITER"],
                impact_type=MissionImpactType.FUEL_CONSUMPTION_UNCERTAINTY,
                operational_constraint="Monitor fuel consumption rate closely; increase mission reserve margin by 15%.",
                engineering_rationale="Distorted spray pattern elevates BSFC and creates single-cylinder temperature imbalance.",
                severity_level="WARNING",
                uncertainty_multiplier=0.30,
            ),
            HealthImpactDefinition(
                mapping_id="IMPACT_GOVERNOR_HUNTING",
                fault_code="FAULT_GOVERNOR_HUNTING",
                subsystem="MECHANICAL",
                affected_segments=["CRUISE", "LOITER"],
                impact_type=MissionImpactType.PRECISION_STATION_KEEPING_CONSTRAINT,
                operational_constraint="Avoid resonant RPM bands; adjust pitch lever setpoint; sensor payload stabilization impacted.",
                engineering_rationale="Propeller governor hunting introduces 1-3 Hz thrust oscillations and pitch perturbations.",
                severity_level="CAUTION",
                uncertainty_multiplier=0.20,
            ),
            HealthImpactDefinition(
                mapping_id="IMPACT_SENSOR_DROPOUT",
                fault_code="FAULT_SENSOR_DROPOUT_OR_STUCK",
                subsystem="INSTRUMENTATION",
                affected_segments=["ALL_SEGMENTS"],
                impact_type=MissionImpactType.CONFIDENCE_DEGRADATION,
                operational_constraint="Switch to analytical observer estimates; degrade diagnostic confidence.",
                engineering_rationale="Transducer failure elevates epistemic uncertainty across downstream monitoring layers.",
                severity_level="CAUTION",
                uncertainty_multiplier=0.40,
            ),
        ]
        for d in defaults:
            self.mappings[d.fault_code] = d

    def register(self, definition: HealthImpactDefinition):
        self.mappings[definition.fault_code] = definition

    def register_mapping(self, definition: HealthImpactDefinition):
        self.register(definition)

    def get_by_fault_code(self, fault_code: str) -> Optional[HealthImpactDefinition]:
        return self.mappings.get(fault_code)

    def get_mapping(self, fault_code: str) -> Optional[HealthImpactDefinition]:
        if fault_code in self.mappings:
            return self.mappings[fault_code]
        fc_clean = fault_code.upper().replace("FAULT_", "").replace("_", "")
        for k, v in self.mappings.items():
            k_clean = k.upper().replace("FAULT_", "").replace("_", "").replace("PRESSURE", "PRESS")
            if fc_clean in k_clean or k_clean in fc_clean:
                return v
            # Common keywords
            if "OIL" in fc_clean and "LOSS" in fc_clean and "OIL" in k_clean and "LOSS" in k_clean:
                return v
            if "COOL" in fc_clean and "LEAK" in fc_clean and "COOL" in k_clean and "LEAK" in k_clean:
                return v
        return None

    def load_from_yaml(self, path: str):
        p = Path(path)
        if not p.exists():
            return
        with open(p, "r") as f:
            data = yaml.safe_load(f)
        for m in data.get("impact_mappings", []):
            try:
                imp_type = MissionImpactType(m.get("mission_impact_type"))
            except ValueError:
                imp_type = MissionImpactType.CONFIDENCE_DEGRADATION

            defn = HealthImpactDefinition(
                mapping_id=m.get("mapping_id", "IMPACT_CUSTOM"),
                fault_code=m.get("fault_code", "UNKNOWN"),
                subsystem=m.get("subsystem", "GENERAL"),
                affected_segments=m.get("affected_segments", ["ALL_SEGMENTS"]),
                impact_type=imp_type,
                operational_constraint=m.get("operational_constraint", ""),
                engineering_rationale=m.get("engineering_rationale", ""),
                severity_level=m.get("severity_level", "CAUTION"),
                uncertainty_multiplier=float(m.get("uncertainty_multiplier", 0.20)),
            )
            self.register(defn)


default_health_impact_registry = HealthImpactRegistry()
