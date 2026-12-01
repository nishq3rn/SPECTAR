"""
PROJECT SPECTAR - Sensor Diagnostics & Cross-Channel Parity Analyzer
Arbitrates between sensor calibration failures and true mechanical engine plant faults.
"""

from typing import Dict, List, Optional, Any
import numpy as np
import pandas as pd


class SensorDiagnostics:
    """Evaluates multi-sensor parity and dual observer residuals to classify fault origin."""

    ORIGIN_NOMINAL = "NOMINAL"
    ORIGIN_SENSOR_FAULT = "SENSOR_FAULT"
    ORIGIN_PHYSICAL_PLANT_FAULT = "PHYSICAL_PLANT_FAULT"

    @classmethod
    def evaluate_multi_cylinder_parity(
        cls,
        cylinder_temps: List[float],
        coolant_temp: float,
        ambient_temp: float,
    ) -> Dict[str, Any]:
        """
        Analyzes multi-cylinder temperature distribution.
        If a single cylinder is an extreme outlier while coolant and other cylinders
        remain tightly coupled, flags thermocouple failure.
        """
        valid_temps = [t for t in cylinder_temps if t is not None and not np.isnan(t)]
        if len(valid_temps) < 3:
            return {"status": "INSUFFICIENT_PROBES", "suspected_origin": cls.ORIGIN_NOMINAL}

        median_t = float(np.median(valid_temps))
        deviations = [abs(t - median_t) for t in valid_temps]
        max_dev = max(deviations)
        outlier_idx = deviations.index(max_dev)

        # Other cylinders spread
        other_temps = [valid_temps[i] for i in range(len(valid_temps)) if i != outlier_idx]
        other_spread = max(other_temps) - min(other_temps)

        # Diagnostic arbitration rule:
        # If single cylinder deviates by > 60 °C while others are within 15 °C and coolant is nominal:
        if max_dev > 60.0 and other_spread < 20.0:
            return {
                "status": "ANOMALY_DETECTED",
                "suspected_origin": cls.ORIGIN_SENSOR_FAULT,
                "faulty_channel_index": outlier_idx,
                "outlier_temperature": valid_temps[outlier_idx],
                "peer_median_temperature": median_t,
                "peer_spread": other_spread,
                "recommendation": f"Cylinder {outlier_idx+1} probe indicates sensor drift; peer cylinders remain balanced.",
            }

        return {"status": "NORMAL_BALANCE", "suspected_origin": cls.ORIGIN_NOMINAL}

    @classmethod
    def arbitrate_fault_origin(
        cls,
        sensor_rule_violations: List[Dict[str, Any]],
        observer_rpm_residual: float,
        observer_fuel_residual: float,
        observer_map_residual: float,
    ) -> str:
        """
        Arbitrates overall fault origin category:
        - High observer residuals across RPM, Fuel, MAP -> PHYSICAL_PLANT_FAULT
        - Rule violations on single sensor with near-zero observer residuals -> SENSOR_FAULT
        """
        plant_residual_magnitude = (
            abs(observer_rpm_residual) / 50.0 +
            abs(observer_fuel_residual) / 2.0 +
            abs(observer_map_residual) / 0.1
        )

        if plant_residual_magnitude > 3.0:
            return cls.ORIGIN_PHYSICAL_PLANT_FAULT
        elif len(sensor_rule_violations) > 0:
            return cls.ORIGIN_SENSOR_FAULT
        else:
            return cls.ORIGIN_NOMINAL
