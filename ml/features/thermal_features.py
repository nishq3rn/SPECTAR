"""
PROJECT SPECTAR - Thermal Engineering Feature Extraction
Calculates multi-cylinder thermal dispersion, heat rejection gradients,
and cross-thermal ratios based on aero-piston heat transfer dynamics.
"""

from typing import List, Optional, Dict
import pandas as pd
import numpy as np


class ThermalFeatureExtractor:
    """Computes specialized thermal monitoring features for aero-piston power plants."""

    @staticmethod
    def compute_temperature_spread(df: pd.DataFrame, temp_columns: List[str]) -> pd.Series:
        """
        Calculates instantaneous spread across multiple cylinder temperature probes:
        Spread = max(T_1..n) - min(T_1..n)
        """
        available = [c for c in temp_columns if c in df.columns]
        if len(available) < 2:
            return pd.Series(0.0, index=df.index)

        sub = df[available]
        return (sub.max(axis=1) - sub.min(axis=1)).fillna(0.0)

    @staticmethod
    def compute_egt_to_cht_ratio(
        df: pd.DataFrame,
        egt_col: str = "egt_avg_c",
        cht_col: str = "cht_avg_c",
    ) -> pd.Series:
        """
        Calculates ratio of EGT to CHT: T_egt / T_cht.
        In normal combustion, EGT is ~650-750 °C and CHT is ~120-160 °C (ratio ~4.5 - 5.5).
        Combustion misfire or valve leak causes this ratio to collapse sharply.
        """
        if egt_col not in df.columns or cht_col not in df.columns:
            return pd.Series(0.0, index=df.index)

        egt = pd.to_numeric(df[egt_col], errors="coerce")
        cht = pd.to_numeric(df[cht_col], errors="coerce").clip(lower=10.0)
        return (egt / cht).fillna(0.0)

    @staticmethod
    def compute_oil_coolant_gradient(
        df: pd.DataFrame,
        oil_col: str = "oil_temperature_c",
        coolant_col: str = "coolant_temperature_c",
    ) -> pd.Series:
        """
        Calculates thermal difference between engine oil and coolant jacket: T_oil - T_cool.
        Elevated gradient indicates oil cooler clogging or excessive bearing friction.
        """
        if oil_col not in df.columns or coolant_col not in df.columns:
            return pd.Series(0.0, index=df.index)

        return (df[oil_col] - df[coolant_col]).fillna(0.0)

    @staticmethod
    def compute_coolant_ambient_lift(
        df: pd.DataFrame,
        coolant_col: str = "coolant_temperature_c",
        ambient_col: str = "ambient_temperature_c",
    ) -> pd.Series:
        """
        Calculates heat rejection driving gradient: T_cool - T_amb.
        Radiator fouling causes this temperature lift to expand under steady flight conditions.
        """
        if coolant_col not in df.columns or ambient_col not in df.columns:
            return pd.Series(0.0, index=df.index)

        return (df[coolant_col] - df[ambient_col]).fillna(0.0)

    @staticmethod
    def compute_cylinder_deviations(
        df: pd.DataFrame,
        cyl_columns: List[str],
        prefix: str = "cht",
    ) -> pd.DataFrame:
        """
        Computes per-cylinder deviation from the instantaneous multi-cylinder mean:
        Delta_T_i = T_i - mean(T_1..4).
        """
        available = [c for c in cyl_columns if c in df.columns]
        out = pd.DataFrame(index=df.index)
        if len(available) < 2:
            return out

        mean_val = df[available].mean(axis=1)
        for c in available:
            out[f"{c}_dev_from_mean"] = (df[c] - mean_val).fillna(0.0)

        return out

    @classmethod
    def extract_thermal_suite(cls, df: pd.DataFrame) -> pd.DataFrame:
        """Generates all applicable thermal features based on available columns."""
        out = pd.DataFrame(index=df.index)

        # 1. CHT Spread
        cht_cols = [c for c in ["E1 CHT1", "E1 CHT2", "E1 CHT3", "E1 CHT4", "cht_1_c", "cht_2_c", "cht_3_c", "cht_4_c"] if c in df.columns]
        if len(cht_cols) >= 2:
            out["cht_spread_c"] = cls.compute_temperature_spread(df, cht_cols)
            devs = cls.compute_cylinder_deviations(df, cht_cols, prefix="cht")
            for col in devs.columns:
                out[col] = devs[col]

        # 2. EGT Spread
        egt_cols = [c for c in ["E1 EGT1", "E1 EGT2", "E1 EGT3", "E1 EGT4", "egt_1_c", "egt_2_c", "egt_3_c", "egt_4_c", "No.1 Exh.Gas Temp.", "No.2 Exh.Gas Temp.", "No.3 Exh.Gas Temp."] if c in df.columns]
        if len(egt_cols) >= 2:
            out["egt_spread_c"] = cls.compute_temperature_spread(df, egt_cols)
            devs = cls.compute_cylinder_deviations(df, egt_cols, prefix="egt")
            for col in devs.columns:
                out[col] = devs[col]

        # 3. EGT-to-CHT Ratio
        egt_avg = "egt_avg_c" if "egt_avg_c" in df.columns else ("E1 EGT1" if "E1 EGT1" in df.columns else None)
        cht_avg = "cht_avg_c" if "cht_avg_c" in df.columns else ("E1 CHT1" if "E1 CHT1" in df.columns else None)
        if egt_avg and cht_avg:
            out["egt_to_cht_ratio"] = cls.compute_egt_to_cht_ratio(df, egt_avg, cht_avg)

        # 4. Oil-to-Coolant Gradient
        oil_col = "oil_temperature_c" if "oil_temperature_c" in df.columns else ("E1 OilT" if "E1 OilT" in df.columns else None)
        cool_col = "coolant_temperature_c" if "coolant_temperature_c" in df.columns else ("Cooling Water Out" if "Cooling Water Out" in df.columns else None)
        if oil_col and cool_col:
            out["oil_to_coolant_diff_c"] = cls.compute_oil_coolant_gradient(df, oil_col, cool_col)

        # 5. Coolant-to-Ambient Lift
        amb_col = "ambient_temperature_c" if "ambient_temperature_c" in df.columns else ("OAT" if "OAT" in df.columns else None)
        if cool_col and amb_col:
            out["coolant_to_ambient_lift_c"] = cls.compute_coolant_ambient_lift(df, cool_col, amb_col)

        return out
