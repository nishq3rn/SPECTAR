"""
PROJECT SPECTAR - Engine Configuration Loader
Loads certified reference engine specifications from YAML configuration.
"""

import os
from pathlib import Path
from typing import Dict, Any, Optional
import yaml


class EngineConfiguration:
    """Manages loading and validation of certified aero-piston parameters."""

    DEFAULT_CONFIG_PATH = "configs/reference_engine.yaml"
    FALLBACK_CONFIG_PATH = "data/config/reference_engine.yaml"

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = self._resolve_config_path(config_path)
        self.raw_config: Dict[str, Any] = self._load_config()
        self._validate_config()

    def _resolve_config_path(self, config_path: Optional[str]) -> str:
        if config_path and os.path.exists(config_path):
            return config_path
        if os.path.exists(self.DEFAULT_CONFIG_PATH):
            return self.DEFAULT_CONFIG_PATH
        if os.path.exists(self.FALLBACK_CONFIG_PATH):
            return self.FALLBACK_CONFIG_PATH
        # Search relative to current working directory
        root = Path(__file__).resolve().parent.parent.parent
        p1 = root / self.DEFAULT_CONFIG_PATH
        if p1.exists():
            return str(p1)
        p2 = root / self.FALLBACK_CONFIG_PATH
        if p2.exists():
            return str(p2)
        raise FileNotFoundError(f"Reference engine config not found at: {config_path or self.DEFAULT_CONFIG_PATH}")

    def _load_config(self) -> Dict[str, Any]:
        with open(self.config_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        if not isinstance(data, dict):
            raise ValueError(f"Invalid YAML format in {self.config_path}")
        return data

    def _validate_config(self) -> None:
        required_sections = [
            "engine_metadata",
            "geometry",
            "ratings_and_speeds",
            "inertia",
            "fuel_specifications",
            "operational_limits",
            "thermal_capacitances_and_conductances",
        ]
        for sec in required_sections:
            if sec not in self.raw_config:
                raise KeyError(f"Missing mandatory configuration section '{sec}' in {self.config_path}")

    @property
    def metadata(self) -> Dict[str, Any]:
        return self.raw_config.get("engine_metadata", {})

    @property
    def geometry(self) -> Dict[str, Any]:
        return self.raw_config.get("geometry", {})

    @property
    def ratings(self) -> Dict[str, Any]:
        return self.raw_config.get("ratings_and_speeds", {})

    @property
    def inertia(self) -> Dict[str, Any]:
        return self.raw_config.get("inertia", {})

    @property
    def fuel(self) -> Dict[str, Any]:
        return self.raw_config.get("fuel_specifications", {})

    @property
    def limits(self) -> Dict[str, Any]:
        return self.raw_config.get("operational_limits", {})

    @property
    def thermal(self) -> Dict[str, Any]:
        return self.raw_config.get("thermal_capacitances_and_conductances", {})
