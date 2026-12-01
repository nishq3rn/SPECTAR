"""
Project SPECTAR - Controlled Fault Injection Framework
Phase 4: Physics-Based Engine Simulation Foundation

Defines physically grounded engine degradation mechanisms and isolated transducer failures.
Maintains strict separation between internal state modifications (physical engine faults)
and observation channel corruptions (sensor faults).
"""

from dataclasses import dataclass
from typing import Dict, Any, List, Optional, Tuple
import numpy as np


@dataclass
class FaultConfig:
    """Configuration for a single controlled fault injection scenario."""
    fault_id: str  # Unique identifier (e.g. "INJECTOR_3_COKING", "EGT_3_DRIFT")
    fault_type: str  # "PHYSICAL_ENGINE_FAULT" or "SENSOR_MEASUREMENT_FAULT"
    target_channel_or_component: str  # Component (e.g. "cylinder_3", "radiator") or sensor channel (e.g. "egt_3")
    onset_time_sec: float  # Time at which fault injection commences
    progression_type: str  # "STEP", "LINEAR_RAMP", "INTERMITTENT"
    ramp_duration_sec: float = 30.0  # Time to transition from 0 to target severity
    target_severity: float = 1.0  # Maximum fault severity (0.0 = nominal, 1.0 = severe)
    bias_magnitude: float = 0.0  # For sensor bias (e.g. +25.0 °C)
    drift_rate_per_sec: float = 0.0  # For sensor drift (e.g. +0.2 °C/s)


class FaultInjectionEngine:
    """Evaluates time-varying fault progression and modifies internal states or measurements."""

    def __init__(self, active_faults: Optional[List[FaultConfig]] = None):
        self.active_faults = active_faults or []

    def compute_fault_severity(self, fault: FaultConfig, current_time_sec: float) -> float:
        """Calculates instantaneous severity (0.0 to target_severity) based on progression profile."""
        if current_time_sec < fault.onset_time_sec:
            return 0.0

        elapsed = current_time_sec - fault.onset_time_sec

        if fault.progression_type == "STEP":
            return fault.target_severity
        elif fault.progression_type == "LINEAR_RAMP":
            fraction = min(1.0, elapsed / max(1.0, fault.ramp_duration_sec))
            return float(fault.target_severity * fraction)
        elif fault.progression_type == "INTERMITTENT":
            # 30 seconds on, 15 seconds off cycle
            cycle = elapsed % 45.0
            return fault.target_severity if cycle < 30.0 else 0.0
        else:
            return fault.target_severity

    def get_physical_fault_parameters(self, current_time_sec: float) -> Dict[str, Any]:
        """
        Calculates instantaneous physical fault scaling factors for the engine plant model:
        - injector_scales: List[float] for cylinders 1..4 (1.0 = healthy, < 1.0 = coked)
        - combustion_efficiencies: List[float] (1.0 = healthy, 0.0 = misfire)
        - radiator_fouling_factor: float (0.0 = clean, 1.0 = totally blocked)
        - coolant_leak_factor: float (0.0 = full coolant, 1.0 = total loss)
        - oil_loss_factor: float (0.0 = full pressure, 1.0 = total pressure loss)
        - relief_valve_stuck: bool
        - intake_restriction_bar: float
        - intercooler_fouling: float
        """
        params = {
            "injector_scales": [1.0, 1.0, 1.0, 1.0],
            "combustion_efficiencies": [1.0, 1.0, 1.0, 1.0],
            "radiator_fouling_factor": 0.0,
            "coolant_leak_factor": 0.0,
            "oil_loss_factor": 0.0,
            "relief_valve_stuck": False,
            "intake_restriction_bar": 0.0,
            "intercooler_fouling": 0.0,
            "active_physical_faults": [],
        }

        for fault in self.active_faults:
            if fault.fault_type != "PHYSICAL_ENGINE_FAULT":
                continue

            sev = self.compute_fault_severity(fault, current_time_sec)
            if sev <= 0.0:
                continue

            params["active_physical_faults"].append((fault.fault_id, sev))

            f_id = fault.fault_id.upper()
            if "INJECTOR" in f_id and "COKING" in f_id:
                # e.g. INJECTOR_3_COKING: scale drops from 1.0 down to 0.50
                cyl_idx = int(fault.target_channel_or_component.split("_")[-1]) - 1
                if 0 <= cyl_idx < 4:
                    params["injector_scales"][cyl_idx] = 1.0 - 0.40 * sev

            elif "MISFIRE" in f_id:
                cyl_idx = int(fault.target_channel_or_component.split("_")[-1]) - 1
                if 0 <= cyl_idx < 4:
                    params["combustion_efficiencies"][cyl_idx] = 1.0 - 0.95 * sev

            elif "RADIATOR_FOULING" in f_id:
                params["radiator_fouling_factor"] = 0.65 * sev

            elif "COOLANT_LEAK" in f_id:
                params["coolant_leak_factor"] = 0.80 * sev

            elif "OIL_PRESSURE_LOSS" in f_id or "RELIEF_VALVE" in f_id:
                params["oil_loss_factor"] = 0.70 * sev
                params["relief_valve_stuck"] = True

            elif "INTAKE_RESTRICTION" in f_id:
                # Restriction up to 0.20 bar drop
                params["intake_restriction_bar"] = 0.20 * sev

            elif "INTERCOOLER_FOULING" in f_id:
                params["intercooler_fouling"] = 0.60 * sev

        return params

    def apply_sensor_faults(
        self,
        measurements: Dict[str, float],
        current_time_sec: float,
    ) -> Tuple[Dict[str, float], List[str]]:
        """
        Applies transducer errors (bias, drift, dropout) to measured telemetry channels.
        Leaves underlying internal physical states completely untouched.
        """
        corrupted = measurements.copy()
        active_sensor_faults = []

        for fault in self.active_faults:
            if fault.fault_type != "SENSOR_MEASUREMENT_FAULT":
                continue

            sev = self.compute_fault_severity(fault, current_time_sec)
            if sev <= 0.0:
                continue

            ch = fault.target_channel_or_component
            if ch not in corrupted:
                continue

            active_sensor_faults.append(fault.fault_id)
            elapsed = current_time_sec - fault.onset_time_sec

            f_id = fault.fault_id.upper()
            if "BIAS" in f_id:
                # Additive bias offset
                corrupted[ch] += fault.bias_magnitude * sev
            elif "DRIFT" in f_id:
                # Linear ramp drift: rate * elapsed
                corrupted[ch] += fault.drift_rate_per_sec * elapsed * sev
            elif "DROPOUT" in f_id:
                # Sensor signal drop to NaN
                corrupted[ch] = np.nan
            elif "NOISE" in f_id:
                # Elevated transducer flutter
                corrupted[ch] += float(np.random.normal(0.0, 5.0 * sev))

        return corrupted, active_sensor_faults
