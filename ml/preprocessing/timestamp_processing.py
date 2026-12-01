"""
Project SPECTAR - Timestamp & Temporal Processing.
Enforces monotonicity, calculates sampling intervals, identifies temporal discontinuities,
and formulates standardized elapsed flight time vectors.
"""

from typing import Dict, Any, Tuple, Optional
import numpy as np
import pandas as pd


class TimestampProcessor:
    """Processes, validates, and standardizes time channels across flight datasets."""

    def __init__(
        self,
        time_column: Optional[str] = None,
        sampling_rate_hz: Optional[float] = None,
        time_unit: str = "seconds",
    ):
        self.time_column = time_column
        self.sampling_rate_hz = sampling_rate_hz
        self.time_unit = time_unit

    def process_timestamp(
        self,
        df: pd.DataFrame,
        time_column: Optional[str] = None,
        time_unit: Optional[str] = None,
        deduplicate_identical: bool = True,
        relative_start: bool = True,
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        col = time_column or self.time_column or "timestamp"
        unit = time_unit or self.time_unit
        return self.process_timestamps(
            df, time_column=col, time_unit=unit, deduplicate_identical=deduplicate_identical
        )

    @staticmethod
    def process_timestamps(
        df: pd.DataFrame,
        time_column: str,
        time_unit: str = "seconds",
        deduplicate_identical: bool = True,
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Processes timestamps, verifies monotonicity, and generates standardized elapsed time."""
        if time_column not in df.columns:
            return df, {
                "has_timestamp": False,
                "error": f"Timestamp column '{time_column}' not found in dataframe.",
            }

        df_out = df.copy()

        # Handle duplicate rows if identical
        initial_count = len(df_out)
        if deduplicate_identical:
            df_out = df_out.drop_duplicates(subset=[time_column], keep="first")
        dedup_count = initial_count - len(df_out)

        # Convert to float seconds
        raw_series = df_out[time_column]
        if pd.api.types.is_numeric_dtype(raw_series):
            if time_unit == "nanoseconds":
                time_sec = raw_series / 1e9
            elif time_unit == "milliseconds":
                time_sec = raw_series / 1e3
            else:
                time_sec = raw_series.astype(float)
        else:
            # Parse datetime
            dt_series = pd.to_datetime(raw_series, errors="coerce")
            t0 = dt_series.dropna().iloc[0]
            time_sec = (dt_series - t0).dt.total_seconds()

        # Compute relative elapsed time
        t_start = time_sec.iloc[0] if len(time_sec) > 0 else 0.0
        elapsed_sec = time_sec - t_start

        df_out["time_elapsed_sec"] = elapsed_sec

        # Analyze deltas
        deltas = elapsed_sec.diff().dropna()
        neg_jumps = int((deltas < 0).sum())
        zero_jumps = int((deltas == 0).sum())

        median_dt = float(deltas.median()) if len(deltas) > 0 else 0.0
        gap_threshold = 3.0 * median_dt if median_dt > 0 else 3.0
        large_gaps = int((deltas > gap_threshold).sum())

        is_monotonic = (neg_jumps == 0 and zero_jumps == 0)
        sampling_hz = round(1.0 / median_dt, 3) if median_dt > 0 else 0.0

        audit = {
            "time_column": time_column,
            "total_records": len(df_out),
            "deduplicated_records_count": dedup_count,
            "is_monotonic_increasing": is_monotonic,
            "negative_time_jumps": neg_jumps,
            "duplicate_timestamps": zero_jumps,
            "large_gaps_count": large_gaps,
            "median_delta_sec": round(median_dt, 6),
            "estimated_sampling_rate_hz": sampling_hz,
            "total_duration_sec": round(float(elapsed_sec.iloc[-1]), 2) if len(elapsed_sec) > 0 else 0.0,
        }

        return df_out, audit
