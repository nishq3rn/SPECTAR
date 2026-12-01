"""
Project SPECTAR - Unit Standardisation & Conversion Registry.
Executes traceable, testable unit conversions across temperature, pressure,
rotational speed, and fuel flow measurements, preserving original raw channels.
"""

from typing import Dict, Any, Tuple, List, Optional
import numpy as np
import pandas as pd


CONVERSION_FUNCTIONS = {
    "none": lambda x: x,
    "degF_to_degC": lambda x: (x - 32.0) * (5.0 / 9.0),
    "K_to_degC": lambda x: x - 273.15,
    "degR_to_degC": lambda x: (x - 491.67) * (5.0 / 9.0),
    "PSI_to_bar": lambda x: x * 0.0689475729,
    "Pa_to_bar": lambda x: x / 100000.0,
    "Pa_to_kPa": lambda x: x / 1000.0,
    "kgf_cm2_to_bar": lambda x: x * 0.980665,
    "MPa_to_bar": lambda x: x * 10.0,
    "psia_to_bar": lambda x: x * 0.0689475729,
    "rad_s_to_RPM": lambda x: x * (60.0 / (2.0 * np.pi)),
    "GPH_to_L_h": lambda x: x * 3.785411784,
    "m3_h_to_L_h": lambda x: x * 1000.0,
    "BTU_lbm_to_kJ_kg": lambda x: x * 2.326,
    "map_v_to_kpa": lambda x: (x - 0.4) / 4.0 * 100.0 + 20.0,
    "tps_v_to_pct": lambda x: np.clip((x - 0.5) / 4.0 * 100.0, 0.0, 100.0),
}


class UnitConverter:
    """Executes unit conversions and records metadata in conversion registry."""

    def __init__(self):
        self.conversion_log: List[Dict[str, Any]] = []

    def fahrenheit_to_celsius(self, df: pd.DataFrame, col: str, target_col: str) -> pd.DataFrame:
        df_out = df.copy()
        if col in df_out.columns:
            df_out[target_col] = CONVERSION_FUNCTIONS["degF_to_degC"](df_out[col].astype(float))
            self.conversion_log.append({"channel": col, "target_channel": target_col, "formula": "(x - 32) * 5/9", "unit": "°C"})
        return df_out

    def psi_to_bar(self, df: pd.DataFrame, col: str, target_col: str) -> pd.DataFrame:
        df_out = df.copy()
        if col in df_out.columns:
            df_out[target_col] = CONVERSION_FUNCTIONS["PSI_to_bar"](df_out[col].astype(float))
            self.conversion_log.append({"channel": col, "target_channel": target_col, "formula": "x * 0.0689476", "unit": "bar"})
        return df_out

    def rad_s_to_rpm(self, df: pd.DataFrame, col: str, target_col: str) -> pd.DataFrame:
        df_out = df.copy()
        if col in df_out.columns:
            df_out[target_col] = CONVERSION_FUNCTIONS["rad_s_to_RPM"](df_out[col].astype(float))
            self.conversion_log.append({"channel": col, "target_channel": target_col, "formula": "x * (60 / 2pi)", "unit": "RPM"})
        return df_out

    def kelvin_to_celsius(self, df: pd.DataFrame, col: str, target_col: str) -> pd.DataFrame:
        df_out = df.copy()
        if col in df_out.columns:
            df_out[target_col] = CONVERSION_FUNCTIONS["K_to_degC"](df_out[col].astype(float))
            self.conversion_log.append({"channel": col, "target_channel": target_col, "formula": "x - 273.15", "unit": "°C"})
        return df_out

    def rankine_to_celsius(self, df: pd.DataFrame, col: str, target_col: str) -> pd.DataFrame:
        df_out = df.copy()
        if col in df_out.columns:
            df_out[target_col] = CONVERSION_FUNCTIONS["degR_to_degC"](df_out[col].astype(float))
            self.conversion_log.append({"channel": col, "target_channel": target_col, "formula": "(x - 491.67) * 5/9", "unit": "°C"})
        return df_out

    def pa_to_bar(self, df: pd.DataFrame, col: str, target_col: str) -> pd.DataFrame:
        df_out = df.copy()
        if col in df_out.columns:
            df_out[target_col] = CONVERSION_FUNCTIONS["Pa_to_bar"](df_out[col].astype(float))
            self.conversion_log.append({"channel": col, "target_channel": target_col, "formula": "x / 100000", "unit": "bar"})
        return df_out

    def gph_to_lph(self, df: pd.DataFrame, col: str, target_col: str) -> pd.DataFrame:
        df_out = df.copy()
        if col in df_out.columns:
            df_out[target_col] = CONVERSION_FUNCTIONS["GPH_to_L_h"](df_out[col].astype(float))
            self.conversion_log.append({"channel": col, "target_channel": target_col, "formula": "x * 3.78541", "unit": "L/h"})
        return df_out

    def standardize_dataframe(self, df: pd.DataFrame, mapping: Dict[str, str]) -> pd.DataFrame:
        df_out = df.copy()
        for src, dst in mapping.items():
            if src in df_out.columns:
                df_out[dst] = df_out[src]
                self.conversion_log.append({"channel": src, "target_channel": dst, "formula": "direct_identity", "unit": "standard"})
        return df_out

    @staticmethod
    def resolve_conversion_key(original_unit: str, target_unit: str) -> str:
        """Resolves conversion function key from unit pair."""
        orig = original_unit.lower().strip()
        targ = target_unit.lower().strip()

        if orig == targ:
            return "none"
        if orig in ("degf", "°f") and targ in ("degc", "°c"):
            return "degF_to_degC"
        if orig == "k" and targ in ("degc", "°c"):
            return "K_to_degC"
        if orig == "degr" and targ in ("degc", "°c"):
            return "degR_to_degC"
        if orig == "psi" and targ == "bar":
            return "PSI_to_bar"
        if orig == "pa" and targ == "bar":
            return "Pa_to_bar"
        if orig == "pa" and targ == "kpa":
            return "Pa_to_kPa"
        if orig in ("kgf/cm2", "kgf/cm^2") and targ == "bar":
            return "kgf_cm2_to_bar"
        if orig == "mpa" and targ == "bar":
            return "MPa_to_bar"
        if orig == "psia" and targ == "bar":
            return "psia_to_bar"
        if orig == "rad/s" and targ.upper() == "RPM":
            return "rad_s_to_RPM"
        if orig.upper() == "GPH" and targ in ("l/h", "l_h"):
            return "GPH_to_L_h"
        if orig == "m3/h" and targ in ("l/h", "l_h"):
            return "m3_h_to_L_h"
        if orig == "btu/lbm" and targ == "kj/kg":
            return "BTU_lbm_to_kJ_kg"
        return "none"

    @classmethod
    def convert_dataframe(
        cls,
        df: pd.DataFrame,
        channel_config: Dict[str, Dict[str, str]],
        dataset_id: str,
    ) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
        """Converts monitored dataframe channels and exports conversion registry records."""
        df_out = df.copy()
        registry_records = []

        for orig_col, meta in channel_config.items():
            if orig_col not in df_out.columns:
                continue

            standard_name = meta.get("standard_name", orig_col)
            orig_unit = meta.get("original_unit", "unknown")
            target_unit = meta.get("target_unit", "unknown")
            conv_formula = meta.get("conversion", "none")

            if conv_formula in ("(x - 0.4) / 4.0 * 100.0 + 20.0", "map_v_to_kpa"):
                func = CONVERSION_FUNCTIONS["map_v_to_kpa"]
            elif conv_formula in ("(x - 0.5) / 4.0 * 100.0", "tps_v_to_pct"):
                func = CONVERSION_FUNCTIONS["tps_v_to_pct"]
            else:
                key = cls.resolve_conversion_key(orig_unit, target_unit)
                func = CONVERSION_FUNCTIONS.get(key, lambda x: x)

            converted_series = func(df_out[orig_col].astype(float))
            df_out[standard_name] = converted_series

            registry_records.append({
                "dataset_id": dataset_id,
                "original_column": orig_col,
                "standardized_column": standard_name,
                "original_unit": orig_unit,
                "standardized_unit": target_unit,
                "conversion_formula": conv_formula,
                "original_min": round(float(df_out[orig_col].min()), 4),
                "original_max": round(float(df_out[orig_col].max()), 4),
                "converted_min": round(float(converted_series.min()), 4),
                "converted_max": round(float(converted_series.max()), 4),
            })

        return df_out, registry_records
