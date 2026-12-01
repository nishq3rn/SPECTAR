"""
Project SPECTAR - Signal Processing & Digital Filtering.
Applies causal exponential moving average (EMA) filters for online telemetry
and zero-phase filters for offline analysis, preserving genuine physical engine transients.
"""

from typing import Dict, Any, Tuple, List, Optional
import numpy as np
import pandas as pd
from scipy.signal import savgol_filter, butter, filtfilt


class SignalFilter:
    """Applies causal and offline digital filtering to engine sensor channels."""

    def __init__(self, mode: str = "causal_ema", alpha: float = 0.25):
        self.mode = mode
        self.alpha = alpha

    def causal_exponential_moving_average(
        self,
        df: pd.DataFrame,
        target_channels: List[str],
        alpha: float = 0.25,
    ) -> pd.DataFrame:
        """Applies causal exponential moving average to target channels."""
        return self.filter_channels(df, target_channels, mode="causal_ema", alpha=alpha)

    @staticmethod
    def apply_causal_ema(series: pd.Series, alpha: float = 0.2) -> pd.Series:
        """Applies causal exponential moving average (EMA). Strictly uses only past samples."""
        return series.ewm(alpha=alpha, adjust=False).mean()

    @staticmethod
    def apply_causal_rolling_median(series: pd.Series, window: int = 5) -> pd.Series:
        """Applies causal trailing rolling median filter (effective against impulse spike noise)."""
        return series.rolling(window=window, min_periods=1).median()

    @staticmethod
    def apply_savgol_offline(series: pd.Series, window_length: int = 11, polyorder: int = 2) -> pd.Series:
        """Applies zero-phase Savitzky-Golay filter for retrospective/offline flight analysis."""
        valid_series = series.dropna()
        if len(valid_series) <= window_length:
            return series

        if window_length % 2 == 0:
            window_length += 1

        filtered_vals = savgol_filter(valid_series.values, window_length=window_length, polyorder=polyorder)
        out_series = series.copy()
        out_series.loc[valid_series.index] = filtered_vals
        return out_series

    @classmethod
    def filter_channels(
        cls,
        df: pd.DataFrame,
        target_channels: List[str],
        mode: str = "causal_ema",
        alpha: float = 0.25,
    ) -> pd.DataFrame:
        """Applies digital filtering to selected channels and adds <col>_filtered columns."""
        df_out = df.copy()

        for col in target_channels:
            if col not in df_out.columns:
                continue

            raw_series = df_out[col]
            if not pd.api.types.is_numeric_dtype(raw_series):
                continue

            if mode == "causal_ema":
                filtered = cls.apply_causal_ema(raw_series, alpha=alpha)
            elif mode == "causal_median":
                filtered = cls.apply_causal_rolling_median(raw_series, window=5)
            elif mode == "offline_savgol":
                filtered = cls.apply_savgol_offline(raw_series, window_length=11, polyorder=2)
            else:
                filtered = raw_series

            df_out[f"{col}_filtered"] = filtered

        return df_out
