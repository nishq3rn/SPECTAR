"""
PROJECT SPECTAR - Diagnostic Capabilities Engine
Evaluates whether specific failure modes can be diagnosed given the current sensor suite,
operating regime, and dataset domain compatibility.
"""

from typing import Dict, List, Set, Optional, Any
from dataclasses import dataclass
from .fault_registry import FaultDefinition, FaultRegistry, default_fault_registry


@dataclass
class CapabilityAssessment:
    fault_code: str
    is_supported: bool
    confidence_cap: float
    missing_sensors: List[str]
    domain_status: str
    reasons: List[str]


class DiagnosticCapabilityManager:
    """Evaluates real-time diagnostic feasibility against available telemetry and domain."""

    def __init__(self, registry: Optional[FaultRegistry] = None):
        self.registry = registry or default_fault_registry
        # Minimal required sensors per fault code
        self.required_sensors_map: Dict[str, List[str]] = {
            "FAULT_RAD_FOULING": ["coolant_temperature_c", "oil_temperature_c"],
            "FAULT_COOLANT_LEAK": ["coolant_temperature_c", "cylinder_head_temperature_c"],
            "FAULT_OIL_PRESS_LOSS": ["oil_pressure_bar", "engine_speed_rpm"],
            "FAULT_OIL_OVERHEAT": ["oil_temperature_c", "oil_pressure_bar"],
            "FAULT_INTAKE_RESTRICTION": ["manifold_pressure_bar", "engine_speed_rpm"],
            "FAULT_TURBO_WASTEGATE": ["manifold_pressure_bar"],
            "FAULT_INJECTOR_COKING": ["fuel_flow_lph"],
            "FAULT_FUEL_PRESSURE_DROP": ["fuel_flow_lph", "engine_speed_rpm"],
            "FAULT_HIGH_VIBRATION": ["engine_speed_rpm"],
            "FAULT_GOVERNOR_HUNTING": ["engine_speed_rpm"],
            "FAULT_CYLINDER_MISFIRE": ["engine_speed_rpm"],
            "FAULT_SENSOR_DRIFT": [],
            "FAULT_SENSOR_DROPOUT_OR_STUCK": [],
        }
        self.certified_domains: Set[str] = {
            "AERO_PISTON",
            "AERO_PISTON_SYNTHETIC",
            "PISTON_ENGINE_TESTBED",
            "GENERAL_AVIATION_FLEET",
        }

    def evaluate_capability(
        self,
        fault_code: str,
        available_sensors: Set[str],
        domain: str = "AERO_PISTON",
        is_transient: bool = False,
    ) -> CapabilityAssessment:
        f_def = self.registry.get(fault_code)
        if not f_def:
            return CapabilityAssessment(
                fault_code=fault_code,
                is_supported=False,
                confidence_cap=0.0,
                missing_sensors=[],
                domain_status="UNKNOWN_FAULT",
                reasons=[f"Fault code {fault_code} not found in taxonomy."],
            )

        req_sensors = self.required_sensors_map.get(fault_code, [])
        missing = [s for s in req_sensors if s not in available_sensors]
        reasons = []
        is_supported = True
        confidence_cap = 1.0

        # Domain Check
        domain_upper = domain.upper()
        if domain_upper not in self.certified_domains:
            domain_status = "UNCERTIFIED_CROSS_DOMAIN"
            reasons.append(
                f"Domain {domain} is non-aero piston. Diagnostic claims restricted to exploratory."
            )
            confidence_cap = min(confidence_cap, 0.40)
        else:
            domain_status = "CERTIFIED_DOMAIN"

        # Missing Sensor Check
        if missing:
            is_supported = False
            confidence_cap = 0.0
            reasons.append(f"Missing mandatory sensors for {fault_code}: {', '.join(missing)}")

        # Transient Operational State Check
        if is_transient and fault_code in {"FAULT_RAD_FOULING", "FAULT_INTAKE_RESTRICTION"}:
            confidence_cap = min(confidence_cap, 0.50)
            reasons.append("Transient power state suppresses steady-state thermodynamic evaluation.")

        return CapabilityAssessment(
            fault_code=fault_code,
            is_supported=is_supported,
            confidence_cap=confidence_cap,
            missing_sensors=missing,
            domain_status=domain_status,
            reasons=reasons,
        )


default_capability_manager = DiagnosticCapabilityManager()
