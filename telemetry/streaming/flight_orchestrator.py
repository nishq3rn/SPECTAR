"""
PROJECT SPECTAR — Unified Central Flight Telemetry Orchestrator
Single Source of Truth coordinating:
  Flight Selection -> Data Normalization -> Timestamp-Driven Replay Engine
  -> Live Channel Monitoring -> Physics MVEM Digital Twin -> Multi-Layer Fault Diagnosis
  -> Factorized Engine Health Index -> ML Prognostics & Trajectory -> Mission Reliability
  -> Persistent Multi-Flight History & Reproducible Reports -> WebSocket Live Broadcast.

Hardware-Ready Interface:
  External hardware telemetry frames enter `ingest_hardware_frame()` and traverse the exact
  same intelligence pipeline without modifying downstream modules.
"""

import asyncio
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import math
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
import numpy as np

from configs.runtime_config_manager import default_config_manager
from telemetry.flights.flight_repository import default_flight_repository, FlightRepository
from telemetry.flights.normalization_engine import NormalizedFlightDataset
from physics.digital_twin.twin_core import DigitalTwinCore
from physics.digital_twin.expected_behaviour import ExpectedBehaviourModel
from physics.intake.airflow_model import AirflowModel
from ml.inference.prediction_service import PredictionService
from mission_reliability.performance.power_margin import default_power_margin_calculator


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_DB_PATH = ROOT_DIR / "data" / "spectar.db"


class FlightStreamOrchestrator:
    """
    Central flight-driven runtime engine ensuring all 10 SPECTAR modules share one synchronized
    flight context, clock, normalized measurements, and downstream intelligence state.
    """

    def __init__(
        self,
        flight_repo: Optional[FlightRepository] = None,
        db_path: Optional[Path] = None,
    ):
        self.flight_repo = flight_repo or default_flight_repository
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self._db_lock = threading.Lock()
        self._db_conn: Optional[sqlite3.Connection] = None
        self._ensure_tables()

        # Core Subsystems
        self.twin_core = DigitalTwinCore()
        self.expected_model = ExpectedBehaviourModel()
        self.airflow_model = AirflowModel()
        try:
            self.prediction_service = PredictionService()
        except Exception:
            self.prediction_service = None

        # Active Flight State (Single Source of Truth)
        self.active_flight_id: Optional[str] = None
        self.active_flight_meta: Optional[Dict[str, Any]] = None
        self.active_dataset: Optional[NormalizedFlightDataset] = None
        self.stream_status: str = "IDLE"  # IDLE | READY | PLAYING | PAUSED | STOPPED | COMPLETED
        self.source_banner: str = "NO FLIGHT LOADED — SELECT A FLIGHT TO INITIALIZE TELEMETRY STREAM"
        self.hardware_connected: bool = False

        self.current_index: int = 0
        self.speed_multiplier: float = 1.0
        self._playback_task: Optional[asyncio.Task] = None
        self._speed_changed_event: Optional[asyncio.Event] = None
        self._subscribers: Set[asyncio.Queue] = set()
        self._pending_history_delta: List[Dict[str, Any]] = []
        self._last_broadcast_flight_id: Optional[str] = None

        # Chronological buffers for current active flight (strictly cleared on flight change!)
        self.rolling_history: deque = deque(maxlen=180)
        self.channel_stats: Dict[str, Dict[str, Any]] = {}
        self.twin_error_accum: Dict[str, List[float]] = {}
        self.ehi_history: List[Dict[str, Any]] = []
        self.fault_events: Dict[str, Dict[str, Any]] = {}
        self.persistence_counters: Dict[str, int] = {}
        self.fuel_flow_trace: List[float] = []
        self.fuel_time_trace: List[float] = []
        self.total_fuel_consumed_l: float = 0.0
        self.last_ml_result: Dict[str, Any] = {}
        self.last_frame_payload: Dict[str, Any] = {}

        # Persistent multi-flight session archive & audit log
        self.flight_archives: Dict[str, Dict[str, Any]] = {}
        self.audit_events: List[Dict[str, Any]] = self._load_persisted_events(limit=250)

        # Auto-select FLIGHT-001 at READY index 0 if catalog exists so dashboard is never blank
        flights = self.flight_repo.list_flights()
        if flights:
            default_id = flights[0]["flight_id"]
            self.select_flight(default_id, auto_step_first=True)

    def _get_db_conn(self) -> sqlite3.Connection:
        if self._db_conn is None:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=NORMAL;")
            self._db_conn = conn
        return self._db_conn

    def _ensure_tables(self) -> None:
        with self._db_lock:
            conn = self._get_db_conn()
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS flight_audit_events (
                    event_id TEXT PRIMARY KEY,
                    flight_id TEXT NOT NULL,
                    timestamp_sec REAL NOT NULL,
                    wall_time REAL NOT NULL,
                    module TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    message TEXT NOT NULL,
                    source TEXT NOT NULL,
                    details_json TEXT
                );
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS flight_session_archives (
                    flight_id TEXT PRIMARY KEY,
                    updated_at REAL NOT NULL,
                    summary_json TEXT NOT NULL
                );
                """
            )
            conn.commit()

    def _load_persisted_events(self, limit: int = 250) -> List[Dict[str, Any]]:
        try:
            with self._db_lock:
                conn = self._get_db_conn()
                conn.row_factory = sqlite3.Row
                rows = conn.execute(
                    "SELECT * FROM flight_audit_events ORDER BY wall_time DESC LIMIT ?",
                    (limit,),
                ).fetchall()
                conn.row_factory = None
                out = []
                for r in rows:
                    d = dict(r)
                    d["details"] = json.loads(d.pop("details_json") or "{}")
                    out.append(d)
                return out
        except Exception:
            return []

    def _record_event(
        self,
        module: str,
        event_type: str,
        severity: str,
        message: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        if not self.active_flight_id:
            return
        ts = self._current_timestamp_sec()
        now = time.time()
        ev_id = f"EVT_{self.active_flight_id}_{module}_{int(now*1000)}_{len(self.audit_events)}"
        ev = {
            "event_id": ev_id,
            "flight_id": self.active_flight_id,
            "timestamp_sec": round(ts, 2),
            "wall_time": now,
            "module": module,
            "event_type": event_type,
            "severity": severity,
            "message": message,
            "source": self.active_flight_meta.get("category_label", "RECORDED_REPLAY") if self.active_flight_meta else "SYSTEM",
            "details": details or {},
        }
        self.audit_events.insert(0, ev)
        if len(self.audit_events) > 500:
            self.audit_events = self.audit_events[:500]
        try:
            with self._db_lock:
                conn = self._get_db_conn()
                conn.execute(
                    """
                    INSERT OR REPLACE INTO flight_audit_events
                    (event_id, flight_id, timestamp_sec, wall_time, module, event_type, severity, message, source, details_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (ev_id, ev["flight_id"], ev["timestamp_sec"], now, module, event_type, severity, message, ev["source"], json.dumps(ev["details"])),
                )
                conn.commit()
        except Exception:
            pass

    def _current_timestamp_sec(self) -> float:
        if self.active_dataset and self.active_dataset.timestamps_sec:
            idx = min(max(0, self.current_index - 1), len(self.active_dataset.timestamps_sec) - 1)
            return float(self.active_dataset.timestamps_sec[idx])
        return 0.0

    # =========================================================================
    # FLIGHT LIFECYCLE & STATE RESET (STAGE 5: ZERO STALE DATA LEAKAGE)
    # =========================================================================
    def _archive_current_flight_if_processed(self) -> None:
        if not self.active_flight_id or not self.last_frame_payload:
            return
        summary = self.build_flight_report(self.active_flight_id)
        self.flight_archives[self.active_flight_id] = summary
        try:
            with self._db_lock:
                conn = self._get_db_conn()
                conn.execute(
                    "INSERT OR REPLACE INTO flight_session_archives (flight_id, updated_at, summary_json) VALUES (?, ?, ?)",
                    (self.active_flight_id, time.time(), json.dumps(summary)),
                )
                conn.commit()
        except Exception:
            pass

    def _reset_flight_buffers(self) -> None:
        self.rolling_history.clear()
        self._pending_history_delta.clear()
        self._last_broadcast_flight_id = None
        self.channel_stats.clear()
        self.twin_error_accum.clear()
        self.ehi_history.clear()
        self.fault_events.clear()
        self.persistence_counters.clear()
        self.fuel_flow_trace.clear()
        self.fuel_time_trace.clear()
        self.total_fuel_consumed_l = 0.0
        self.last_ml_result = {}
        self.last_frame_payload = {}
        self.twin_core.reset()

    def select_flight(self, flight_id: str, auto_step_first: bool = True) -> Dict[str, Any]:
        # Archive previous completed/partial flight before resetting buffers
        if self.active_flight_id and self.active_flight_id != flight_id:
            self._archive_current_flight_if_processed()

        # Safely stop any active playback loop
        self._cancel_playback_task()

        meta = self.flight_repo.get_flight_metadata(flight_id)
        if not meta:
            raise KeyError(f"Flight ID '{flight_id}' not found.")

        dataset = self.flight_repo.load_flight(flight_id)
        self._reset_flight_buffers()

        self.active_flight_id = flight_id
        self.active_flight_meta = self.flight_repo.get_flight_metadata(flight_id)
        self.active_dataset = dataset
        self.current_index = 0
        self.stream_status = "READY"
        self.hardware_connected = False

        cat = meta.get("category", "")
        if cat == "A_ACTUAL_FLIGHT":
            self.source_banner = "RECORDED FLIGHT DATA — LIVE REPLAY MODE (No Physical Hardware Connected)"
        else:
            self.source_banner = "EXPLICITLY LABELLED SIMULATION REPLAY — NOT RECORDED FLIGHT HARDWARE"

        self._record_event(
            module="INGESTION",
            event_type="FLIGHT_LOADED",
            severity="INFO",
            message=f"Loaded {flight_id} ({len(dataset.records)} frames, {len(dataset.available_channels)} measured channels).",
            details={"missing_pct": dataset.validation.missing_value_pct},
        )

        if auto_step_first and len(dataset.records) > 0:
            self.step()
            self.stream_status = "READY"
            if self.last_frame_payload:
                self.last_frame_payload["stream_status"] = "READY"

        return self.get_state_snapshot()

    def _cancel_playback_task(self) -> None:
        if self._playback_task and not self._playback_task.done():
            self._playback_task.cancel()
        self._playback_task = None

    async def _playback_loop(self) -> None:
        if self._speed_changed_event is None:
            self._speed_changed_event = asyncio.Event()
        self._speed_changed_event.clear()

        anchor_wall = time.perf_counter()
        anchor_sim = self._current_timestamp_sec()
        anchor_speed = max(0.1, self.speed_multiplier)
        last_broadcast_wall = 0.0
        min_broadcast_interval = 0.045  # ~22 Hz UI/WS broadcast cap; keeps 1x-5x exact and 10x-20x smooth

        try:
            while self.stream_status == "PLAYING" and self.active_dataset:
                total_records = len(self.active_dataset.records)
                if self.current_index >= total_records:
                    self.stream_status = "COMPLETED"
                    self._record_event(
                        module="STREAM",
                        event_type="FLIGHT_COMPLETED",
                        severity="INFO",
                        message=f"Playback completed at T+{self._current_timestamp_sec():.1f}s ({total_records} frames).",
                    )
                    self._archive_current_flight_if_processed()
                    await self._broadcast_state(incremental=False)
                    break

                prev_sim = self._current_timestamp_sec()
                next_t = float(self.active_dataset.timestamps_sec[self.current_index])
                if next_t - prev_sim > 2.0:
                    # Prevent multi-second recording gaps from stalling replay
                    anchor_sim += next_t - prev_sim - 1.0

                now_wall = time.perf_counter()
                sim_now = anchor_sim + (now_wall - anchor_wall) * anchor_speed
                wait_s = (next_t - sim_now) / anchor_speed

                if wait_s > 0.002:
                    try:
                        await asyncio.wait_for(self._speed_changed_event.wait(), timeout=wait_s)
                    except asyncio.TimeoutError:
                        pass
                    if self._speed_changed_event.is_set():
                        self._speed_changed_event.clear()
                        anchor_wall = time.perf_counter()
                        anchor_sim = self._current_timestamp_sec()
                        anchor_speed = max(0.1, self.speed_multiplier)
                    continue

                # Advance simulation frames chronologically up to current monotonic sim_now
                sim_now = anchor_sim + (time.perf_counter() - anchor_wall) * anchor_speed
                steps_taken = 0
                while (
                    self.stream_status == "PLAYING"
                    and self.active_dataset
                    and self.current_index < total_records
                    and steps_taken < 8
                ):
                    t_candidate = float(self.active_dataset.timestamps_sec[self.current_index])
                    if steps_taken > 0 and t_candidate > sim_now:
                        break
                    self.step()
                    steps_taken += 1

                if self.stream_status == "COMPLETED":
                    self._record_event(
                        module="STREAM",
                        event_type="FLIGHT_COMPLETED",
                        severity="INFO",
                        message=f"Playback completed at T+{self._current_timestamp_sec():.1f}s ({total_records} frames).",
                    )
                    self._archive_current_flight_if_processed()
                    await self._broadcast_state(incremental=False)
                    break

                now_after = time.perf_counter()
                next_wait_s = (
                    (float(self.active_dataset.timestamps_sec[self.current_index]) - sim_now) / anchor_speed
                    if self.current_index < total_records
                    else 1.0
                )
                if (now_after - last_broadcast_wall) >= min_broadcast_interval or next_wait_s >= min_broadcast_interval:
                    await self._broadcast_state(incremental=True)
                    last_broadcast_wall = time.perf_counter()

                if steps_taken >= 8:
                    await asyncio.sleep(0)
        except asyncio.CancelledError:
            pass

    def start(self, speed_multiplier: Optional[float] = None) -> Dict[str, Any]:
        if not self.active_dataset:
            raise RuntimeError("No flight selected.")
        if speed_multiplier is not None:
            self.speed_multiplier = max(0.25, min(50.0, float(speed_multiplier)))
        if self.current_index >= len(self.active_dataset.records):
            self.reset(auto_step=False)
        self.stream_status = "PLAYING"
        self._record_event("STREAM", "STREAM_STARTED", "INFO", f"Started telemetry replay at {self.speed_multiplier}x speed.")
        self._cancel_playback_task()
        try:
            loop = asyncio.get_running_loop()
            self._playback_task = loop.create_task(self._playback_loop())
        except RuntimeError:
            # Outside async event loop (e.g. unit test calling synchronously): step once
            if self.current_index == 0:
                self.step()
        return self.get_state_snapshot()

    def pause(self) -> Dict[str, Any]:
        if self.stream_status == "PLAYING":
            self.stream_status = "PAUSED"
            self._cancel_playback_task()
            self._record_event("STREAM", "STREAM_PAUSED", "INFO", f"Paused stream at T+{self._current_timestamp_sec():.1f}s.")
        return self.get_state_snapshot()

    def resume(self) -> Dict[str, Any]:
        if self.active_dataset and self.stream_status in ("PAUSED", "READY"):
            return self.start()
        return self.get_state_snapshot()

    def stop(self) -> Dict[str, Any]:
        self._cancel_playback_task()
        self.stream_status = "STOPPED"
        self._record_event("STREAM", "STREAM_STOPPED", "INFO", "Telemetry stream stopped.")
        return self.get_state_snapshot()

    def reset(self, auto_step: bool = True) -> Dict[str, Any]:
        if not self.active_flight_id:
            return self.get_state_snapshot()
        return self.select_flight(self.active_flight_id, auto_step_first=auto_step)

    def set_speed(self, speed_multiplier: float) -> Dict[str, Any]:
        self.speed_multiplier = max(0.25, min(50.0, float(speed_multiplier)))
        if self.last_frame_payload:
            self.last_frame_payload["speed_multiplier"] = self.speed_multiplier
        if self._speed_changed_event is not None:
            self._speed_changed_event.set()
        return self.get_state_snapshot()

    def seek(self, target_index: int) -> Dict[str, Any]:
        if not self.active_dataset:
            raise RuntimeError("No flight selected.")
        total = len(self.active_dataset.records)
        target = max(0, min(total - 1, int(target_index)))
        was_playing = self.stream_status == "PLAYING"
        self._cancel_playback_task()

        # Rebuild causal flight state cleanly up to `target` (subsampling fast forward if far)
        self._reset_flight_buffers()
        self.current_index = 0
        # Fast-process window ending at target (up to last 90 steps before target so rolling stats & twin heat up naturally)
        start_idx = max(0, target - 90)
        self.current_index = start_idx
        while self.current_index <= target:
            self.step(run_ml=(self.current_index == target))

        self._record_event("STREAM", "STREAM_SEEKED", "INFO", f"Seeked to frame {target}/{total} (T+{self._current_timestamp_sec():.1f}s).")
        if was_playing:
            return self.start()
        self.stream_status = "PAUSED"
        return self.get_state_snapshot()

    def ingest_hardware_frame(self, payload: Dict[str, Any], timestamp_sec: float, engine_id: str = "HARDWARE_LIVE") -> Dict[str, Any]:
        """Future hardware adapter hook pushing a single external frame through identical intelligence pipeline."""
        self.hardware_connected = True
        self.source_banner = "PHYSICAL HARDWARE TELEMETRY — LIVE CONNECTION"
        return self._process_observation(
            idx=self.current_index,
            t_sec=timestamp_sec,
            canonical=payload,
            raw={},
            step_label={"fault_label": None, "operating_condition": "LIVE_HARDWARE"},
            engine_profile=default_config_manager.get_config().get("active_engine_profile", "AE330"),
            force_ml=True,
        )

    # =========================================================================
    # SINGLE-OBSERVATION MULTI-MODULE INTELLIGENCE PIPELINE
    # =========================================================================
    def step(self, run_ml: Optional[bool] = None) -> Dict[str, Any]:
        if not self.active_dataset:
            return self.get_state_snapshot()
        if self.current_index >= len(self.active_dataset.records):
            self.stream_status = "COMPLETED"
            return self.get_state_snapshot()

        idx = self.current_index
        t_sec = self.active_dataset.timestamps_sec[idx]
        canonical = self.active_dataset.records[idx]
        raw = self.active_dataset.raw_records[idx]
        step_label = self.active_dataset.labels_per_step[idx]
        engine_profile = self.active_dataset.engine_profile

        self.current_index += 1
        if self.current_index >= len(self.active_dataset.records):
            self.stream_status = "COMPLETED"

        stride = int(default_config_manager.get_config().get("sampling", {}).get("ml_inference_stride_steps", 3))
        do_ml = run_ml if run_ml is not None else (idx == 0 or idx % max(1, stride) == 0)

        payload = self._process_observation(
            idx=idx,
            t_sec=t_sec,
            canonical=canonical,
            raw=raw,
            step_label=step_label,
            engine_profile=engine_profile,
            force_ml=do_ml,
        )
        return payload

    def _compute_channel_monitoring(
        self,
        t_sec: float,
        canonical: Dict[str, Optional[float]],
        engine_profile: str,
    ) -> Dict[str, Dict[str, Any]]:
        """Module 2: Computes live channel monitoring stats, trends, and documented threshold gating."""
        assert self.active_dataset is not None
        live_channels: Dict[str, Dict[str, Any]] = {}

        for cname, meta in self.active_dataset.channel_metadata.items():
            bounds = default_config_manager.get_bounds(cname, engine_profile) or meta.bounds
            val = canonical.get(cname)

            if meta.validity_status == "UNAVAILABLE":
                live_channels[cname] = {
                    "canonical_name": cname,
                    "display_name": meta.display_name,
                    "original_column": None,
                    "value": None,
                    "unit": meta.unit,
                    "raw_unit": meta.raw_unit,
                    "conversion_rule": meta.conversion_rule,
                    "data_origin": "UNAVAILABLE",
                    "validity": "UNAVAILABLE",
                    "min": None,
                    "max": None,
                    "avg": None,
                    "trend": "UNAVAILABLE",
                    "threshold_status": "UNAVAILABLE",
                    "bounds": bounds,
                }
                continue

            # Update rolling statistics only on valid numeric measurements
            st = self.channel_stats.setdefault(cname, {
                "min": None, "max": None, "sum": 0.0, "count": 0, "recent": deque(maxlen=10)
            })

            if val is not None and math.isfinite(val):
                st["min"] = val if st["min"] is None else min(st["min"], val)
                st["max"] = val if st["max"] is None else max(st["max"], val)
                st["sum"] += val
                st["count"] += 1
                st["recent"].append((t_sec, val))
                validity = "VALID"
            else:
                validity = "MISSING_SAMPLE"

            # Trend calculation over recent valid window
            trend = "STABLE"
            if len(st["recent"]) >= 3:
                dt = max(0.1, st["recent"][-1][0] - st["recent"][0][0])
                slope = (st["recent"][-1][1] - st["recent"][0][1]) / dt
                tol = max(0.02, abs(st["sum"] / max(1, st["count"])) * 0.003)
                if slope > tol:
                    trend = "RISING"
                elif slope < -tol:
                    trend = "FALLING"

            # Documented Threshold Gating (only when configured!)
            thresh_status = "NOT_CONFIGURED"
            if val is not None and bounds:
                has_limits = any(k in bounds for k in ("warn_high", "crit_high", "warn_low", "crit_low"))
                if has_limits:
                    thresh_status = "NOMINAL"
                    if ("crit_high" in bounds and val >= bounds["crit_high"]) or ("crit_low" in bounds and val <= bounds["crit_low"]):
                        thresh_status = "CRITICAL"
                    elif ("warn_high" in bounds and val >= bounds["warn_high"]) or ("warn_low" in bounds and val <= bounds["warn_low"]):
                        thresh_status = "WARNING"
            elif val is None:
                thresh_status = "NO_SAMPLE"

            live_channels[cname] = {
                "canonical_name": cname,
                "display_name": meta.display_name,
                "original_column": meta.original_column,
                "value": round(val, 3) if val is not None else None,
                "unit": meta.unit,
                "raw_unit": meta.raw_unit,
                "conversion_rule": meta.conversion_rule,
                "data_origin": meta.validity_status,  # MEASURED or CALCULATED
                "validity": validity,
                "min": round(st["min"], 3) if st["min"] is not None else None,
                "max": round(st["max"], 3) if st["max"] is not None else None,
                "avg": round(st["sum"] / st["count"], 3) if st["count"] > 0 else None,
                "trend": trend,
                "threshold_status": thresh_status,
                "bounds": bounds,
            }
        return live_channels

    def _compute_digital_twin(
        self,
        t_sec: float,
        canonical: Dict[str, Optional[float]],
        raw: Dict[str, Any],
        engine_profile: str,
    ) -> Dict[str, Any]:
        """Module 3: Physics-informed Digital Twin comparison with explicit validity and MAE/RMSE validation."""
        rpm = canonical.get("engine_speed_rpm")
        if rpm is None:
            return {
                "model_validity": "INSUFFICIENT_INPUTS",
                "validity_reason": "Required crankshaft/engine RPM measurement is absent on this airframe.",
                "operating_state": "UNKNOWN",
                "throttle_source": "UNAVAILABLE",
                "estimated_throttle_pct": None,
                "volumetric_efficiency": None,
                "air_mass_flow_kg_s": None,
                "comparisons": [],
                "validation_metrics": {"normalized_z_mae": None, "normalized_z_rmse": None, "sample_count": len(self.rolling_history) + 1},
                "model_confidence": 0.0,
                "residuals_by_channel": {},
                "z_scores_by_channel": {},
            }

        # Derive operating state from actual speed / vertical speed / altitude / throttle
        alt_m = canonical.get("altitude_m")
        ias = canonical.get("indicated_airspeed_mps")
        throttle = canonical.get("throttle_pct")
        vspd = raw.get("VSpd")

        if throttle is None:
            # Explicit estimate of power setting from RPM curve when throttle lever unavailable (distinctly marked ESTIMATED)
            max_rpm = 2700.0 if engine_profile == "GA_PISTON" else 3880.0
            idle_rpm = 650.0 if engine_profile == "GA_PISTON" else 890.0
            est_throttle = max(0.0, min(100.0, ((rpm - idle_rpm) / max(100.0, max_rpm - idle_rpm)) * 100.0))
            throttle_source = "ESTIMATED_FROM_RPM"
        else:
            est_throttle = float(throttle)
            throttle_source = "MEASURED"

        amb_p = canonical.get("ambient_pressure_bar")
        if amb_p is None and alt_m is not None:
            # Standard ISA barometric formula from measured altitude
            amb_p = 1.01325 * ((max(0.1, 1.0 - 2.25577e-5 * max(0.0, alt_m))) ** 5.25588)
        amb_p = amb_p if amb_p is not None else 1.01325
        amb_t = canonical.get("ambient_temperature_c") if canonical.get("ambient_temperature_c") is not None else 15.0

        # Operating Regime Classification
        if rpm < 950:
            op_state = "IDLE_OR_TAXI"
        elif vspd is not None and vspd > 300:
            op_state = "CLIMB"
        elif vspd is not None and vspd < -300:
            op_state = "DESCENT"
        elif rpm > (2450 if engine_profile == "GA_PISTON" else 3400):
            op_state = "HIGH_POWER"
        else:
            op_state = "CRUISE"

        if engine_profile == "AE330":
            if rpm < 450:
                # Engine starting / cranking transient: steady-state MVEM cruise equations paused safely
                return {
                    "model_validity": "START_TRANSIENT_BYPASS",
                    "validity_reason": "Engine speed < 450 RPM (Start / Cranking / Shutdown transient); steady-state MVEM observer bypassed.",
                    "operating_state": "START_OR_SHUTDOWN",
                    "throttle_source": throttle_source,
                    "estimated_throttle_pct": round(est_throttle, 1),
                    "volumetric_efficiency": None,
                    "air_mass_flow_kg_s": None,
                    "comparisons": [],
                    "validation_metrics": {"normalized_z_mae": None, "normalized_z_rmse": None, "sample_count": len(self.rolling_history) + 1},
                    "model_confidence": 0.4,
                    "residuals_by_channel": {},
                    "z_scores_by_channel": {},
                }
            expected = self.expected_model.calculate_expected_state(
                throttle_pct=est_throttle,
                ambient_pressure_bar=amb_p,
                ambient_temperature_c=amb_t,
                current_rpm=rpm,
            )
            # Also calculate volumetric efficiency & air mass flow from AE330 MVEM physics equations
            map_meas = canonical.get("manifold_pressure_bar") or expected["expected_manifold_pressure_bar"]
            vol_eff = self.airflow_model.calculate_volumetric_efficiency(rpm, map_meas)
            air_mass_kgs = self.airflow_model.calculate_cylinder_air_mass_flow(rpm, map_meas, 273.15 + amb_t + 20.0)
            model_validity = "CALIBRATED_AE330_MVEM"
            validity_reason = "Calibrated AE330 Mean Value Engine Model synchronized with incoming state inputs."
            model_conf = 0.94 if throttle is not None else 0.84
        elif engine_profile == "PISTON_SCENARIO":
            if rpm < 450:
                return {
                    "model_validity": "START_TRANSIENT_BYPASS",
                    "validity_reason": "Engine speed < 450 RPM (Start / Cranking transient); steady-state twin observer bypassed.",
                    "operating_state": "START_OR_SHUTDOWN",
                    "throttle_source": throttle_source,
                    "estimated_throttle_pct": round(est_throttle, 1),
                    "volumetric_efficiency": None,
                    "air_mass_flow_kg_s": None,
                    "comparisons": [],
                    "validation_metrics": {"normalized_z_mae": None, "normalized_z_rmse": None, "sample_count": len(self.rolling_history) + 1},
                    "model_confidence": 0.45,
                    "residuals_by_channel": {},
                    "z_scores_by_channel": {},
                }
            expected = {
                "expected_engine_speed_rpm": round(680.0 + 19.8 * est_throttle, 1),
                "expected_cylinder_head_temperature_c": round(80.0 + 1.15 * est_throttle + 0.15 * (amb_t - 15.0), 1),
                "expected_exhaust_gas_temperature_c": round(280.0 + 5.65 * est_throttle, 1),
                "expected_oil_temperature_c": round(44.0 + 0.44 * est_throttle + 0.15 * (amb_t - 15.0), 1),
                "expected_oil_pressure_bar": round(min(6.2, 0.90 + 1.88 * (rpm / 1000.0)), 2),
                "expected_fuel_flow_lph": round(7.5 + 0.39 * est_throttle, 2),
            }
            vol_eff = self.airflow_model.calculate_volumetric_efficiency(rpm, 1.013)
            air_mass_kgs = self.airflow_model.calculate_cylinder_air_mass_flow(rpm, 1.013, 273.15 + amb_t + 15.0)
            model_validity = "CALIBRATED_PISTON_SCENARIO_MVEM"
            validity_reason = "Calibrated 4-stroke scenario observer coupled to measured RPM, throttle, and ambient conditions."
            model_conf = 0.92
        else:
            # Air-cooled GA Piston (Lycoming IO-360 / NGAFID Fleet) empirical reference curve conditioned on RPM & OAT
            # Explicitly flagged as PROVISIONAL reference (AE330 diesel MVEM not applicable to air-cooled avgas piston)
            th_r = est_throttle / 100.0
            expected = {
                "expected_engine_speed_rpm": round(rpm, 1),
                "expected_cylinder_head_temperature_c": round(75.0 + 115.0 * (th_r ** 0.75) + 0.3 * (amb_t - 15.0), 1),
                "expected_exhaust_gas_temperature_c": round(430.0 + 370.0 * (th_r ** 0.7), 1),
                "expected_oil_temperature_c": round(40.0 + 38.0 * (th_r ** 0.65) + 0.25 * (amb_t - 15.0), 1),
                "expected_oil_pressure_bar": round(min(5.5, 2.4 + 2.6 * min(1.0, rpm / 2400.0)), 2),
                "expected_fuel_flow_lph": round(8.0 + 44.0 * (th_r ** 1.15), 2),
            }
            vol_eff = None
            air_mass_kgs = None
            model_validity = "PROVISIONAL_GA_PISTON_REF"
            validity_reason = (
                "Provisional air-cooled 4-cyl reference model conditioned on measured RPM & OAT "
                "(MAP/throttle unmeasured on NGAFID airframe; AE330 diesel MVEM not applicable)."
            )
            model_conf = 0.72

        sigmas = {
            "engine_speed_rpm": 40.0,
            "manifold_pressure_bar": 0.08,
            "fuel_flow_lph": 3.5 if engine_profile == "GA_PISTON" else 1.2,
            "coolant_temperature_c": 3.0,
            "oil_temperature_c": 6.0 if engine_profile == "GA_PISTON" else 3.5,
            "cylinder_head_temperature_c": 12.0 if engine_profile == "GA_PISTON" else 6.0,
            "exhaust_gas_temperature_c": 35.0 if engine_profile == "GA_PISTON" else 20.0,
            "oil_pressure_bar": 0.45 if engine_profile == "GA_PISTON" else 0.3,
        }

        comparisons = []
        residuals_by_channel: Dict[str, float] = {}
        z_scores_by_channel: Dict[str, float] = {}

        tracked_pairs = [
            ("engine_speed_rpm", "Crankshaft Speed", "rpm", "expected_engine_speed_rpm"),
            ("manifold_pressure_bar", "Manifold Pressure (MAP)", "bar", "expected_manifold_pressure_bar"),
            ("cylinder_head_temperature_c", "Cylinder Head Temp (Avg)", "celsius", "expected_cylinder_head_temperature_c"),
            ("exhaust_gas_temperature_c", "Exhaust Gas Temp (Avg)", "celsius", "expected_exhaust_gas_temperature_c"),
            ("coolant_temperature_c", "Coolant Temperature", "celsius", "expected_coolant_temperature_c"),
            ("oil_temperature_c", "Oil Temperature", "celsius", "expected_oil_temperature_c"),
            ("oil_pressure_bar", "Oil Pressure", "bar", "expected_oil_pressure_bar"),
            ("fuel_flow_lph", "Fuel Flow Rate", "lph", "expected_fuel_flow_lph"),
        ]

        all_z_abs = []
        for ch, label, unit, exp_key in tracked_pairs:
            meas = canonical.get(ch)
            mod = expected.get(exp_key)
            if meas is None and mod is None:
                comparisons.append({
                    "channel": ch, "label": label, "unit": unit,
                    "measured": None, "modelled": None, "residual": None,
                    "pct_deviation": None, "z_score": None,
                    "status": "UNAVAILABLE", "mae": None, "rmse": None, "bias": None,
                })
                continue
            if meas is None:
                comparisons.append({
                    "channel": ch, "label": label, "unit": unit,
                    "measured": None, "modelled": mod, "residual": None,
                    "pct_deviation": None, "z_score": None,
                    "status": "UNMEASURED_CHANNEL", "mae": None, "rmse": None, "bias": None,
                })
                continue
            if mod is None:
                comparisons.append({
                    "channel": ch, "label": label, "unit": unit,
                    "measured": round(meas, 3), "modelled": None, "residual": None,
                    "pct_deviation": None, "z_score": None,
                    "status": "NO_MODEL_EXPECTATION", "mae": None, "rmse": None, "bias": None,
                })
                continue

            resid = float(meas - mod)
            pct_dev = (resid / abs(mod) * 100.0) if abs(mod) > 1e-3 else None
            sigma = sigmas.get(ch, 1.0)
            z = resid / sigma

            residuals_by_channel[ch] = round(resid, 3)
            z_scores_by_channel[ch] = round(z, 2)
            all_z_abs.append(abs(z))

            errs = self.twin_error_accum.setdefault(ch, [])
            errs.append(resid)
            arr_e = np.array(errs, dtype=float)
            mae = float(np.mean(np.abs(arr_e)))
            rmse = float(np.sqrt(np.mean(arr_e ** 2)))
            bias = float(np.mean(arr_e))

            status = "NOMINAL"
            if abs(z) >= 3.0:
                status = "SIGNIFICANT_DEVIATION"
            elif abs(z) >= 2.0:
                status = "ADVISORY_DRIFT"

            comparisons.append({
                "channel": ch,
                "label": label,
                "unit": unit,
                "measured": round(meas, 3),
                "modelled": round(mod, 3),
                "residual": round(resid, 3),
                "pct_deviation": round(pct_dev, 2) if pct_dev is not None else None,
                "z_score": round(z, 2),
                "status": status,
                "mae": round(mae, 3),
                "rmse": round(rmse, 3),
                "bias": round(bias, 3),
            })

        # Compute aggregate MAE/RMSE across thermal/pressure normalized errors
        norm_errs = [abs(z) for z in all_z_abs]
        agg_mae = round(float(np.mean(norm_errs)), 3) if norm_errs else None
        agg_rmse = round(float(np.sqrt(np.mean(np.square(norm_errs)))), 3) if norm_errs else None

        return {
            "model_validity": model_validity,
            "validity_reason": validity_reason,
            "operating_state": op_state,
            "throttle_source": throttle_source,
            "estimated_throttle_pct": round(est_throttle, 1),
            "volumetric_efficiency": round(vol_eff, 4) if vol_eff is not None else None,
            "air_mass_flow_kg_s": round(air_mass_kgs, 4) if air_mass_kgs is not None else None,
            "model_confidence": model_conf,
            "comparisons": comparisons,
            "residuals_by_channel": residuals_by_channel,
            "z_scores_by_channel": z_scores_by_channel,
            "validation_metrics": {
                "normalized_z_mae": agg_mae,
                "normalized_z_rmse": agg_rmse,
                "sample_count": len(self.rolling_history) + 1,
            },
        }

    def _compute_ml_and_predictive(
        self,
        t_sec: float,
        canonical: Dict[str, Optional[float]],
        raw: Dict[str, Any],
        twin_res: Dict[str, Any],
        engine_profile: str,
        current_ehi: float,
        do_model_inference: bool,
    ) -> Dict[str, Any]:
        """Module 6: Real ML anomaly/fault inference + genuine trend trajectory forecasting with C-MAPSS limitations."""
        cfg = default_config_manager.get_config()
        ml_enabled = cfg.get("models", {}).get("enable_ml_inference", True) and self.prediction_service is not None

        if do_model_inference and ml_enabled and self.prediction_service:
            # Build input dict containing both raw columns and canonical aliases so trained .joblib models inspect real signals
            feat_input: Dict[str, Any] = dict(raw)
            feat_input.update({k: v for k, v in canonical.items() if v is not None})
            feat_input.setdefault("engine_rpm", canonical.get("engine_speed_rpm") or 0.0)
            feat_input.setdefault("cht_avg_c", canonical.get("cylinder_head_temperature_c") or 0.0)
            feat_input.setdefault("egt_avg_c", canonical.get("exhaust_gas_temperature_c") or 0.0)
            feat_input.setdefault("coolant_temp_c", canonical.get("coolant_temperature_c") or 0.0)
            feat_input.setdefault("manifold_pressure_bar", canonical.get("manifold_pressure_bar") or 1.0)
            feat_input.setdefault("oil_temperature_c", canonical.get("oil_temperature_c") or 60.0)
            feat_input.setdefault("oil_pressure_bar", canonical.get("oil_pressure_bar") or 3.5)
            feat_input.setdefault("fuel_flow_lph", canonical.get("fuel_flow_lph") or 15.0)
            feat_input["time_sec"] = t_sec

            anom_model_id = cfg["models"].get("anomaly_model_id", "SPECTAR_ANOMALY_ISOLATION_FOREST_V1.0")
            fault_model_id = cfg["models"].get("fault_classifier_id", "SPECTAR_FAULT_RANDOM_FOREST_V1.0")

            anom_out = None
            fault_out = None
            if canonical.get("engine_speed_rpm") is not None:
                try:
                    anom_out = self.prediction_service.predict("ANOMALY_DETECTION", feat_input, model_id=anom_model_id, domain="AERO_PISTON")
                except Exception:
                    anom_out = None
                try:
                    if engine_profile == "AE330":
                        fault_out = self.prediction_service.predict("FAULT_CLASSIFICATION", feat_input, model_id=fault_model_id, domain="AERO_PISTON")
                except Exception:
                    fault_out = None

            self.last_ml_result = {
                "timestamp_sec": t_sec,
                "anomaly_model": anom_out.to_dict() if anom_out else None,
                "fault_classifier": fault_out.to_dict() if fault_out else None,
            }

        # Trajectory & Health Forecast from actual observed EHI history (empirical OLS regression + residual SE cone)
        horizon_mins = int(cfg.get("sampling", {}).get("predictive_horizon_minutes", 30))
        pts = [(pt["timestamp_sec"], pt["ehi"]) for pt in self.ehi_history[-40:]]
        slope_per_min = 0.0
        residual_se = 1.2
        if len(pts) >= 5:
            x = np.array([p[0] for p in pts], dtype=float) / 60.0
            y = np.array([p[1] for p in pts], dtype=float)
            x_centered = x - np.mean(x)
            denom = float(np.sum(x_centered ** 2))
            if denom > 1e-6:
                slope_per_min = float(np.sum(x_centered * (y - np.mean(y))) / denom)
                # Dampen extreme transient initial slopes conservatively
                slope_per_min = max(-2.5, min(1.5, slope_per_min))
                y_hat = np.mean(y) + slope_per_min * x_centered
                residual_se = max(0.8, float(np.sqrt(np.mean((y - y_hat) ** 2))))

        forecast_points = []
        steps_f = 5
        if current_ehi is not None:
            for i in range(steps_f + 1):
                dt_m = (horizon_mins / steps_f) * i
                proj = max(0.0, min(100.0, current_ehi + slope_per_min * dt_m))
                cone = residual_se * math.sqrt(1.0 + dt_m / 10.0)
                forecast_points.append({
                    "offset_min": round(dt_m, 1),
                    "projected_ehi": round(proj, 2),
                    "lower_1sigma": round(max(0.0, proj - cone), 2),
                    "upper_1sigma": round(min(100.0, proj + cone), 2),
                })

        time_to_advisory_min = None
        if current_ehi is not None and slope_per_min < -0.02 and current_ehi > 70.0:
            time_to_advisory_min = round((current_ehi - 70.0) / abs(slope_per_min), 1)

        anom_info = self.last_ml_result.get("anomaly_model") or {}
        anom_prob = anom_info.get("anomaly_score")
        # Normalize IsolationForest raw score or bounded probability cleanly for UI readability
        if anom_prob is not None:
            anom_prob_pct = round(max(0.0, min(100.0, float(anom_prob))), 1)
        else:
            max_z = max([abs(v) for v in twin_res.get("z_scores_by_channel", {}).values()] + [0.0])
            anom_prob_pct = round(min(99.0, max_z * 18.0), 1)

        return {
            "prediction_timestamp_sec": t_sec,
            "horizon_minutes": horizon_mins,
            "slope_ehi_per_min": round(slope_per_min, 4),
            "forecast_trajectory": forecast_points,
            "historical_ehi_trace": self.ehi_history[-40:],
            "anomaly_probability_pct": anom_prob_pct,
            "estimated_time_to_advisory_min": time_to_advisory_min,
            "rul_status": "CONDITIONAL_TREND_ONLY" if time_to_advisory_min else "NO_DEGRADATION_THRESHOLD_CROSSED",
            "rul_scientific_note": (
                "NASA C-MAPSS turbofan model (SPECTAR_RUL_GBM_REGRESSOR_V1.0) is excluded from direct "
                "aero-piston hours inference due to engine-type domain mismatch. Forecast uses empirical "
                "flight health slope and validated piston anomaly classifiers."
            ),
            "ml_inference": self.last_ml_result,
        }

    def _compute_multi_layer_diagnosis(
        self,
        t_sec: float,
        canonical: Dict[str, Optional[float]],
        live_channels: Dict[str, Dict[str, Any]],
        twin_res: Dict[str, Any],
        ml_pred: Dict[str, Any],
        engine_profile: str,
        step_label: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Module 5: Multi-layer fault detection & evidence fusion with Normal->Warning->Critical->Recovered lifecycle."""
        cfg = default_config_manager.get_config()
        persist_req = int(cfg.get("sampling", {}).get("persistence_window_steps", 3))

        # Check anomaly conditions across multiple physics/threshold/statistical rules
        checks: List[Dict[str, Any]] = []
        cht = canonical.get("cylinder_head_temperature_c")
        cht_bounds = default_config_manager.get_bounds("cylinder_head_temperature_c", engine_profile)
        cht_warn = cht_bounds.get("warn_high", 215.0 if engine_profile == "GA_PISTON" else 180.0)
        cht_crit = cht_bounds.get("crit_high", 245.0 if engine_profile == "GA_PISTON" else 250.0)
        if cht is not None and cht >= cht_warn:
            checks.append({
                "fault_code": "THERMAL_OVERHEAT",
                "fault_name": "Cylinder Head Overheating / Cooling Deficit",
                "subsystem": "THERMAL_COOLING",
                "severity": "CRITICAL" if cht >= cht_crit else "WARNING",
                "confidence": min(0.95, 0.65 + (cht - cht_warn) / 40.0),
                "evidence": [f"CHT measured {cht:.1f}°C >= threshold {cht_warn:.1f}°C"],
                "method": "Rule-Based Bounds + Physics Thermal Residual",
                "explanation": f"Measured CHT ({cht:.1f}°C) exceeds sustained operating limit ({cht_warn:.1f}°C), elevating knock/scuff risk.",
                "action": "Reduce throttle / increase airspeed for airflow cooling; inspect cooling baffles or radiator fouling.",
            })

        # Multi-cylinder dispersion / injector coking / rough running
        cyl_chts = [canonical.get(f"cht_{i}_c") for i in (1, 2, 3, 4) if canonical.get(f"cht_{i}_c") is not None]
        cyl_egts = [canonical.get(f"egt_{i}_c") for i in (1, 2, 3, 4) if canonical.get(f"egt_{i}_c") is not None]
        if len(cyl_chts) >= 3:
            spread = max(cyl_chts) - min(cyl_chts)
            if spread >= 35.0:
                checks.append({
                    "fault_code": "CYLINDER_IMBALANCE",
                    "fault_name": "Cylinder Thermal Dispersion / Combustion Imbalance",
                    "subsystem": "COMBUSTION_FUEL",
                    "severity": "CRITICAL" if spread >= 55.0 else "WARNING",
                    "confidence": min(0.92, 0.58 + (spread - 35.0) / 50.0),
                    "evidence": [f"Inter-cylinder CHT spread = {spread:.1f}°C across {len(cyl_chts)} cylinders"],
                    "method": "Multi-Cylinder Statistical Dispersion + Evidence Fusion",
                    "explanation": f"Cylinder temperature imbalance of {spread:.1f}°C indicates uneven fuel/air distribution, baffling loss, or injector fouling.",
                    "action": "Inspect hot/cold cylinder spark/glow plugs, fuel injectors, and intake gaskets.",
                })

        # Oil Pressure / Lubrication Anomaly
        oil_p = canonical.get("oil_pressure_bar")
        rpm = canonical.get("engine_speed_rpm")
        oilp_bounds = default_config_manager.get_bounds("oil_pressure_bar", engine_profile)
        op_warn_low = oilp_bounds.get("warn_low", 1.72 if engine_profile == "GA_PISTON" else 2.3)
        op_crit_low = oilp_bounds.get("crit_low", 1.0 if engine_profile == "GA_PISTON" else 0.9)
        if oil_p is not None and rpm is not None and rpm > 1200 and oil_p <= op_warn_low:
            checks.append({
                "fault_code": "LOW_OIL_PRESSURE",
                "fault_name": "Lubrication Oil Pressure Loss",
                "subsystem": "LUBRICATION",
                "severity": "CRITICAL" if oil_p <= op_crit_low else "WARNING",
                "confidence": min(0.97, 0.72 + (op_warn_low - oil_p) * 0.25),
                "evidence": [f"Oil pressure {oil_p:.2f} bar at {rpm:.0f} RPM (below {op_warn_low:.2f} bar limit)"],
                "method": "Lubrication Limit Check + Residual Z-Score",
                "explanation": f"Oil pressure fell to {oil_p:.2f} bar under active load ({rpm:.0f} RPM), risking bearing starvation.",
                "action": "Command immediate power reduction and prepare precautionary RTB / landing.",
            })

        # Oil Overheat
        oil_t = canonical.get("oil_temperature_c")
        oilt_bounds = default_config_manager.get_bounds("oil_temperature_c", engine_profile)
        ot_warn = oilt_bounds.get("warn_high", 105.0 if engine_profile == "GA_PISTON" else 125.0)
        if oil_t is not None and oil_t >= ot_warn:
            checks.append({
                "fault_code": "OIL_OVERHEAT",
                "fault_name": "Oil Cooler Deficit / Oil Temperature Excursion",
                "subsystem": "LUBRICATION",
                "severity": "CRITICAL" if oil_t >= oilt_bounds.get("crit_high", 140.0) else "WARNING",
                "confidence": 0.85,
                "evidence": [f"Oil temperature {oil_t:.1f}°C >= {ot_warn:.1f}°C"],
                "method": "Thermodynamic Oil Sump Limit Check",
                "explanation": "Oil temperature exceeding nominal cooler rejection envelope reduces viscosity film strength.",
                "action": "Inspect oil cooler airflow path and thermostatic bypass valve.",
            })

        # Induction / Boost / Intake Pressure Deviation (when MAP measured)
        z_map = twin_res.get("z_scores_by_channel", {}).get("manifold_pressure_bar")
        if z_map is not None and abs(z_map) >= 3.0:
            checks.append({
                "fault_code": "INTAKE_PRESSURE_ANOMALY",
                "fault_name": "Intake / Boost Pressure Deviation",
                "subsystem": "INDUCTION",
                "severity": "CRITICAL" if abs(z_map) >= 4.5 else "WARNING",
                "confidence": min(0.92, 0.60 + abs(z_map) * 0.06),
                "evidence": [f"MAP twin innovation Z-score = {z_map:+.2f}σ"],
                "method": "MVEM Physics Residual Discrepancy",
                "explanation": "Observed intake manifold pressure diverges significantly from throttle/RPM expectation.",
                "action": "Check intake ducting clamps, air filter restriction, and turbocharger wastegate.",
            })

        # Electrical / Avionics Bus Low Voltage
        volt = canonical.get("bus_voltage_v")
        volt_b = default_config_manager.get_bounds("bus_voltage_v", engine_profile)
        if volt is not None and rpm is not None and rpm > 1400 and volt < volt_b.get("warn_low", 24.5):
            checks.append({
                "fault_code": "LOW_BUS_VOLTAGE",
                "fault_name": "Alternator / Avionics Bus Undervoltage",
                "subsystem": "ELECTRICAL",
                "severity": "CRITICAL" if volt < volt_b.get("crit_low", 22.0) else "WARNING",
                "confidence": 0.82,
                "evidence": [f"Bus voltage {volt:.2f}V < {volt_b.get('warn_low', 24.5)}V during active flight RPM"],
                "method": "Electrical Load Rule",
                "explanation": "Alternator output below nominal 28V bus range risks ECU/avionics brownout.",
                "action": "Verify alternator belt/clutch and electrical load shedding.",
            })

        # Abnormal Vibration / Misfire Anomaly (when piezo/IMU vibration channel measured on piston airframe)
        vib = canonical.get("vibration_g")
        if vib is not None and rpm is not None and rpm > 900 and engine_profile in ("AE330", "PISTON_SCENARIO") and vib >= 0.21:
            checks.append({
                "fault_code": "ABNORMAL_VIBRATION_MISFIRE",
                "fault_name": "High Engine Vibration / Suspected Cylinder Misfire",
                "subsystem": "COMBUSTION_MECHANICAL",
                "severity": "CRITICAL" if vib >= 0.27 else "WARNING",
                "confidence": min(0.94, 0.65 + (vib - 0.21) * 2.5),
                "evidence": [f"Vibration RMS {vib:.3f}g >= 0.210g threshold at {rpm:.0f} RPM"],
                "method": "Mechanical Vibration Envelope + Combustion Stability Rule",
                "explanation": f"Elevated engine vibration ({vib:.3f}g) combined with load instability indicates misfire or reciprocating imbalance.",
                "action": "Check ignition/injection firing consistency, propeller balance, and engine mount isolation.",
            })

        # Unexplained RPM drop relative to throttle expectation on scenario profile
        z_rpm = twin_res.get("z_scores_by_channel", {}).get("engine_speed_rpm")
        if z_rpm is not None and z_rpm <= -3.5 and rpm is not None and engine_profile in ("AE330", "PISTON_SCENARIO"):
            checks.append({
                "fault_code": "RPM_POWER_LOSS",
                "fault_name": "Crankshaft RPM Loss / Torque Deficit",
                "subsystem": "PROPULSION_DYNAMICS",
                "severity": "CRITICAL" if z_rpm <= -5.5 else "WARNING",
                "confidence": min(0.93, 0.65 + abs(z_rpm) * 0.04),
                "evidence": [f"RPM innovation Z-score = {z_rpm:+.2f}σ (Measured {rpm:.0f} RPM vs Throttle Expected)"],
                "method": "Rotational Speed vs Throttle Torque Deficit Residual",
                "explanation": "Engine rotational speed drops substantially below expected power-lever target, indicating misfire or mechanical drag.",
                "action": "Inspect cylinder combustion, throttle linkage, and fuel delivery.",
            })

        # Generic Unattributed ML / Statistical Anomaly Check if ML scores anomalous without explicit rule trigger
        ml_anom = (ml_pred.get("ml_inference") or {}).get("anomaly_model") or {}
        if not checks and ml_anom.get("prediction") in (-1, 1, "ANOMALY", "1") and ml_pred.get("anomaly_probability_pct", 0) > 65:
            checks.append({
                "fault_code": "UNATTRIBUTED_ANOMALY",
                "fault_name": "Multi-Channel Statistical Anomaly (Root Cause Unconfirmed)",
                "subsystem": "CROSS_CHANNEL",
                "severity": "WARNING",
                "confidence": round(min(0.70, ml_pred.get("anomaly_probability_pct", 50) / 100.0), 2),
                "evidence": [f"ML Anomaly Detector ({ml_anom.get('model_id')}) score elevated without single-rule breach"],
                "method": "Unsupervised Anomaly Detection (Honest Unattributed Reporting)",
                "explanation": "Statistical pattern deviates from baseline without sufficient isolating evidence to claim a definitive root cause.",
                "action": "Monitor multi-channel trends closely; verify sensor consistency before fault attribution.",
            })

        triggered_codes = {c["fault_code"]: c for c in checks}

        # Update lifecycle state machine: Normal -> Warning -> Critical -> Recovered
        all_known_codes = set(self.fault_events.keys()) | set(triggered_codes.keys())
        for code in all_known_codes:
            if code in triggered_codes:
                info = triggered_codes[code]
                cnt = self.persistence_counters.get(code, 0) + 1
                self.persistence_counters[code] = cnt
                is_confirmed = cnt >= persist_req or info["severity"] == "CRITICAL"

                prev = self.fault_events.get(code)
                if not prev or prev["lifecycle_state"] == "RECOVERED":
                    self.fault_events[code] = {
                        "fault_code": code,
                        "fault_name": info["fault_name"],
                        "subsystem": info["subsystem"],
                        "severity": info["severity"],
                        "lifecycle_state": "CONFIRMED" if is_confirmed else "SUSPECTED",
                        "alert_status": info["severity"],
                        "first_detected_t": round(t_sec, 2),
                        "last_seen_t": round(t_sec, 2),
                        "persistence_steps": cnt,
                        "confidence": round(info["confidence"], 3),
                        "supporting_evidence": info["evidence"],
                        "detection_methodology": info["method"],
                        "explanation": info["explanation"],
                        "recommended_action": info["action"],
                    }
                    self._record_event("DIAGNOSTICS", "FAULT_DETECTED", info["severity"], f"{info['fault_name']}: {info['evidence'][0]}")
                else:
                    prev["last_seen_t"] = round(t_sec, 2)
                    prev["persistence_steps"] = cnt
                    prev["severity"] = info["severity"]
                    prev["alert_status"] = info["severity"]
                    prev["confidence"] = round(info["confidence"], 3)
                    prev["supporting_evidence"] = info["evidence"]
                    prev["lifecycle_state"] = "CONFIRMED" if is_confirmed else "SUSPECTED"
            else:
                self.persistence_counters[code] = 0
                prev = self.fault_events.get(code)
                if prev and prev["lifecycle_state"] != "RECOVERED":
                    prev["lifecycle_state"] = "RECOVERED"
                    prev["alert_status"] = "RECOVERED"
                    prev["recovered_t"] = round(t_sec, 2)
                    self._record_event("DIAGNOSTICS", "FAULT_RECOVERED", "INFO", f"{prev['fault_name']} returned within nominal envelope.")

        active_faults = [f for f in self.fault_events.values() if f["lifecycle_state"] != "RECOVERED"]
        recovered_faults = [f for f in self.fault_events.values() if f["lifecycle_state"] == "RECOVERED"]

        return {
            "overall_alert_state": (
                "CRITICAL" if any(f["severity"] == "CRITICAL" for f in active_faults)
                else "WARNING" if active_faults
                else "RECOVERED" if recovered_faults
                else "NORMAL"
            ),
            "active_fault_count": len(active_faults),
            "active_faults": active_faults,
            "recovered_faults": recovered_faults,
            "dataset_maintenance_context": step_label.get("fault_label"),
        }

    def _compute_engine_health(
        self,
        t_sec: float,
        canonical: Dict[str, Optional[float]],
        twin_res: Dict[str, Any],
        diag_res: Dict[str, Any],
        engine_profile: str,
    ) -> Dict[str, Any]:
        """Module 4: Scientifically justified Engine Health Index with transparent factor contributions."""
        assert self.active_dataset is not None
        # Compute transparent penalties per physical domain factor
        z_map = twin_res.get("z_scores_by_channel", {})

        # 1. Thermal Deviation Penalty
        cht_z = abs(z_map.get("cylinder_head_temperature_c", 0.0))
        egt_z = abs(z_map.get("exhaust_gas_temperature_c", 0.0))
        cool_z = abs(z_map.get("coolant_temperature_c", 0.0))
        thermal_pen = min(35.0, max(0.0, (max(cht_z, egt_z, cool_z) - 1.5) * 6.5))

        # 2. Pressure & Lubrication Deviation Penalty
        oilp_z = abs(z_map.get("oil_pressure_bar", 0.0))
        oilt_z = abs(z_map.get("oil_temperature_c", 0.0))
        map_z = abs(z_map.get("manifold_pressure_bar", 0.0))
        pressure_pen = min(35.0, max(0.0, (max(oilp_z, oilt_z, map_z) - 1.5) * 7.5))

        # 3. Rotational Stability Penalty
        rpm_recent = [v[1] for v in self.channel_stats.get("engine_speed_rpm", {}).get("recent", [])]
        rpm_cv = (float(np.std(rpm_recent)) / max(200.0, float(np.mean(rpm_recent)))) if len(rpm_recent) >= 4 else 0.0
        rpm_pen = min(15.0, max(0.0, (rpm_cv - 0.06) * 80.0))

        # 4. Active Fault Severity Penalty
        fault_pen = 0.0
        for f in diag_res.get("active_faults", []):
            fault_pen += 22.0 if f["severity"] == "CRITICAL" else 9.0
        fault_pen = min(50.0, fault_pen)

        # 5. Sensor Availability & Reliability Impact on Confidence (never invent missing scores!)
        if canonical.get("engine_speed_rpm") is None:
            return {
                "ehi": None,
                "classification": "INSUFFICIENT_PISTON_INPUTS",
                "trend": "UNAVAILABLE",
                "delta_ehi": 0.0,
                "confidence": 0.15,
                "uncertainty_margin": 45.0,
                "factor_contributions": [],
                "contributing_parameters": [],
                "note": "Airframe lacks piston propulsion telemetry (RPM/CHT/Oil). EHI omitted rather than fabricated.",
            }

        core_avail = sum(
            1 for k in ("engine_speed_rpm", "cylinder_head_temperature_c", "oil_pressure_bar", "oil_temperature_c", "fuel_flow_lph")
            if canonical.get(k) is not None
        )
        sensor_conf = round(max(0.30, core_avail / 5.0), 2)

        ehi = round(max(0.0, min(100.0, 100.0 - (thermal_pen + pressure_pen + rpm_pen + fault_pen))), 2)
        classification = (
            "OPTIMAL" if ehi >= 90.0
            else "ACCEPTABLE" if ehi >= 75.0
            else "DEGRADED" if ehi >= 55.0
            else "CRITICAL"
        )

        # Health trend
        prev_ehi = self.ehi_history[-1]["ehi"] if self.ehi_history else ehi
        delta_ehi = round(ehi - prev_ehi, 3)
        trend_dir = "IMPROVING" if delta_ehi > 0.2 else "DEGRADING" if delta_ehi < -0.2 else "STABLE"

        self.ehi_history.append({
            "timestamp_sec": round(t_sec, 2),
            "ehi": ehi,
            "classification": classification,
        })
        if len(self.ehi_history) > 600:
            self.ehi_history = self.ehi_history[-600:]

        return {
            "ehi": ehi,
            "classification": classification,
            "trend": trend_dir,
            "delta_ehi": delta_ehi,
            "confidence": sensor_conf,
            "uncertainty_margin": round((1.0 - sensor_conf) * 18.0 + 1.5, 2),
            "factor_contributions": [
                {"factor": "Thermal Envelope Deviation", "penalty_points": round(thermal_pen, 2), "weight_description": "CHT / EGT / Coolant residual Z > 1.5σ"},
                {"factor": "Lubrication & Induction Pressure", "penalty_points": round(pressure_pen, 2), "weight_description": "Oil Pressure / Oil Temp / MAP residual Z > 1.5σ"},
                {"factor": "Rotational RPM Instability", "penalty_points": round(rpm_pen, 2), "weight_description": "Crankshaft speed CV over sliding window"},
                {"factor": "Confirmed / Suspected Faults", "penalty_points": round(fault_pen, 2), "weight_description": "Multi-layer active fault penalty"},
            ],
            "contributing_parameters": [
                {"parameter": ch, "residual": twin_res["residuals_by_channel"].get(ch), "z_score": twin_res["z_scores_by_channel"].get(ch)}
                for ch in twin_res.get("z_scores_by_channel", {}).keys()
            ],
        }

    def _compute_mission_reliability(
        self,
        t_sec: float,
        canonical: Dict[str, Optional[float]],
        raw: Dict[str, Any],
        health_res: Dict[str, Any],
        diag_res: Dict[str, Any],
        ml_pred: Dict[str, Any],
        engine_profile: str,
    ) -> Dict[str, Any]:
        """Module 7: Translates Engine Health + Faults + Prognostics into provisional mission risk & endurance."""
        ff_lph = canonical.get("fuel_flow_lph")
        if ff_lph is not None and math.isfinite(ff_lph):
            dt = max(0.0, t_sec - (self.fuel_time_trace[-1] if self.fuel_time_trace else t_sec))
            self.total_fuel_consumed_l += (ff_lph / 3600.0) * dt
            self.fuel_flow_trace.append(ff_lph)
            self.fuel_time_trace.append(t_sec)

        # Fuel reserve estimation: use NGAFID fuel quantity sensors if available (FQtyL + FQtyR in gallons -> L)
        fql = raw.get("FQtyL")
        fqr = raw.get("FQtyR")
        if fql is not None and fqr is not None and (isinstance(fql, (int, float)) and math.isfinite(fql)):
            rem_fuel_l = float(fql + fqr) * 3.78541
            fuel_basis = "MEASURED_TANK_QTY_SENSORS"
        else:
            cap_l = 120.0
            rem_fuel_l = max(0.0, cap_l - self.total_fuel_consumed_l)
            fuel_basis = "INTEGRATED_FROM_FUEL_FLOW_AE330_120L_TANK"

        endurance_hours = (rem_fuel_l / max(1.0, ff_lph)) if ff_lph and ff_lph > 0.5 else None

        # Power margin (altitude & OAT conditioned)
        alt_m = canonical.get("altitude_m") or 0.0
        amb_t = canonical.get("ambient_temperature_c") or 15.0
        ehi_val = health_res.get("ehi")
        if ehi_val is None:
            return {
                "estimate_basis": "INSUFFICIENT_PISTON_INPUTS (Non-piston / Electric UAV airframe)",
                "risk_classification": "UNASSESSED_PROPULSION",
                "composite_risk_score": None,
                "provisional_failure_probability_pct": None,
                "mission_decision": "INSUFFICIENT_PROPULSION_DATA",
                "remaining_fuel_l": None,
                "total_fuel_consumed_l": 0.0,
                "fuel_basis": "NOT_APPLICABLE_ELECTRIC_AIRFRAME",
                "estimated_endurance_hours": None,
                "power_margin_kw": None,
                "required_power_kw": None,
                "relative_margin_percent": None,
                "available_power_kw": None,
                "contributors": [],
                "recommendation": "Electric UAV telemetry active (ALFA CarbonZ); piston mission reliability indices omitted.",
            }

        health_derating = max(0.0, (100.0 - ehi_val) * 0.004)
        pm = default_power_margin_calculator.calculate_margin(
            required_power_kw=72.0 if engine_profile == "GA_PISTON" else 85.0,
            altitude_m=float(alt_m),
            ambient_temp_c=float(amb_t),
            power_derating_fraction=health_derating,
        )

        # Separate Provisional Failure Probability from Engine Health Index
        crit_cnt = sum(1 for f in diag_res["active_faults"] if f["severity"] == "CRITICAL")
        warn_cnt = sum(1 for f in diag_res["active_faults"] if f["severity"] == "WARNING")
        anom_prob = ml_pred.get("anomaly_probability_pct", 0.0) / 100.0
        provisional_failure_prob_pct = round(min(95.0, 0.5 + crit_cnt * 18.5 + warn_cnt * 4.5 + anom_prob * 6.0), 2)

        risk_score = round(min(100.0, (100.0 - ehi_val) * 0.65 + crit_cnt * 20.0 + warn_cnt * 8.0), 1)
        risk_class = "HIGH" if risk_score >= 45.0 or crit_cnt > 0 else "MODERATE" if risk_score >= 20.0 or warn_cnt > 0 else "LOW"
        mission_decision = "RTB_RECOMMENDED" if risk_class == "HIGH" else "CONTINUE_WITH_MONITORING" if risk_class == "MODERATE" else "CONTINUE_MISSION"

        contributors = [
            {"name": f["fault_name"], "source": f["subsystem"], "severity": f["severity"], "contribution_pct": 25.0 if f["severity"] == "CRITICAL" else 12.0}
            for f in diag_res["active_faults"]
        ]
        if ehi_val < 90.0:
            contributors.append({
                "name": "Aggregate Engine Health Degradation",
                "source": "ENGINE_HEALTH",
                "severity": "WARNING" if ehi_val >= 70 else "CRITICAL",
                "contribution_pct": round(100.0 - ehi_val, 1),
            })

        return {
            "estimate_basis": "PROVISIONAL_MODEL_BASED_ESTIMATE (Requires fleet survival calibration)",
            "risk_classification": risk_class,
            "composite_risk_score": risk_score,
            "provisional_failure_probability_pct": provisional_failure_prob_pct,
            "mission_decision": mission_decision,
            "remaining_fuel_l": round(rem_fuel_l, 2),
            "total_fuel_consumed_l": round(self.total_fuel_consumed_l, 3),
            "fuel_basis": fuel_basis,
            "estimated_endurance_hours": round(endurance_hours, 2) if endurance_hours is not None else None,
            "power_margin_kw": round(pm.absolute_margin_kw, 2),
            "required_power_kw": round(pm.required_power_kw, 2),
            "relative_margin_percent": round(pm.relative_margin_percent, 1),
            "available_power_kw": round(pm.available_power_kw, 2),
            "contributors": contributors,
            "recommendation": (
                "Immediate precautionary return-to-base recommended due to critical active propulsion anomaly."
                if mission_decision == "RTB_RECOMMENDED"
                else "Continue mission under heightened sensor monitoring; verify fault evolution."
                if mission_decision == "CONTINUE_WITH_MONITORING"
                else "Propulsion margins nominal for continued mission execution."
            ),
        }

    def _process_observation(
        self,
        idx: int,
        t_sec: float,
        canonical: Dict[str, Optional[float]],
        raw: Dict[str, Any],
        step_label: Dict[str, Any],
        engine_profile: str,
        force_ml: bool = False,
    ) -> Dict[str, Any]:
        assert self.active_dataset is not None and self.active_flight_meta is not None

        # 1. Live Monitoring Channel Metrics
        live_channels = self._compute_channel_monitoring(t_sec, canonical, engine_profile)

        # 2. Digital Twin Observer & Residual Engine
        twin_res = self._compute_digital_twin(t_sec, canonical, raw, engine_profile)

        # 3. Initial ML / Predictive Context (run before EHI if inference stride hit)
        # We pass temporary current EHI or compute EHI first and ML trajectory right after
        # Compute preliminary health without ML, then update trajectory
        prelim_diag = self._compute_multi_layer_diagnosis(
            t_sec, canonical, live_channels, twin_res, {"ml_inference": self.last_ml_result, "anomaly_probability_pct": 0.0}, engine_profile, step_label
        )
        health_res = self._compute_engine_health(t_sec, canonical, twin_res, prelim_diag, engine_profile)
        ml_pred = self._compute_ml_and_predictive(t_sec, canonical, raw, twin_res, engine_profile, health_res["ehi"], force_ml)
        mission_res = self._compute_mission_reliability(t_sec, canonical, raw, health_res, prelim_diag, ml_pred, engine_profile)

        total_records = len(self.active_dataset.records)
        total_dur = float(self.active_dataset.timestamps_sec[-1]) if self.active_dataset.timestamps_sec else 0.0

        # Append point to rolling time-series history for synchronous Live Monitoring charts
        hist_entry = {
            "index": idx,
            "timestamp_sec": round(t_sec, 2),
            "ehi": health_res["ehi"],
            "operating_state": twin_res["operating_state"],
        }
        for cname, cinfo in live_channels.items():
            if cinfo["value"] is not None:
                hist_entry[cname] = cinfo["value"]
        self.rolling_history.append(hist_entry)
        self._pending_history_delta.append(hist_entry)
        if len(self._pending_history_delta) > 180:
            self._pending_history_delta = self._pending_history_delta[-180:]

        payload = {
            "flight_id": self.active_flight_id,
            "flight_meta": self.active_flight_meta,
            "source_banner": self.source_banner,
            "hardware_connected": self.hardware_connected,
            "stream_status": self.stream_status,
            "current_index": idx + 1,
            "total_records": total_records,
            "progress_pct": round(((idx + 1) / max(1, total_records)) * 100.0, 2),
            "current_timestamp_sec": round(t_sec, 2),
            "total_duration_sec": round(total_dur, 1),
            "speed_multiplier": self.speed_multiplier,
            "validation": self.active_dataset.validation.to_dict(),
            "live_channels": live_channels,
            "rolling_history": list(self.rolling_history),
            "digital_twin": twin_res,
            "engine_health": health_res,
            "fault_diagnosis": prelim_diag,
            "predictive_analysis": ml_pred,
            "mission_reliability": mission_res,
        }
        self.last_frame_payload = payload
        return payload

    # =========================================================================
    # QUERIES, HISTORICAL ARCHIVES & REPRODUCIBLE 15-SECTION REPORTS
    # =========================================================================
    def get_state_snapshot(self) -> Dict[str, Any]:
        if self.last_frame_payload:
            snap = dict(self.last_frame_payload)
            snap["stream_status"] = self.stream_status
            snap["speed_multiplier"] = self.speed_multiplier
            return snap
        return {
            "flight_id": self.active_flight_id,
            "flight_meta": self.active_flight_meta,
            "source_banner": self.source_banner,
            "hardware_connected": self.hardware_connected,
            "stream_status": self.stream_status,
            "current_index": 0,
            "total_records": len(self.active_dataset.records) if self.active_dataset else 0,
            "progress_pct": 0.0,
            "current_timestamp_sec": 0.0,
            "total_duration_sec": 0.0,
            "speed_multiplier": self.speed_multiplier,
            "live_channels": {},
            "rolling_history": [],
        }

    def get_historical_events(
        self,
        flight_id: Optional[str] = None,
        module: Optional[str] = None,
        severity: Optional[str] = None,
        event_type: Optional[str] = None,
        limit: int = 150,
    ) -> Dict[str, Any]:
        evts = self.audit_events
        if flight_id and flight_id != "ALL":
            evts = [e for e in evts if e["flight_id"] == flight_id]
        if module and module != "ALL":
            evts = [e for e in evts if e["module"] == module]
        if severity and severity != "ALL":
            evts = [e for e in evts if e["severity"] == severity]
        if event_type and event_type != "ALL":
            evts = [e for e in evts if e["event_type"] == event_type]

        # Include persisted archived flights summary
        archives = dict(self.flight_archives)
        if self.active_flight_id and self.last_frame_payload:
            archives[self.active_flight_id] = self.build_flight_report(self.active_flight_id)

        return {
            "count": len(evts[:limit]),
            "events": evts[:limit],
            "archived_flights": [
                {
                    "flight_id": fid,
                    "title": rep.get("flight_identification", {}).get("title", fid),
                    "ehi": rep.get("engine_health_index", {}).get("current_ehi"),
                    "fault_count": len(rep.get("fault_diagnosis_events", [])),
                    "risk": rep.get("mission_reliability_assessment", {}).get("risk_classification"),
                }
                for fid, rep in archives.items()
            ],
        }

    def build_flight_report(self, flight_id: Optional[str] = None) -> Dict[str, Any]:
        target_id = flight_id or self.active_flight_id
        if not target_id:
            return {"error": "No flight selected."}

        if target_id == self.active_flight_id and self.last_frame_payload:
            p = self.last_frame_payload
            meta = p["flight_meta"]
            sensor_stats = {
                k: {
                    "display_name": v["display_name"],
                    "unit": v["unit"],
                    "min": v["min"],
                    "max": v["max"],
                    "avg": v["avg"],
                    "validity": v["validity"],
                    "origin": v["data_origin"],
                }
                for k, v in p["live_channels"].items()
                if v["value"] is not None or v["data_origin"] == "UNAVAILABLE"
            }
            all_faults = list(self.fault_events.values())
            crit_times = [
                {"timestamp_sec": f["first_detected_t"], "event": f"{f['fault_name']} ({f['severity']})"}
                for f in all_faults
            ]
            ehi_vals = [x["ehi"] for x in self.ehi_history if x.get("ehi") is not None]
            if not ehi_vals and p["engine_health"].get("ehi") is not None:
                ehi_vals = [p["engine_health"]["ehi"]]
            return {
                "generated_at_utc": datetime.now(timezone.utc).isoformat(),
                "1_flight_identification": {
                    "flight_id": target_id,
                    "title": meta.get("title"),
                    "aircraft_or_engine": meta.get("engine_or_aircraft"),
                    "engine_profile": meta.get("engine_profile"),
                    "flight_date": meta.get("flight_date"),
                },
                "2_dataset_provenance": {
                    "category": meta.get("category_label"),
                    "dataset_source": meta.get("dataset_source"),
                    "maintenance_label": meta.get("maintenance_label"),
                    "validation_status": meta.get("validation_status"),
                    "replay_mode_notice": p["source_banner"],
                },
                "3_flight_duration": {
                    "processed_duration_sec": p["current_timestamp_sec"],
                    "total_dataset_duration_sec": p["total_duration_sec"],
                    "frames_processed": f"{p['current_index']} / {p['total_records']}",
                },
                "4_engine_telemetry_summary": {
                    "operating_state": p["digital_twin"].get("operating_state"),
                    "available_channel_count": len(meta.get("available_channels", [])),
                    "unavailable_channel_count": len(meta.get("unavailable_channels", [])),
                },
                "5_sensor_statistics": sensor_stats,
                "6_engine_health_index": p["engine_health"],
                "7_health_progression": {
                    "min_ehi": round(min(ehi_vals), 2) if ehi_vals else None,
                    "max_ehi": round(max(ehi_vals), 2) if ehi_vals else None,
                    "latest_ehi": round(ehi_vals[-1], 2) if ehi_vals else None,
                    "samples_recorded": len(self.ehi_history),
                    "trajectory": self.ehi_history[-30:],
                },
                "8_digital_twin_comparisons": {
                    "model_validity": p["digital_twin"].get("model_validity"),
                    "validity_reason": p["digital_twin"].get("validity_reason"),
                    "validation_metrics": p["digital_twin"].get("validation_metrics"),
                    "comparisons": p["digital_twin"].get("comparisons"),
                },
                "9_fault_diagnosis_events": all_faults,
                "10_predictive_analysis": p["predictive_analysis"],
                "11_mission_reliability_assessment": p["mission_reliability"],
                "12_critical_timestamps": crit_times,
                "13_engineering_observations": [
                    meta.get("maintenance_notes", ""),
                    p["digital_twin"].get("validity_reason", ""),
                ],
                "14_data_quality_limitations": {
                    "validation": p["validation"],
                    "limitations": meta.get("limitations"),
                },
                "15_recommendations": [p["mission_reliability"].get("recommendation")] + [
                    f["recommended_action"] for f in all_faults
                ],
                # Aliases for quick UI indexing
                "flight_identification": {"flight_id": target_id, "title": meta.get("title")},
                "engine_health_index": {"current_ehi": p["engine_health"]["ehi"]},
                "fault_diagnosis_events": all_faults,
                "mission_reliability_assessment": p["mission_reliability"],
            }

        # Check archived flights
        if target_id in self.flight_archives:
            return self.flight_archives[target_id]
        try:
            with sqlite3.connect(self.db_path) as conn:
                row = conn.execute("SELECT summary_json FROM flight_session_archives WHERE flight_id = ?", (target_id,)).fetchone()
                if row:
                    return json.loads(row[0])
        except Exception:
            pass
        return {"error": f"No processed report found for flight {target_id}; select and stream the flight first."}

    # =========================================================================
    # WEBSOCKET SUBSCRIBER BROADCASTING
    # =========================================================================
    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=5)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subscribers.discard(q)

    async def _broadcast_state(self, incremental: bool = False) -> None:
        if not self._subscribers:
            self._pending_history_delta.clear()
            return
        if (
            incremental
            and self.last_frame_payload
            and self._last_broadcast_flight_id == self.active_flight_id
            and self.stream_status != "COMPLETED"
        ):
            # Delta WebSocket tick: omit static 14.6KB flight_meta & full 97KB rolling_history
            snap = {
                k: v
                for k, v in self.last_frame_payload.items()
                if k not in ("flight_meta", "validation", "rolling_history")
            }
            snap["stream_status"] = self.stream_status
            snap["speed_multiplier"] = self.speed_multiplier
            snap["rolling_history_delta"] = list(self._pending_history_delta)
            self._pending_history_delta.clear()
        else:
            snap = self.get_state_snapshot()
            self._last_broadcast_flight_id = self.active_flight_id
            self._pending_history_delta.clear()
        dead = []
        for q in list(self._subscribers):
            try:
                if q.full():
                    q.get_nowait()
                q.put_nowait(snap)
            except Exception:
                dead.append(q)
        for q in dead:
            self._subscribers.discard(q)

    async def shutdown(self) -> None:
        """Cancels background playback loop and unblocks waiting WebSocket subscribers cleanly."""
        self._cancel_playback_task()
        if self.stream_status == "PLAYING":
            self.stream_status = "PAUSED"
        for q in list(self._subscribers):
            try:
                if q.full():
                    q.get_nowait()
                q.put_nowait(None)
            except Exception:
                pass
        self._subscribers.clear()
        with self._db_lock:
            if self._db_conn is not None:
                try:
                    self._db_conn.close()
                except Exception:
                    pass
                self._db_conn = None


default_flight_orchestrator = FlightStreamOrchestrator()
