"""
Project SPECTAR - Timestamp & Sampling Rate Inspector.
Analyzes time channels, monotonicity, time gaps, duplicate timestamps,
and sampling frequency stability across flight time-series.
"""

from typing import Dict, Any, Optional
import numpy as np
import pandas as pd


TIME_CANDIDATE_NAMES = {
    "time", "timestamp", "timestep", "date", "datetime",
    "utc", "gps_time", "flight_time", "epoch", "sec", "seconds"
}


class TimestampInspector:
    """Evaluates time-series indexing, continuity, and frequency stability."""

    @staticmethod
    def find_time_column(columns: list) -> Optional[str]:
        """Identifies the most likely timestamp column based on name heuristics."""
        lower_cols = {str(c).lower().strip(): c for c in columns}
        for candidate in TIME_CANDIDATE_NAMES:
            if candidate in lower_cols:
                return lower_cols[candidate]
        for col, orig in lower_cols.items():
            if "time" in col or "date" in col:
                return orig
        return None

    @classmethod
    def analyze_timestamps(cls, series: pd.Series, max_records: int = 100_000) -> Dict[str, Any]:
        """Analyzes time series channel for monotonicity, gaps, and sampling rate."""
        valid_series = series.dropna().head(max_records)
        total_valid = len(valid_series)

        if total_valid < 2:
            return {
                "has_timestamp": False,
                "reason": "Insufficient valid time samples",
            }

        # Check if numeric (seconds) or datetime
        is_numeric = pd.api.types.is_numeric_dtype(valid_series)
        is_datetime = pd.api.types.is_datetime64_any_dtype(valid_series)

        if not is_numeric and not is_datetime:
            # Try parsing as datetime
            try:
                parsed_dt = pd.to_datetime(valid_series, errors="coerce")
                if parsed_dt.notna().sum() > total_valid * 0.8:
                    valid_series = parsed_dt.dropna()
                    is_datetime = True
                else:
                    return {
                        "has_timestamp": False,
                        "reason": "String format cannot be parsed as datetime",
                    }
            except Exception:
                return {
                    "has_timestamp": False,
                    "reason": "Failed to parse time channel",
                }

        # Calculate deltas in seconds
        if is_datetime:
            deltas = valid_series.diff().dt.total_seconds().dropna()
        else:
            deltas = valid_series.diff().dropna()

        if len(deltas) == 0:
            return {"has_timestamp": False, "reason": "No delta steps available"}

        positive_steps = (deltas > 0).sum()
        negative_steps = (deltas < 0).sum()
        zero_steps = (deltas == 0).sum()

        is_monotonic_increasing = bool(negative_steps == 0 and zero_steps == 0)

        mean_dt = float(deltas.mean())
        median_dt = float(deltas.median())
        min_dt = float(deltas.min())
        max_dt = float(deltas.max())
        std_dt = float(deltas.std()) if len(deltas) > 1 else 0.0

        estimated_hz = round(1.0 / median_dt, 3) if median_dt > 0 else 0.0

        # Detect gaps (e.g. step > 3 * median_dt)
        gap_threshold = 3.0 * median_dt if median_dt > 0 else 1.0
        gap_count = int((deltas > gap_threshold).sum())

        return {
            "has_timestamp": True,
            "column_name": str(series.name),
            "is_datetime": is_datetime,
            "is_numeric_seconds": is_numeric,
            "total_samples": total_valid,
            "is_monotonic_increasing": is_monotonic_increasing,
            "duplicate_timestamps_count": int(zero_steps),
            "negative_time_jumps_count": int(negative_steps),
            "large_gaps_count": gap_count,
            "median_delta_sec": round(median_dt, 6),
            "mean_delta_sec": round(mean_dt, 6),
            "min_delta_sec": round(min_dt, 6),
            "max_delta_sec": round(max_dt, 6),
            "std_delta_sec": round(std_dt, 6),
            "estimated_sampling_rate_hz": estimated_hz,
        }
