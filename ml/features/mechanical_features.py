"""
PROJECT SPECTAR - Mechanical Engineering Feature Extraction
Calculates crankshaft rotational stability, governor hunting,
rotational acceleration, and structural vibration metrics.
"""

from typing import Optional
import numpy as np
import pandas as pd


class MechanicalFeatureExtractor:
    """Computes mechanical, rotational, and vibration diagnostic features."""

    @staticmethod
    def compute_rpm_stability(series: pd.Series, window: int = 10) -> pd.Series:
        """
        Calculates RPM stability coefficient of variation: sigma_rpm / mean_rpm.
        Normal governor tracking yields CV < 0.015 (1.5%).
        Governor hunting, cylinder misfires, or fuel cavitation cause instability spikes.
        """
        r_mean = series.rolling(window=window, min_periods=2).mean().clip(lower=100.0)
        r_std = series.rolling(window=window, min_periods=2).std().fillna(0.0)
        return (r_std / r_mean).fillna(0.0)

    @staticmethod
    def compute_rpm_hunting_amplitude(series: pd.Series, window: int = 10) -> pd.Series:
        """
        Calculates peak-to-peak engine speed hunting range over the rolling window:
        Hunting = max(N) - min(N).
        """
        r_max = series.rolling(window=window, min_periods=2).max()
        r_min = series.rolling(window=window, min_periods=2).min()
        return (r_max - r_min).fillna(0.0)

    @staticmethod
    def compute_rotational_acceleration(
        series: pd.Series,
        time_series: Optional[pd.Series] = None,
        default_dt_sec: float = 1.0,
    ) -> pd.Series:
        """
        Calculates angular acceleration d(omega)/dt in rad/s^2:
        omega = RPM * (2*pi/60); d(omega)/dt = (omega[k] - omega[k-1]) / dt.
        """
        omega = series * (2.0 * np.pi / 60.0)
        d_omega = omega.diff().fillna(0.0)

        if time_series is not None:
            dt = time_series.diff().fillna(default_dt_sec)
            dt = np.where(dt > 0.001, dt, default_dt_sec)
        else:
            dt = default_dt_sec

        return (d_omega / dt).fillna(0.0)

    @staticmethod
    def compute_vibration_rms(series: pd.Series, window: int = 10) -> pd.Series:
        """Calculates rolling Root Mean Square of structural vibration acceleration."""
        sq = series ** 2
        mean_sq = sq.rolling(window=window, min_periods=1).mean()
        return np.sqrt(mean_sq).fillna(0.0)

    @classmethod
    def extract_mechanical_suite(cls, df: pd.DataFrame) -> pd.DataFrame:
        """Generates all applicable mechanical features from available columns."""
        out = pd.DataFrame(index=df.index)

        # Resolve engine speed column
        rpm_col = None
        for candidate in ["engine_speed_rpm", "E1 RPM", "rpm", "engine_speed", "RPM", "Engine Speed"]:
            if candidate in df.columns:
                rpm_col = candidate
                break

        if rpm_col:
            s_rpm = pd.to_numeric(df[rpm_col], errors="coerce").fillna(0.0)
            out["rpm_stability_cv_10"] = cls.compute_rpm_stability(s_rpm, window=10)
            out["rpm_hunting_range_10"] = cls.compute_rpm_hunting_amplitude(s_rpm, window=10)

            # Time series for acceleration
            time_col = None
            for tc in ["time_sec", "timestamp", "Time", "%time", "time"]:
                if tc in df.columns:
                    time_col = pd.to_numeric(df[tc], errors="coerce")
                    break
            out["rotational_accel_rad_s2"] = cls.compute_rotational_acceleration(s_rpm, time_col)

        # Vibration column
        vib_col = None
        for candidate in ["vibration_g", "NormAc", "field.linear_acceleration.z"]:
            if candidate in df.columns:
                vib_col = candidate
                break

        if vib_col:
            s_vib = pd.to_numeric(df[vib_col], errors="coerce").fillna(0.0)
            out["vibration_rms_10"] = cls.compute_vibration_rms(s_vib, window=10)

        return out
