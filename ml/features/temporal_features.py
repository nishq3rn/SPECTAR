"""
PROJECT SPECTAR - Temporal Feature Extraction Subsystem
Calculates causal rates of change, first differences, exponential trends,
and persistence metrics respecting recording boundaries and timestamps.
"""

from typing import Optional
import numpy as np
import pandas as pd


class TemporalFeatureExtractor:
    """Computes causal temporal dynamics and trend persistence metrics."""

    @staticmethod
    def first_difference(series: pd.Series) -> pd.Series:
        """First backward difference: x[k] - x[k-1] (initial sample is 0.0)."""
        diff = series.diff()
        return diff.fillna(0.0)

    @staticmethod
    def rate_of_change(
        series: pd.Series,
        time_series: Optional[pd.Series] = None,
        default_dt_sec: float = 1.0,
    ) -> pd.Series:
        """
        Calculates causal rate of change dx/dt: (x[k] - x[k-1]) / dt.
        Handles zero-elapsed times, irregular sampling, and recording bounds.
        """
        delta_x = series.diff().fillna(0.0)

        if time_series is not None:
            delta_t = time_series.diff()
            # Handle timestamps with zero or negative delta, or initial NaN
            delta_t = delta_t.fillna(default_dt_sec)
            delta_t = np.where(delta_t > 0.001, delta_t, default_dt_sec)
        else:
            delta_t = default_dt_sec

        roc = delta_x / delta_t
        return pd.Series(roc, index=series.index).fillna(0.0)

    @staticmethod
    def causal_ema(series: pd.Series, alpha: float = 0.15) -> pd.Series:
        """Calculates causal exponentially weighted moving average."""
        return series.ewm(alpha=alpha, adjust=False).mean()

    @staticmethod
    def rolling_linear_trend(series: pd.Series, window: int = 10) -> pd.Series:
        """
        Calculates causal linear trend slope (dx/dk) over the past window samples.
        Slope = sum((k - k_bar)*(x - x_bar)) / sum((k - k_bar)^2)
        """
        n = max(3, window)
        k_indices = np.arange(n)
        k_mean = (n - 1.0) / 2.0
        denom = np.sum((k_indices - k_mean) ** 2)

        def _calc_slope(vals: np.ndarray) -> float:
            if len(vals) < 2 or np.all(np.isnan(vals)):
                return 0.0
            actual_n = len(vals)
            actual_k = np.arange(actual_n)
            actual_k_mean = (actual_n - 1.0) / 2.0
            actual_denom = np.sum((actual_k - actual_k_mean) ** 2)
            if actual_denom < 1e-9:
                return 0.0
            v_mean = np.mean(vals)
            cov = np.sum((actual_k - actual_k_mean) * (vals - v_mean))
            return float(cov / actual_denom)

        return series.rolling(window=window, min_periods=2).apply(_calc_slope, raw=True).fillna(0.0)

    @staticmethod
    def abnormal_persistence(
        series: pd.Series,
        threshold_high: Optional[float] = None,
        threshold_low: Optional[float] = None,
        window: int = 30,
    ) -> pd.Series:
        """
        Calculates fraction of observations in past window violating threshold boundaries.
        Returns value in [0.0, 1.0].
        """
        is_excursion = pd.Series(False, index=series.index)
        if threshold_high is not None:
            is_excursion = is_excursion | (series > threshold_high)
        if threshold_low is not None:
            is_excursion = is_excursion | (series < threshold_low)

        return is_excursion.astype(float).rolling(window=window, min_periods=1).mean()

    @staticmethod
    def consecutive_excursions(
        series: pd.Series,
        threshold_high: Optional[float] = None,
        threshold_low: Optional[float] = None,
    ) -> pd.Series:
        """Tracks the number of consecutive time steps a signal remains beyond thresholds."""
        is_excursion = pd.Series(False, index=series.index)
        if threshold_high is not None:
            is_excursion = is_excursion | (series > threshold_high)
        if threshold_low is not None:
            is_excursion = is_excursion | (series < threshold_low)

        # Vectorized consecutive counter:
        counts = []
        current = 0
        for exc in is_excursion:
            if exc:
                current += 1
            else:
                current = 0
            counts.append(current)

        return pd.Series(counts, index=series.index)
