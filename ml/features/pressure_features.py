"""
PROJECT SPECTAR - Pressure Engineering Feature Extraction
Calculates turbocharger compressor boost ratios, lubrication pressure stability,
and hydraulic health indicators for aero-piston engines.
"""

from typing import Optional
import numpy as np
import pandas as pd


class PressureFeatureExtractor:
    """Computes pressure dynamics, turbocharger boost indices, and lubrication metrics."""

    @staticmethod
    def compute_boost_ratio(
        df: pd.DataFrame,
        map_col: str = "manifold_pressure_bar",
        amb_col: str = "ambient_pressure_bar",
    ) -> pd.Series:
        """
        Calculates compressor boost pressure ratio: P_im / P_amb.
        Normal aspirated: ~0.95 - 1.0.
        Turbocharged aero-diesel: 1.5 - 3.1.
        Boost ratio collapse indicates wastegate failure, turbocharger seizure, or intake duct leak.
        """
        if map_col not in df.columns or amb_col not in df.columns:
            return pd.Series(1.0, index=df.index)

        p_map = pd.to_numeric(df[map_col], errors="coerce").fillna(1.0)
        p_amb = pd.to_numeric(df[amb_col], errors="coerce").fillna(1.0).clip(lower=0.2)
        return (p_map / p_amb).fillna(1.0)

    @staticmethod
    def compute_oil_pressure_to_rpm_ratio(
        df: pd.DataFrame,
        oil_p_col: str = "oil_pressure_bar",
        rpm_col: str = "engine_speed_rpm",
    ) -> pd.Series:
        """
        Calculates normalized oil pressure delivery index: P_oil / (N / 1000).
        Positive-displacement oil pump flow scales linearly with RPM until relief valve bypass.
        Sharp drop in this ratio indicates pump cavitation, oil thinning, or relief valve stuck open.
        """
        if oil_p_col not in df.columns or rpm_col not in df.columns:
            return pd.Series(0.0, index=df.index)

        p_oil = pd.to_numeric(df[oil_p_col], errors="coerce").fillna(0.0)
        rpm = pd.to_numeric(df[rpm_col], errors="coerce").fillna(0.0).clip(lower=500.0) / 1000.0
        return (p_oil / rpm).fillna(0.0)

    @classmethod
    def extract_pressure_suite(cls, df: pd.DataFrame) -> pd.DataFrame:
        """Generates all applicable pressure features."""
        out = pd.DataFrame(index=df.index)

        # Manifold pressure
        map_col = None
        for candidate in ["manifold_pressure_bar", "intake_manifold_pressure", "MAP", "Charge Air Press."]:
            if candidate in df.columns:
                map_col = candidate
                break

        # Ambient pressure
        amb_col = None
        for candidate in ["ambient_pressure_bar", "ambient_pressure", "ambient_pressure_hpa", "Atmospheric Press"]:
            if candidate in df.columns:
                amb_col = candidate
                break

        # Oil pressure
        oil_p_col = None
        for candidate in ["oil_pressure_bar", "E1 OilP", "LO Pump Press"]:
            if candidate in df.columns:
                oil_p_col = candidate
                break

        # RPM
        rpm_col = None
        for candidate in ["engine_speed_rpm", "E1 RPM", "rpm", "engine_speed", "RPM", "Engine Speed"]:
            if candidate in df.columns:
                rpm_col = candidate
                break

        if map_col:
            s_map = pd.to_numeric(df[map_col], errors="coerce").fillna(1.0)
            r_mean = s_map.rolling(window=10, min_periods=2).mean().clip(lower=0.1)
            r_std = s_map.rolling(window=10, min_periods=2).std().fillna(0.0)
            out["map_stability_cv_10"] = (r_std / r_mean).fillna(0.0)

            if amb_col:
                out["boost_pressure_ratio"] = cls.compute_boost_ratio(df, map_col, amb_col)

        if oil_p_col:
            s_oil = pd.to_numeric(df[oil_p_col], errors="coerce").fillna(0.0)
            r_mean = s_oil.rolling(window=10, min_periods=2).mean().clip(lower=0.1)
            r_std = s_oil.rolling(window=10, min_periods=2).std().fillna(0.0)
            out["oil_pressure_stability_cv_10"] = (r_std / r_mean).fillna(0.0)

            if rpm_col:
                out["oil_pressure_to_rpm_ratio"] = cls.compute_oil_pressure_to_rpm_ratio(df, oil_p_col, rpm_col)

        return out
