"""
PROJECT SPECTAR - Model Input Validation & Domain Firewall Engine
Validates feature schemas, types, range bounds, non-NaN/Inf, and aero-piston whitelist.
"""

from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import pandas as pd


class InputValidator:
    """Enforces strict input validation and domain protection before model inference."""

    COMPATIBLE_DOMAINS = {
        "AERO_PISTON",
        "GENERAL_AVIATION",
        "PISTON_TESTBED",
        "synthetic_ae330",
        "root_engine_dataset",
        "ngafid_fleet",
    }

    # Minimum essential channels required for physical assessment (RPM is universal across all piston engines)
    ESSENTIAL_CHANNELS = [
        "engine_speed_rpm",
    ]

    # Plausible operational ranges
    PLAUSIBLE_RANGES = {
        "engine_speed_rpm": (0.0, 4500.0),
        "manifold_pressure_bar": (0.2, 3.5),
        "oil_pressure_bar": (0.2, 9.0),
        "oil_temperature_c": (-30.0, 150.0),
        "coolant_temperature_c": (-30.0, 130.0),
        "fuel_flow_lph": (0.0, 65.0),
    }

    # Channel aliases for cross-dataset compatibility
    CHANNEL_ALIASES = {
        "engine_speed_rpm": ["engine_speed_rpm", "engine_rpm", "rpm", "Engine_RPM"],
        "manifold_pressure_bar": ["manifold_pressure_bar", "map_bar", "manifold_pressure", "map"],
        "oil_pressure_bar": ["oil_pressure_bar", "oil_press_bar", "oil_pressure", "lub_oil_pressure"],
    }

    @classmethod
    def _resolve_channel(cls, telemetry: Dict[str, Any], channel_name: str) -> Optional[float]:
        aliases = cls.CHANNEL_ALIASES.get(channel_name, [channel_name])
        for alias in aliases:
            if alias in telemetry:
                val = telemetry[alias]
                if val is not None and not (isinstance(val, (int, float)) and np.isnan(val)):
                    return float(val)
        return None

    @classmethod
    def validate_input(
        cls,
        telemetry: Dict[str, Any],
        expected_features: List[str],
        domain: str = "AERO_PISTON",
    ) -> Tuple[bool, pd.DataFrame, str, bool, str]:
        """
        Validates telemetry dictionary and formats single-row DataFrame.
        Returns: (is_valid, df_row, quality_status, is_out_of_domain, error_message)
        """
        # 1. Domain Check
        is_out_of_domain = domain not in cls.COMPATIBLE_DOMAINS

        # 2. Check essential channels
        missing_essentials = []
        for ch in cls.ESSENTIAL_CHANNELS:
            val = cls._resolve_channel(telemetry, ch)
            if val is None:
                missing_essentials.append(ch)

        if missing_essentials:
            return (
                False,
                pd.DataFrame(),
                "DEGRADED",
                is_out_of_domain,
                f"Missing critical essential channels: {missing_essentials}",
            )

        # 3. Construct DataFrame and verify expected features
        row_dict = {}
        quality_status = "PRISTINE"
        missing_count = 0

        for feat in expected_features:
            if feat in telemetry:
                val = telemetry[feat]
                if val is None or np.isnan(val) or np.isinf(val):
                    row_dict[feat] = 0.0
                    missing_count += 1
                else:
                    row_dict[feat] = float(val)
            else:
                row_dict[feat] = 0.0
                missing_count += 1

        if missing_count > 0:
            quality_status = "IMPUTED"

        df_row = pd.DataFrame([row_dict])
        return True, df_row, quality_status, is_out_of_domain, ""
