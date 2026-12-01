"""
PROJECT SPECTAR - Statistical Feature Extraction
Computes causal, backward-looking rolling statistical moments over time-series windows.
"""

from typing import List, Optional
import numpy as np
import pandas as pd


class StatisticalFeatureExtractor:
    """Extracts causal rolling statistical metrics from numerical sensor channels."""

    @staticmethod
    def rolling_mean(series: pd.Series, window: int = 10, min_periods: int = 1) -> pd.Series:
        """Causal rolling arithmetic mean."""
        return series.rolling(window=window, min_periods=min_periods).mean()

    @staticmethod
    def rolling_std(series: pd.Series, window: int = 10, min_periods: int = 1) -> pd.Series:
        """Causal rolling standard deviation (returns 0.0 for single samples)."""
        res = series.rolling(window=window, min_periods=min_periods).std()
        return res.fillna(0.0)

    @staticmethod
    def rolling_min(series: pd.Series, window: int = 10, min_periods: int = 1) -> pd.Series:
        """Causal rolling minimum."""
        return series.rolling(window=window, min_periods=min_periods).min()

    @staticmethod
    def rolling_max(series: pd.Series, window: int = 10, min_periods: int = 1) -> pd.Series:
        """Causal rolling maximum."""
        return series.rolling(window=window, min_periods=min_periods).max()

    @staticmethod
    def rolling_range(series: pd.Series, window: int = 10, min_periods: int = 1) -> pd.Series:
        """Causal rolling range: max - min."""
        r_max = series.rolling(window=window, min_periods=min_periods).max()
        r_min = series.rolling(window=window, min_periods=min_periods).min()
        return r_max - r_min

    @staticmethod
    def rolling_median(series: pd.Series, window: int = 10, min_periods: int = 1) -> pd.Series:
        """Causal rolling median."""
        return series.rolling(window=window, min_periods=min_periods).median()

    @staticmethod
    def rolling_iqr(series: pd.Series, window: int = 10, min_periods: int = 2) -> pd.Series:
        """Causal rolling Interquartile Range (75th percentile - 25th percentile)."""
        q75 = series.rolling(window=window, min_periods=min_periods).quantile(0.75)
        q25 = series.rolling(window=window, min_periods=min_periods).quantile(0.25)
        return (q75 - q25).fillna(0.0)

    @staticmethod
    def rolling_cv(series: pd.Series, window: int = 10, min_periods: int = 2) -> pd.Series:
        """Causal rolling Coefficient of Variation: std / abs(mean)."""
        r_mean = series.rolling(window=window, min_periods=min_periods).mean()
        r_std = series.rolling(window=window, min_periods=min_periods).std().fillna(0.0)
        # Avoid division by zero
        denom = r_mean.abs().clip(lower=1e-6)
        return r_std / denom

    @staticmethod
    def rolling_skewness(series: pd.Series, window: int = 20, min_periods: int = 3) -> pd.Series:
        """Causal rolling skewness (Fisher-Pearson third standardized moment)."""
        return series.rolling(window=window, min_periods=min_periods).skew().fillna(0.0)

    @staticmethod
    def rolling_kurtosis(series: pd.Series, window: int = 20, min_periods: int = 4) -> pd.Series:
        """Causal rolling excess kurtosis."""
        return series.rolling(window=window, min_periods=min_periods).kurt().fillna(0.0)

    @staticmethod
    def extract_channel_stats(
        df: pd.DataFrame,
        channel: str,
        window: int = 10,
        prefix: Optional[str] = None,
    ) -> pd.DataFrame:
        """Extracts standard suite of causal statistics for a specified channel."""
        if channel not in df.columns:
            return pd.DataFrame(index=df.index)

        s = pd.to_numeric(df[channel], errors="coerce")
        pfx = prefix or channel

        out = pd.DataFrame(index=df.index)
        out[f"{pfx}_roll_mean_{window}"] = StatisticalFeatureExtractor.rolling_mean(s, window=window)
        out[f"{pfx}_roll_std_{window}"] = StatisticalFeatureExtractor.rolling_std(s, window=window)
        out[f"{pfx}_roll_range_{window}"] = StatisticalFeatureExtractor.rolling_range(s, window=window)
        out[f"{pfx}_roll_cv_{window}"] = StatisticalFeatureExtractor.rolling_cv(s, window=window)
        return out
