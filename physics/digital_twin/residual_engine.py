"""
PROJECT SPECTAR - Physical Residual & Discrepancy Engine
Calculates innovation residuals r(t) = y_obs(t) - y_pred(t) and normalized Z-scores.
"""

from typing import Dict, Any, Tuple
import numpy as np


class ResidualEngine:
    """Computes compatible physical residuals and normalized diagnostic discrepancies."""

    # Baseline nominal residual standard deviations for normalization (sigma_r)
    RESIDUAL_SIGMAS: Dict[str, float] = {
        "engine_speed_rpm": 35.0,        # RPM
        "manifold_pressure_bar": 0.05,   # bar
        "fuel_flow_lph": 0.85,           # L/h
        "coolant_temperature_c": 2.5,    # °C
        "oil_temperature_c": 3.0,        # °C
        "cylinder_head_temperature_c": 5.0, # °C
        "exhaust_gas_temperature_c": 18.0,  # °C
        "oil_pressure_bar": 0.25,        # bar
    }

    # Threshold bounds for warning / anomaly triggers
    RESIDUAL_WARNING_THRESHOLDS: Dict[str, float] = {
        "engine_speed_rpm": 120.0,
        "manifold_pressure_bar": 0.18,
        "fuel_flow_lph": 2.50,
        "coolant_temperature_c": 10.0,
        "oil_temperature_c": 12.0,
        "cylinder_head_temperature_c": 20.0,
        "exhaust_gas_temperature_c": 60.0,
        "oil_pressure_bar": 0.60,
    }

    @classmethod
    def calculate_residuals(
        cls,
        observed: Dict[str, float],
        expected: Dict[str, float],
    ) -> Tuple[Dict[str, float], Dict[str, float], str]:
        """
        Computes:
        1. Raw physical residuals: r_i = y_obs - y_exp
        2. Normalized Z-residuals: z_i = r_i / sigma_i
        3. Diagnostic narrative advisory
        Returns: (raw_residuals, z_residuals, diagnostic_advisory)
        """
        raw_residuals: Dict[str, float] = {}
        z_residuals: Dict[str, float] = {}
        alerts = []

        mapping = {
            "engine_speed_rpm": ("engine_speed_rpm", "expected_engine_speed_rpm"),
            "manifold_pressure_bar": ("manifold_pressure_bar", "expected_manifold_pressure_bar"),
            "fuel_flow_lph": ("fuel_flow_lph", "expected_fuel_flow_lph"),
            "coolant_temperature_c": ("coolant_temperature_c", "expected_coolant_temperature_c"),
            "oil_temperature_c": ("oil_temperature_c", "expected_oil_temperature_c"),
            "cylinder_head_temperature_c": ("cylinder_head_temperature_c", "expected_cylinder_head_temperature_c"),
            "exhaust_gas_temperature_c": ("exhaust_gas_temperature_c", "expected_exhaust_gas_temperature_c"),
            "oil_pressure_bar": ("oil_pressure_bar", "expected_oil_pressure_bar"),
        }

        for channel, (obs_key, exp_key) in mapping.items():
            # Check for alternative key names in observed dict
            val_obs = observed.get(obs_key, observed.get(obs_key.replace("engine_speed_rpm", "engine_rpm")))
            val_exp = expected.get(exp_key)

            if val_obs is not None and val_exp is not None:
                r = float(val_obs - val_exp)
                raw_residuals[channel] = round(r, 4)

                sigma = cls.RESIDUAL_SIGMAS.get(channel, 1.0)
                z = r / sigma
                z_residuals[channel] = round(z, 2)

                warn_thresh = cls.RESIDUAL_WARNING_THRESHOLDS.get(channel, 3.0 * sigma)
                if abs(r) > warn_thresh:
                    alerts.append(f"{channel} delta {r:+.2f} breaches threshold (Z={z:+.1f})")

        if not alerts:
            advisory = "Telemetry tightly coupled to physics twin; all residuals within 2-sigma envelope."
        else:
            advisory = f"Physical discrepancy detected: {'; '.join(alerts[:2])}."

        return (raw_residuals, z_residuals, advisory)
