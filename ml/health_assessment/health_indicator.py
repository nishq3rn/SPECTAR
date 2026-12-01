"""
PROJECT SPECTAR - Composite Health Index (CHI) Engine
Calculates deterministic multi-attribute health metrics grounded in physical observer residuals.
"""

from typing import Dict, List, Optional, Any
import numpy as np
import pandas as pd


class CompositeHealthIndexCalculator:
    """Computes transparent, physics-grounded health index from multi-sensor telemetry."""

    STATUS_OPTIMAL = "OPTIMAL"
    STATUS_GOOD = "GOOD"
    STATUS_CAUTION = "CAUTION"
    STATUS_DEGRADED = "DEGRADED"
    STATUS_CRITICAL = "CRITICAL"

    # Default weights for physical penalty terms
    W_OBSERVER = 0.30
    W_THERMAL = 0.25
    W_LUBRICATION = 0.25
    W_MECHANICAL = 0.20

    @classmethod
    def get_health_status(cls, chi: float) -> str:
        """Assigns standardized operational health tier based on CHI score."""
        if chi >= 90.0:
            return cls.STATUS_OPTIMAL
        elif chi >= 75.0:
            return cls.STATUS_GOOD
        elif chi >= 50.0:
            return cls.STATUS_CAUTION
        elif chi >= 25.0:
            return cls.STATUS_DEGRADED
        else:
            return cls.STATUS_CRITICAL

    @classmethod
    def calculate_health_index(
        cls,
        telemetry: Dict[str, float],
        observer_residuals: Optional[Dict[str, float]] = None,
    ) -> Dict[str, Any]:
        """Calculates single-sample CHI and detailed penalty breakdown."""
        obs = observer_residuals or {}

        # 1. Observer Residual Penalty (w1 = 0.30)
        r_rpm = abs(obs.get("rpm_model_residual", 0.0))
        r_map = abs(obs.get("map_model_residual", 0.0))
        r_fuel = abs(obs.get("fuel_flow_model_residual", 0.0))
        r_oil = abs(obs.get("oil_pressure_model_residual", 0.0))

        p_obs = min(
            100.0,
            35.0 * (r_rpm / 80.0 + r_map / 0.25 + r_fuel / 2.5 + r_oil / 0.5)
        )

        # 2. Thermal Envelope & Dispersion Penalty (w2 = 0.25)
        cht = telemetry.get("cht_avg_c", telemetry.get("cht_c", 120.0))
        coolant = telemetry.get("coolant_temperature_c", 82.0)
        cht_spread = telemetry.get("cht_spread_c", 5.0)

        p_cht_limit = max(0.0, (cht - 140.0) / (170.0 - 140.0) * 100.0)
        p_cool_limit = max(0.0, (coolant - 90.0) / (105.0 - 90.0) * 100.0)
        p_spread = max(0.0, (cht_spread - 20.0) / (45.0 - 20.0) * 50.0)
        p_thermal = min(100.0, p_cht_limit + p_cool_limit + p_spread)

        # 3. Lubrication Hydraulic Penalty (w3 = 0.25)
        oil_p = telemetry.get("oil_pressure_bar", 4.5)
        rpm = telemetry.get("engine_speed_rpm", telemetry.get("rpm", 2200.0))
        rpm_k = max(0.5, rpm / 1000.0)
        oil_delivery_index = oil_p / rpm_k

        # Expected index is ~2.0 - 2.5 bar/kRPM; collapses below 1.2
        p_lube = min(100.0, 100.0 * max(0.0, (2.2 - oil_delivery_index) / (2.2 - 1.0)))

        # 4. Mechanical Rotational Stability Penalty (w4 = 0.20)
        cv_rpm = telemetry.get("rpm_stability_cv_10", 0.01)
        # Normal CV < 0.015 (1.5%); severe hunting > 0.040 (4.0%)
        p_mech = min(100.0, 100.0 * max(0.0, (cv_rpm - 0.015) / (0.040 - 0.015)))

        # Total Composite Health Index
        total_penalty = (
            cls.W_OBSERVER * p_obs +
            cls.W_THERMAL * p_thermal +
            cls.W_LUBRICATION * p_lube +
            cls.W_MECHANICAL * p_mech
        )

        chi = float(np.clip(100.0 - total_penalty, 0.0, 100.0))
        status = cls.get_health_status(chi)

        return {
            "composite_health_index": round(chi, 2),
            "health_status": status,
            "penalties": {
                "observer_residual_penalty": round(p_obs, 2),
                "thermal_penalty": round(p_thermal, 2),
                "lubrication_penalty": round(p_lube, 2),
                "mechanical_penalty": round(p_mech, 2),
            },
            "primary_stressor": max(
                [
                    ("Observer Discrepancy", p_obs),
                    ("Thermal Stress", p_thermal),
                    ("Hydraulic Degradation", p_lube),
                    ("Rotational Instability", p_mech),
                ],
                key=lambda x: x[1]
            )[0] if total_penalty > 5.0 else "None",
        }
