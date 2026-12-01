"""
PROJECT SPECTAR — Dynamic Technical Configuration Manager (Stage 8)
Maintains certified manufacturer limits (EASA TCDS E.200) vs project experimental limits,
sensor thresholds, MVEM constants, model selection, and audit configuration history.
"""

import json
import sqlite3
import time
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, List, Optional
import yaml

ROOT_DIR = Path(__file__).resolve().parent.parent
MAPPING_YAML = ROOT_DIR / "configs" / "sensor_mapping.yaml"
REF_ENGINE_YAML = ROOT_DIR / "configs" / "reference_engine.yaml"
RUNTIME_CONFIG_FILE = ROOT_DIR / "data" / "config" / "runtime_settings.json"
DEFAULT_DB_PATH = ROOT_DIR / "data" / "spectar.db"


class RuntimeConfigManager:
    """Manages technical configurations, threshold propagation, and change audit trail."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self._ensure_tables()
        self.config: Dict[str, Any] = self._build_default_config()
        self._load_persisted_overrides()

    def _ensure_tables(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS configuration_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    actor TEXT NOT NULL,
                    section TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    previous_json TEXT NOT NULL,
                    updated_json TEXT NOT NULL
                );
                """
            )

    def _build_default_config(self) -> Dict[str, Any]:
        ref_engine = {}
        if REF_ENGINE_YAML.exists():
            with open(REF_ENGINE_YAML, "r", encoding="utf-8") as f:
                ref_engine = yaml.safe_load(f) or {}

        mapping_data = {}
        if MAPPING_YAML.exists():
            with open(MAPPING_YAML, "r", encoding="utf-8") as f:
                mapping_data = yaml.safe_load(f) or {}

        thresholds: Dict[str, Dict[str, Any]] = {}
        for cname, cdef in mapping_data.get("canonical_parameters", {}).items():
            if "bounds" in cdef:
                thresholds[cname] = cdef["bounds"]

        return {
            "active_engine_profile": "AUTO_FROM_FLIGHT",
            "sampling": {
                "default_replay_speed": 1.0,
                "ml_inference_stride_steps": 3,
                "predictive_horizon_minutes": 30,
                "persistence_window_steps": 3,
            },
            "models": {
                "anomaly_model_id": "SPECTAR_ANOMALY_ISOLATION_FOREST_V1.0",
                "fault_classifier_id": "SPECTAR_FAULT_RANDOM_FOREST_V1.0",
                "enable_ml_inference": True,
            },
            "mvem_parameters": {
                "ae330_reference": ref_engine.get("ratings_and_speeds", {}),
                "ae330_limits": ref_engine.get("operational_limits", {}),
                "fuel_lhv_mj_kg": ref_engine.get("fuel_specifications", {}).get("lower_heating_value_mj_kg", 43.1),
                "gearbox_ratio": ref_engine.get("ratings_and_speeds", {}).get("gearbox_reduction_ratio", 1.69),
                "nominal_displacement_cc": ref_engine.get("geometry", {}).get("displacement_cc", 1991.0),
            },
            "thresholds": thresholds,
            "manufacturer_specs": [
                {
                    "parameter": "Takeoff Power (5 min max)",
                    "limit": "132 kW (177 hp) @ 3880 RPM",
                    "classification": "MANUFACTURER_TCDS",
                    "source": "EASA TCDS E.200 Issue 12 §3",
                },
                {
                    "parameter": "Max Continuous Power (MCP)",
                    "limit": "126 kW (169 hp) @ 3880 RPM",
                    "classification": "MANUFACTURER_TCDS",
                    "source": "EASA TCDS E.200 Issue 12 §3",
                },
                {
                    "parameter": "Max Overspeed Limit",
                    "limit": "4100 RPM (max 20 sec)",
                    "classification": "MANUFACTURER_TCDS",
                    "source": "EASA TCDS E.200 Issue 12 §3",
                },
                {
                    "parameter": "Liquid Coolant Temp Limit",
                    "limit": "80 – 98 °C nominal (Max 105 °C)",
                    "classification": "MANUFACTURER_TCDS",
                    "source": "EASA TCDS E.200 Issue 12 §4",
                },
                {
                    "parameter": "Engine Oil Temp Limit (AE330)",
                    "limit": "-30 to 140 °C (Min 50 °C takeoff)",
                    "classification": "MANUFACTURER_TCDS",
                    "source": "EASA TCDS E.200 Issue 12 §4",
                },
                {
                    "parameter": "Engine Oil Pressure (AE330)",
                    "limit": "0.9 bar min idle | 2.5 – 6.0 bar norm | 6.5 max",
                    "classification": "MANUFACTURER_TCDS",
                    "source": "EASA TCDS E.200 Issue 12 §4",
                },
                {
                    "parameter": "Cylinder Head Temp Advisory / Critical (AE330)",
                    "limit": "180 °C warn / 250 °C max",
                    "classification": "PROJECT_EXPERIMENTAL_DERIVED",
                    "source": "SPECTAR Thermodynamic Limit Mapping (not in AE330 TCDS scalar spec)",
                },
                {
                    "parameter": "GA Air-Cooled Piston Reference (NGAFID)",
                    "limit": "RPM <= 2700 warn / 2850 crit | CHT <= 215 °C warn / 245 °C crit",
                    "classification": "GENERAL_AVIATION_REFERENCE",
                    "source": "Lycoming IO-360 / NGAFID Operational Reference (used strictly on Category A GA flights)",
                },
            ],
        }

    def _load_persisted_overrides(self) -> None:
        if RUNTIME_CONFIG_FILE.exists():
            try:
                with open(RUNTIME_CONFIG_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                for key in ("sampling", "models", "thresholds", "active_engine_profile"):
                    if key in saved:
                        if isinstance(self.config.get(key), dict) and isinstance(saved[key], dict):
                            self.config[key].update(saved[key])
                        else:
                            self.config[key] = saved[key]
            except Exception:
                pass

    def get_config(self) -> Dict[str, Any]:
        return deepcopy(self.config)

    def get_bounds(self, channel: str, engine_profile: str) -> Dict[str, Any]:
        ch_bounds = self.config.get("thresholds", {}).get(channel, {})
        return ch_bounds.get(engine_profile, ch_bounds.get("AE330", {}))

    def update_config(self, updates: Dict[str, Any], actor: str = "GCS_OPERATOR", summary: str = "Updated settings") -> Dict[str, Any]:
        prev = deepcopy(self.config)
        section_names = []
        for k, v in updates.items():
            if k in ("sampling", "models", "thresholds", "active_engine_profile", "mvem_parameters"):
                section_names.append(k)
                if isinstance(self.config.get(k), dict) and isinstance(v, dict):
                    # Deep merge one level for thresholds
                    if k == "thresholds":
                        for ch_name, prof_dict in v.items():
                            self.config["thresholds"].setdefault(ch_name, {}).update(prof_dict)
                    else:
                        self.config[k].update(v)
                else:
                    self.config[k] = v

        RUNTIME_CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(RUNTIME_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self.config, f, indent=2)

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO configuration_history (timestamp, actor, section, summary, previous_json, updated_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    time.time(),
                    actor,
                    ",".join(section_names) or "general",
                    summary,
                    json.dumps(prev.get("thresholds", {})),
                    json.dumps(self.config.get("thresholds", {})),
                ),
            )
        return self.get_config()

    def get_history(self, limit: int = 30) -> List[Dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT id, timestamp, actor, section, summary FROM configuration_history ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]


default_config_manager = RuntimeConfigManager()
