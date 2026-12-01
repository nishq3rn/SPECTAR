"""
PROJECT SPECTAR - Fault Taxonomy Registry
Provides authoritative programmatic access to certified aero-piston failure modes,
subsystems, severity ratings, and physical signatures.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import yaml
from pathlib import Path


class SubsystemType(str, Enum):
    COOLING = "COOLING"
    LUBRICATION = "LUBRICATION"
    INDUCTION = "INDUCTION"
    FUEL = "FUEL"
    MECHANICAL = "MECHANICAL"
    INSTRUMENTATION = "INSTRUMENTATION"


class FaultSeverity(str, Enum):
    INFO = "INFO"
    ADVISORY = "ADVISORY"
    CAUTION = "CAUTION"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"
    EMERGENCY = "EMERGENCY"


@dataclass
class FaultDefinition:
    """Certified aero-piston fault definition."""
    code: str
    name: str
    subsystem: SubsystemType
    severity: FaultSeverity
    criticality_level: int
    verification_status: str
    physical_signature: Dict[str, Any]
    recommended_action: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "name": self.name,
            "subsystem": self.subsystem.value,
            "severity": self.severity.value,
            "criticality_level": self.criticality_level,
            "verification_status": self.verification_status,
            "physical_signature": self.physical_signature,
            "recommended_action": self.recommended_action,
        }


class FaultRegistry:
    """In-memory registry of all supported fault modes."""

    def __init__(self, config_path: Optional[str] = None):
        self.faults: Dict[str, FaultDefinition] = {}
        self.subsystems: Dict[SubsystemType, List[FaultDefinition]] = {
            s: [] for s in SubsystemType
        }
        self._load_defaults()
        if config_path:
            self._load_from_yaml(config_path)

    def _load_defaults(self):
        """Populates baseline Austrian AE330 certified aero-piston fault definitions."""
        defaults = [
            FaultDefinition(
                code="FAULT_RAD_FOULING",
                name="Radiator Heat Exchanger Fouling",
                subsystem=SubsystemType.COOLING,
                severity=FaultSeverity.WARNING,
                criticality_level=3,
                verification_status="VERIFIED_AERO_PISTON",
                physical_signature={
                    "primary_indicators": ["coolant_temperature_c", "oil_temperature_c"],
                    "residual_coolant_temperature_c": "> 8.0 C",
                },
                recommended_action="Increase airspeed to enhance ram-air cooling; monitor coolant margin.",
            ),
            FaultDefinition(
                code="FAULT_COOLANT_LEAK",
                name="Coolant Fluid Loss / Pressure Boundary Breach",
                subsystem=SubsystemType.COOLING,
                severity=FaultSeverity.CRITICAL,
                criticality_level=5,
                verification_status="VERIFIED_AERO_PISTON",
                physical_signature={
                    "primary_indicators": ["coolant_temperature_c", "cylinder_head_temperature_c"],
                    "residual_coolant_temperature_c": "> 15.0 C",
                },
                recommended_action="Execute immediate precautionary descent; prepare forced landing.",
            ),
            FaultDefinition(
                code="FAULT_OIL_PRESS_LOSS",
                name="Oil Delivery Pressure Loss",
                subsystem=SubsystemType.LUBRICATION,
                severity=FaultSeverity.EMERGENCY,
                criticality_level=5,
                verification_status="VERIFIED_AERO_PISTON",
                physical_signature={
                    "primary_indicators": ["oil_pressure_bar", "engine_speed_rpm"],
                    "oil_pressure_bar": "< 1.50 bar",
                },
                recommended_action="Reduce engine power immediately; execute emergency landing checklist.",
            ),
            FaultDefinition(
                code="FAULT_OIL_OVERHEAT",
                name="Oil Cooler Restriction / Thermal Breakdown",
                subsystem=SubsystemType.LUBRICATION,
                severity=FaultSeverity.WARNING,
                criticality_level=4,
                verification_status="VERIFIED_AERO_PISTON",
                physical_signature={
                    "primary_indicators": ["oil_temperature_c", "oil_pressure_bar"],
                    "oil_temperature_c": "> 135.0 C",
                },
                recommended_action="Limit engine torque; verify oil cooler airflow; divert to alternate.",
            ),
            FaultDefinition(
                code="FAULT_INTAKE_RESTRICTION",
                name="Intake Air Filter Clogging",
                subsystem=SubsystemType.INDUCTION,
                severity=FaultSeverity.CAUTION,
                criticality_level=3,
                verification_status="VERIFIED_AERO_PISTON",
                physical_signature={
                    "primary_indicators": ["manifold_pressure_bar", "engine_speed_rpm"],
                    "residual_manifold_pressure_bar": "< -0.25 bar",
                },
                recommended_action="Switch to alternate air door; verify manifold pressure response.",
            ),
            FaultDefinition(
                code="FAULT_TURBO_WASTEGATE",
                name="Wastegate Actuator Stiction",
                subsystem=SubsystemType.INDUCTION,
                severity=FaultSeverity.WARNING,
                criticality_level=4,
                verification_status="VERIFIED_AERO_PISTON",
                physical_signature={
                    "primary_indicators": ["manifold_pressure_bar", "exhaust_gas_temperature_c"],
                },
                recommended_action="Throttle back gently to prevent overboost trip; land at destination.",
            ),
            FaultDefinition(
                code="FAULT_INJECTOR_COKING",
                name="Cylinder Fuel Injector Nozzle Deposit Coking",
                subsystem=SubsystemType.FUEL,
                severity=FaultSeverity.WARNING,
                criticality_level=3,
                verification_status="VERIFIED_AERO_PISTON",
                physical_signature={
                    "primary_indicators": ["fuel_flow_lph", "exhaust_gas_temperature_c"],
                    "residual_fuel_flow_lph": "> 1.80 L/h",
                },
                recommended_action="Avoid rapid throttle cycles; maintain continuous cruise rating.",
            ),
            FaultDefinition(
                code="FAULT_FUEL_PRESSURE_DROP",
                name="High-Pressure Rail Pump Degradation",
                subsystem=SubsystemType.FUEL,
                severity=FaultSeverity.CRITICAL,
                criticality_level=5,
                verification_status="VERIFIED_AERO_PISTON",
                physical_signature={
                    "primary_indicators": ["fuel_flow_lph", "engine_speed_rpm"],
                },
                recommended_action="Select electric auxiliary fuel pump ON; declare emergency; divert immediately.",
            ),
            FaultDefinition(
                code="FAULT_HIGH_VIBRATION",
                name="Excessive Rotational / Mechanical Vibration",
                subsystem=SubsystemType.MECHANICAL,
                severity=FaultSeverity.WARNING,
                criticality_level=4,
                verification_status="VERIFIED_AERO_PISTON",
                physical_signature={
                    "primary_indicators": ["engine_speed_rpm", "indicated_torque_nm"],
                    "rpm_cv_percent": "> 2.2 %",
                },
                recommended_action="Inspect propeller/mounts; avoid resonant harmonic engine RPM.",
            ),
            FaultDefinition(
                code="FAULT_GOVERNOR_HUNTING",
                name="Propeller Governor Hydraulic Hunting",
                subsystem=SubsystemType.MECHANICAL,
                severity=FaultSeverity.CAUTION,
                criticality_level=2,
                verification_status="VERIFIED_AERO_PISTON",
                physical_signature={
                    "primary_indicators": ["engine_speed_rpm", "manifold_pressure_bar"],
                },
                recommended_action="Exercise propeller control lever; adjust cruise RPM setpoint.",
            ),
            FaultDefinition(
                code="FAULT_CYLINDER_MISFIRE",
                name="Partial or Total Cylinder Misfire",
                subsystem=SubsystemType.MECHANICAL,
                severity=FaultSeverity.CRITICAL,
                criticality_level=5,
                verification_status="VERIFIED_AERO_PISTON",
                physical_signature={
                    "primary_indicators": ["indicated_torque_nm", "exhaust_gas_temperature_c"],
                    "residual_indicated_torque_nm": "< -35.0 Nm",
                },
                recommended_action="Check FADEC channel status; reduce engine load; land at nearest airfield.",
            ),
            FaultDefinition(
                code="FAULT_SENSOR_DRIFT",
                name="Transducer Calibration Bias / Drift",
                subsystem=SubsystemType.INSTRUMENTATION,
                severity=FaultSeverity.ADVISORY,
                criticality_level=2,
                verification_status="VERIFIED_AERO_PISTON",
                physical_signature={"primary_indicators": ["sensor_residual"]},
                recommended_action="Flag sensor for recalibration; degrade confidence weighting.",
            ),
            FaultDefinition(
                code="FAULT_SENSOR_DROPOUT_OR_STUCK",
                name="Sensor Signal Loss, Open Circuit, or Frozen Value",
                subsystem=SubsystemType.INSTRUMENTATION,
                severity=FaultSeverity.CAUTION,
                criticality_level=3,
                verification_status="VERIFIED_AERO_PISTON",
                physical_signature={"primary_indicators": ["variance", "stuck_count"]},
                recommended_action="Quarantine channel; failover to analytical observer estimate.",
            ),
        ]
        for f in defaults:
            self.register(f)

    def register(self, fault: FaultDefinition):
        self.faults[fault.code] = fault
        if fault not in self.subsystems[fault.subsystem]:
            self.subsystems[fault.subsystem].append(fault)

    def get(self, code: str) -> Optional[FaultDefinition]:
        return self.faults.get(code)

    def list_all(self) -> List[FaultDefinition]:
        return list(self.faults.values())

    def list_by_subsystem(self, subsystem: SubsystemType) -> List[FaultDefinition]:
        return self.subsystems.get(subsystem, [])

    def _load_from_yaml(self, path: str):
        p = Path(config_path if (config_path := path) else "configs/fault_taxonomy.yaml")
        if not p.exists():
            return
        with open(p, "r") as f:
            data = yaml.safe_load(f)
        for cat in data.get("fault_categories", []):
            sub_str = cat.get("subsystem", "MECHANICAL")
            try:
                sub = SubsystemType(sub_str)
            except ValueError:
                sub = SubsystemType.MECHANICAL
            for fm in cat.get("fault_modes", []):
                sev_str = fm.get("severity", "WARNING")
                try:
                    sev = FaultSeverity(sev_str)
                except ValueError:
                    sev = FaultSeverity.WARNING
                f_def = FaultDefinition(
                    code=fm.get("code", "UNKNOWN"),
                    name=fm.get("name", "Unknown Fault"),
                    subsystem=sub,
                    severity=sev,
                    criticality_level=int(fm.get("criticality_level", 3)),
                    verification_status=fm.get("verification_status", "UNVERIFIED"),
                    physical_signature=fm.get("physical_signature", {}),
                    recommended_action=fm.get("recommended_action", "Investigate engine behavior."),
                )
                self.register(f_def)


default_fault_registry = FaultRegistry()
