"""
PROJECT SPECTAR — Central Flight Data Normalization Engine
Reads raw recorded or calibrated flight datasets, validates timestamps, maps aliases via
configs/sensor_mapping.yaml, performs explicit SI unit conversions while preserving raw values,
and tracks strict telemetry provenance and data quality metrics.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import math
import yaml
import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
MAPPING_CONFIG_PATH = ROOT_DIR / "configs" / "sensor_mapping.yaml"


@dataclass
class NormalizedParameterMeta:
    canonical_name: str
    display_name: str
    original_column: Optional[str]
    unit: str
    raw_unit: str
    conversion_rule: str
    validity_status: str  # "MEASURED" | "UNAVAILABLE"
    source_dataset: str
    processing_timestamp: str
    completeness_pct: float = 0.0
    invalid_pct: float = 0.0
    bounds: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "canonical_name": self.canonical_name,
            "display_name": self.display_name,
            "original_column": self.original_column,
            "unit": self.unit,
            "raw_unit": self.raw_unit,
            "conversion_rule": self.conversion_rule,
            "validity_status": self.validity_status,
            "source_dataset": self.source_dataset,
            "processing_timestamp": self.processing_timestamp,
            "completeness_pct": round(self.completeness_pct, 2),
            "invalid_pct": round(self.invalid_pct, 2),
            "bounds": self.bounds,
        }


@dataclass
class FlightValidationSummary:
    missing_value_pct: float
    invalid_sensor_pct: float
    duplicate_timestamps_removed: int
    irregular_intervals_count: int
    timestamp_consistency: str
    unit_consistency: str
    sampling_median_dt_sec: float
    sampling_min_dt_sec: float
    sampling_max_dt_sec: float
    sampling_jitter_std_sec: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "missing_value_pct": round(self.missing_value_pct, 3),
            "invalid_sensor_pct": round(self.invalid_sensor_pct, 3),
            "duplicate_timestamps_removed": self.duplicate_timestamps_removed,
            "irregular_intervals_count": self.irregular_intervals_count,
            "timestamp_consistency": self.timestamp_consistency,
            "unit_consistency": self.unit_consistency,
            "sampling_median_dt_sec": round(self.sampling_median_dt_sec, 4),
            "sampling_min_dt_sec": round(self.sampling_min_dt_sec, 4),
            "sampling_max_dt_sec": round(self.sampling_max_dt_sec, 4),
            "sampling_jitter_std_sec": round(self.sampling_jitter_std_sec, 4),
        }


@dataclass
class NormalizedFlightDataset:
    flight_id: str
    engine_profile: str
    source_dataset: str
    processing_timestamp: str
    timestamps_sec: List[float]
    records: List[Dict[str, Optional[float]]]      # Canonical SI telemetry (missing = None)
    raw_records: List[Dict[str, Any]]               # Original preserved raw columns
    channel_metadata: Dict[str, NormalizedParameterMeta]
    available_channels: List[str]
    unavailable_channels: List[str]
    validation: FlightValidationSummary
    labels_per_step: List[Dict[str, Any]]           # Ground-truth or header context per row


class FlightNormalizationEngine:
    """Centralized, unit-aware, provenance-preserving flight dataset ingestion engine."""

    def __init__(self, mapping_path: Optional[Path] = None):
        self.mapping_path = mapping_path or MAPPING_CONFIG_PATH
        with open(self.mapping_path, "r", encoding="utf-8") as f:
            self.config = yaml.safe_load(f) or {}
        self.canonical_defs: Dict[str, Dict[str, Any]] = self.config.get("canonical_parameters", {})

    @staticmethod
    def _apply_conversion(value: float, raw_col: str, raw_unit: str, target_unit: str) -> float:
        if value is None or (isinstance(value, float) and (math.isnan(value) or math.isinf(value))):
            return float("nan")
        v = float(value)
        ru = (raw_unit or "").lower().strip()
        tu = (target_unit or "").lower().strip()

        if ru == tu or "identity" in ru:
            return v
        if ru == "degf" and tu == "celsius":
            return (v - 32.0) * (5.0 / 9.0)
        if ru == "degk" and tu == "celsius":
            return v - 273.15
        if ru == "psi" and tu == "bar":
            return v * 0.0689475729
        if ru == "hpa" and tu == "bar":
            return v * 0.001
        if ru == "kpa" and tu == "bar":
            return v * 0.01
        if ru in ("gph", "us_gph") and tu == "lph":
            return v * 3.78541
        if ru in ("knots", "kts") and tu == "mps":
            return v * 0.514444
        if ru == "ft" and tu == "m":
            return v * 0.3048
        if ru == "ratio" and tu == "pct":
            return v * 100.0
        return v

    @staticmethod
    def _parse_timestamps(df: pd.DataFrame) -> Tuple[np.ndarray, int]:
        """Extracts monotonic relative flight time in seconds from start and detects duplicates."""
        if "timestep" in df.columns:
            t_raw = pd.to_numeric(df["timestep"], errors="coerce")
        elif "time_sec" in df.columns:
            t_raw = pd.to_numeric(df["time_sec"], errors="coerce")
        elif "t_rel" in df.columns:
            t_raw = pd.to_numeric(df["t_rel"], errors="coerce")
        elif "timestamp" in df.columns:
            parsed = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
            if parsed.notna().sum() > len(df) * 0.5:
                t_raw = (parsed - parsed.iloc[0]).dt.total_seconds()
            else:
                t_raw = pd.to_numeric(df["timestamp"], errors="coerce")
        else:
            t_raw = pd.Series(np.arange(len(df), dtype=float))

        valid_mask = t_raw.notna()
        df_valid = df.loc[valid_mask].copy()
        df_valid["_norm_t_sec"] = t_raw.loc[valid_mask].astype(float)

        # Sort chronologically
        df_valid = df_valid.sort_values("_norm_t_sec", kind="mergesort")
        before_dups = len(df_valid)
        df_valid = df_valid.drop_duplicates(subset=["_norm_t_sec"], keep="first").reset_index(drop=True)
        dups_removed = before_dups - len(df_valid)

        t_arr = df_valid["_norm_t_sec"].to_numpy(dtype=float)
        if len(t_arr) > 0:
            t_arr = t_arr - t_arr[0]
        return t_arr, dups_removed, df_valid

    def load_and_normalize(
        self,
        flight_meta: Dict[str, Any],
    ) -> NormalizedFlightDataset:
        """
        Ingests raw file from flight catalog metadata and outputs normalized canonical records
        plus raw preserved measurements and quality validation audit.
        """
        proc_ts = datetime.now(timezone.utc).isoformat()
        flight_id = flight_meta["flight_id"]
        engine_profile = flight_meta.get("engine_profile", "AE330")
        file_path = ROOT_DIR / flight_meta["file_path"]
        fmt = flight_meta.get("file_format", file_path.suffix.lstrip(".")).lower()

        if fmt == "parquet":
            df = pd.read_parquet(file_path)
        else:
            df = pd.read_csv(file_path)

        # Normalize timestamps chronologically & detect duplicates
        t_arr, dups_removed, df_sorted = self._parse_timestamps(df)
        n_rows = len(df_sorted)

        # Sampling interval statistics
        if n_rows >= 2:
            diffs = np.diff(t_arr)
            diffs_pos = diffs[diffs > 0]
            median_dt = float(np.median(diffs_pos)) if len(diffs_pos) > 0 else 1.0
            min_dt = float(np.min(diffs_pos)) if len(diffs_pos) > 0 else 1.0
            max_dt = float(np.max(diffs_pos)) if len(diffs_pos) > 0 else 1.0
            jitter = float(np.std(diffs_pos)) if len(diffs_pos) > 0 else 0.0
            irregular_count = int(np.sum(np.abs(diffs - median_dt) > max(0.05, 0.25 * median_dt)))
            ts_consistency = "CONSISTENT" if irregular_count == 0 else f"VARIABLE_RATE ({irregular_count} irregular gaps)"
        else:
            median_dt = min_dt = max_dt = 1.0
            jitter = 0.0
            irregular_count = 0
            ts_consistency = "SINGLE_SAMPLE"

        # Resolve source columns for every canonical parameter
        cols_lower = {c.lower().strip(): c for c in df_sorted.columns}
        channel_metadata: Dict[str, NormalizedParameterMeta] = {}
        available_channels: List[str] = []
        unavailable_channels: List[str] = []

        # Store converted series columns for vectorized speed
        converted_series: Dict[str, np.ndarray] = {}
        invalid_flags_total = 0
        total_cells_present = 0
        missing_cells_present = 0

        for cname, cdef in self.canonical_defs.items():
            target_unit = cdef.get("unit", "raw")
            display_name = cdef.get("display_name", cname)
            aliases = cdef.get("aliases", [cname])
            bounds_map = cdef.get("bounds", {})
            active_bounds = bounds_map.get(engine_profile, bounds_map.get("AE330", {}))

            matched_col = None
            for a in aliases:
                if a in df_sorted.columns:
                    matched_col = a
                    break
                if a.lower().strip() in cols_lower:
                    matched_col = cols_lower[a.lower().strip()]
                    break

            if matched_col is None or df_sorted[matched_col].notna().sum() == 0:
                unavailable_channels.append(cname)
                channel_metadata[cname] = NormalizedParameterMeta(
                    canonical_name=cname,
                    display_name=display_name,
                    original_column=None,
                    unit=target_unit,
                    raw_unit="N/A",
                    conversion_rule="Channel not present in dataset",
                    validity_status="UNAVAILABLE",
                    source_dataset=flight_meta.get("dataset_source", ""),
                    processing_timestamp=proc_ts,
                    completeness_pct=0.0,
                    invalid_pct=0.0,
                    bounds=active_bounds,
                )
                continue

            su_info = cdef.get("source_units", {}).get(matched_col, {})
            raw_unit = su_info.get("raw_unit", target_unit)
            conv_rule = su_info.get("rule", "identity (1:1)")

            raw_vals = pd.to_numeric(df_sorted[matched_col], errors="coerce").to_numpy(dtype=float)
            # Vectorized unit conversion
            ru = raw_unit.lower().strip()
            tu = target_unit.lower().strip()
            if ru == "degf" and tu == "celsius":
                conv_vals = (raw_vals - 32.0) * (5.0 / 9.0)
            elif ru == "degk" and tu == "celsius":
                conv_vals = raw_vals - 273.15
            elif ru == "psi" and tu == "bar":
                conv_vals = raw_vals * 0.0689475729
            elif ru == "hpa" and tu == "bar":
                conv_vals = raw_vals * 0.001
            elif ru == "kpa" and tu == "bar":
                conv_vals = raw_vals * 0.01
            elif ru in ("gph", "us_gph") and tu == "lph":
                conv_vals = raw_vals * 3.78541
            elif ru in ("knots", "kts") and tu == "mps":
                conv_vals = raw_vals * 0.514444
            elif ru == "ft" and tu == "m":
                conv_vals = raw_vals * 0.3048
            elif ru == "ratio" and tu == "pct":
                conv_vals = raw_vals * 100.0
            else:
                conv_vals = raw_vals.copy()

            finite_mask = np.isfinite(conv_vals)
            completeness = float(np.mean(finite_mask) * 100.0) if n_rows > 0 else 0.0
            total_cells_present += n_rows
            missing_cells_present += int(n_rows - np.sum(finite_mask))

            # Check physical plausibility bounds
            min_phys = active_bounds.get("min", -1e9)
            crit_max = active_bounds.get("crit_high", 1e9) * 1.5 if "crit_high" in active_bounds else 1e9
            invalid_mask = finite_mask & ((conv_vals < min_phys - 50.0) | (conv_vals > crit_max))
            invalid_pct = float(np.sum(invalid_mask) / max(1, np.sum(finite_mask)) * 100.0)
            invalid_flags_total += int(np.sum(invalid_mask))

            converted_series[cname] = conv_vals
            available_channels.append(cname)
            channel_metadata[cname] = NormalizedParameterMeta(
                canonical_name=cname,
                display_name=display_name,
                original_column=matched_col,
                unit=target_unit,
                raw_unit=raw_unit,
                conversion_rule=conv_rule,
                validity_status="MEASURED",
                source_dataset=flight_meta.get("dataset_source", ""),
                processing_timestamp=proc_ts,
                completeness_pct=completeness,
                invalid_pct=invalid_pct,
                bounds=active_bounds,
            )

        # Synthesize composite CHT/EGT average if multi-cylinder sensors exist but scalar avg doesn't
        for prefix, scalar_name in [("cht", "cylinder_head_temperature_c"), ("egt", "exhaust_gas_temperature_c")]:
            cyl_keys = [f"{prefix}_{i}_c" for i in (1, 2, 3, 4) if f"{prefix}_{i}_c" in converted_series]
            if scalar_name not in converted_series and cyl_keys:
                stacked = np.vstack([converted_series[k] for k in cyl_keys])
                valid_counts = np.sum(np.isfinite(stacked), axis=0)
                avg_arr = np.full(n_rows, np.nan, dtype=float)
                non_empty = valid_counts > 0
                if np.any(non_empty):
                    avg_arr[non_empty] = np.nanmean(stacked[:, non_empty], axis=0)
                converted_series[scalar_name] = avg_arr
                available_channels.append(scalar_name)
                b_map = self.canonical_defs.get(scalar_name, {}).get("bounds", {})
                active_b = b_map.get(engine_profile, b_map.get("AE330", {}))
                channel_metadata[scalar_name] = NormalizedParameterMeta(
                    canonical_name=scalar_name,
                    display_name=self.canonical_defs.get(scalar_name, {}).get("display_name", scalar_name),
                    original_column=f"mean({','.join(cyl_keys)})",
                    unit="celsius",
                    raw_unit="degF->celsius" if engine_profile == "GA_PISTON" else "celsius",
                    conversion_rule="Mean across available cylinder sensors",
                    validity_status="CALCULATED",
                    source_dataset=flight_meta.get("dataset_source", ""),
                    processing_timestamp=proc_ts,
                    completeness_pct=float(np.mean(np.isfinite(avg_arr)) * 100.0),
                    invalid_pct=0.0,
                    bounds=active_b,
                )
                if scalar_name in unavailable_channels:
                    unavailable_channels.remove(scalar_name)

        # Build canonical and raw record lists efficiently
        records: List[Dict[str, Optional[float]]] = []
        raw_records: List[Dict[str, Any]] = []
        labels_per_step: List[Dict[str, Any]] = []

        # Preserve safe numeric/string raw dict per row
        raw_df_clean = df_sorted.drop(columns=["_norm_t_sec"], errors="ignore")
        raw_dicts = raw_df_clean.to_dict(orient="records")

        for i in range(n_rows):
            rec: Dict[str, Optional[float]] = {}
            for cname, arr in converted_series.items():
                val = float(arr[i])
                rec[cname] = round(val, 4) if math.isfinite(val) else None
            records.append(rec)

            rdict = raw_dicts[i]
            # Replace NaN with None for JSON safety
            clean_raw = {k: (None if isinstance(v, float) and not math.isfinite(v) else v) for k, v in rdict.items()}
            raw_records.append(clean_raw)

            labels_per_step.append({
                "fault_label": clean_raw.get("fault_label") or clean_raw.get("fault_type") or flight_meta.get("maintenance_label"),
                "operating_condition": clean_raw.get("operating_condition") or clean_raw.get("flight_phase"),
                "is_anomaly": clean_raw.get("is_anomaly"),
            })

        missing_pct = (missing_cells_present / max(1, total_cells_present)) * 100.0
        invalid_pct = (invalid_flags_total / max(1, total_cells_present)) * 100.0

        val_summary = FlightValidationSummary(
            missing_value_pct=missing_pct,
            invalid_sensor_pct=invalid_pct,
            duplicate_timestamps_removed=dups_removed,
            irregular_intervals_count=irregular_count,
            timestamp_consistency=ts_consistency,
            unit_consistency="NORMALIZED_SI_EXPLICIT",
            sampling_median_dt_sec=median_dt,
            sampling_min_dt_sec=min_dt,
            sampling_max_dt_sec=max_dt,
            sampling_jitter_std_sec=jitter,
        )

        return NormalizedFlightDataset(
            flight_id=flight_id,
            engine_profile=engine_profile,
            source_dataset=flight_meta.get("dataset_source", ""),
            processing_timestamp=proc_ts,
            timestamps_sec=[round(float(x), 3) for x in t_arr],
            records=records,
            raw_records=raw_records,
            channel_metadata=channel_metadata,
            available_channels=available_channels,
            unavailable_channels=unavailable_channels,
            validation=val_summary,
            labels_per_step=labels_per_step,
        )
