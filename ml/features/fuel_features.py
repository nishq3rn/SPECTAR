"""
PROJECT SPECTAR - Fuel System Feature Extraction
Computes per-cycle fuel delivery rates, fuel-flow-to-speed indices,
and volumetric fuel stability metrics.
"""

from typing import Optional
import numpy as np
import pandas as pd


class FuelFeatureExtractor:
    """Computes fuel system dynamics and injection efficiency features."""

    @staticmethod
    def compute_fuel_per_rpm(
        df: pd.DataFrame,
        fuel_col: str = "fuel_flow_lph",
        rpm_col: str = "engine_speed_rpm",
    ) -> pd.Series:
        """
        Calculates fuel delivery per 1000 RPM: (Fuel Flow L/h) / (RPM / 1000).
        Directly proportional to fuel injection volume delivered per cylinder per stroke.
        Injector nozzle clogging reduces this index under full throttle demand.
        """
        if fuel_col not in df.columns or rpm_col not in df.columns:
            return pd.Series(0.0, index=df.index)

        fuel = pd.to_numeric(df[fuel_col], errors="coerce").fillna(0.0)
        rpm = pd.to_numeric(df[rpm_col], errors="coerce").fillna(0.0).clip(lower=500.0) / 1000.0
        return (fuel / rpm).fillna(0.0)

    @classmethod
    def extract_fuel_suite(cls, df: pd.DataFrame) -> pd.DataFrame:
        """Generates all applicable fuel system features."""
        out = pd.DataFrame(index=df.index)

        # Resolve fuel flow column
        fuel_col = None
        for candidate in ["fuel_flow_lph", "E1 FFlow", "fuel_flow_l_h", "Consumption L/H", "Fuel Flow"]:
            if candidate in df.columns:
                fuel_col = candidate
                break

        # Resolve RPM
        rpm_col = None
        for candidate in ["engine_speed_rpm", "E1 RPM", "rpm", "engine_speed", "RPM", "Engine Speed"]:
            if candidate in df.columns:
                rpm_col = candidate
                break

        # Resolve Power
        power_col = None
        for candidate in ["brake_power_kw", "Power"]:
            if candidate in df.columns:
                power_col = candidate
                break

        if fuel_col:
            s_fuel = pd.to_numeric(df[fuel_col], errors="coerce").fillna(0.0)
            r_mean = s_fuel.rolling(window=10, min_periods=2).mean().clip(lower=0.5)
            r_std = s_fuel.rolling(window=10, min_periods=2).std().fillna(0.0)
            out["fuel_flow_stability_cv_10"] = (r_std / r_mean).fillna(0.0)
            out["fuel_flow_diff_1"] = s_fuel.diff().fillna(0.0)

            if rpm_col:
                out["fuel_per_krpm"] = cls.compute_fuel_per_rpm(df, fuel_col, rpm_col)

            if power_col:
                s_power = pd.to_numeric(df[power_col], errors="coerce").fillna(0.0).clip(lower=5.0)
                out["fuel_flow_to_power_ratio"] = (s_fuel / s_power).fillna(0.0)

        return out
