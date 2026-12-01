"""
PROJECT SPECTAR - Mission Profile Model
Represents a structured, versioned flight mission configuration with segments,
aircraft proxies, and fuel capacity constraints.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import time
import yaml
from pathlib import Path

from .mission_segment import SegmentRequirements


@dataclass
class MissionProfile:
    """Complete flight mission configuration."""
    mission_id: str
    name: str
    platform_id: str
    engine_config_id: str
    version: str
    segments: List[SegmentRequirements]
    fuel_capacity_l: Optional[float] = None
    fuel_type: str = "Jet A-1"
    cruise_speed_kmh: Optional[float] = None
    provenance: str = "SPECTAR_ENGINEERING_CONFIG"
    timestamp: float = field(default_factory=time.time)
    validation_state: str = "CONFIGURED"

    @property
    def total_planned_duration_s(self) -> float:
        return sum(s.expected_duration_s for s in self.segments)

    @property
    def total_planned_fuel_l(self) -> float:
        # Estimated fuel = sum(fuel_rate_lph * duration_hours)
        return sum(s.expected_fuel_rate_lph * (s.expected_duration_s / 3600.0) for s in self.segments)

    def get_segment(self, segment_id: str) -> Optional[SegmentRequirements]:
        for s in self.segments:
            if s.segment_id == segment_id:
                return s
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "mission_id": self.mission_id,
            "name": self.name,
            "platform_id": self.platform_id,
            "engine_config_id": self.engine_config_id,
            "version": self.version,
            "fuel_capacity_l": self.fuel_capacity_l,
            "fuel_type": self.fuel_type,
            "cruise_speed_kmh": self.cruise_speed_kmh,
            "total_planned_duration_s": self.total_planned_duration_s,
            "total_planned_fuel_l": round(self.total_planned_fuel_l, 2),
            "segments": [s.to_dict() for s in self.segments],
            "provenance": self.provenance,
            "timestamp": self.timestamp,
            "validation_state": self.validation_state,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MissionProfile":
        raw_segs = data.get("segments", [])
        segs = [SegmentRequirements.from_dict(s) for s in raw_segs]
        return cls(
            mission_id=data.get("mission_id", "MISSION_CUSTOM"),
            name=data.get("name", "Custom Mission"),
            platform_id=data.get("platform_id", "UNKNOWN_PLATFORM"),
            engine_config_id=data.get("engine_config_id", "CONFIG_AE330_BASELINE"),
            version=data.get("version", "1.0.0"),
            segments=segs,
            fuel_capacity_l=data.get("fuel_capacity_l"),
            fuel_type=data.get("fuel_type", "Jet A-1"),
            cruise_speed_kmh=data.get("cruise_speed_kmh"),
            provenance=data.get("provenance", "USER_CONFIGURED"),
            timestamp=data.get("timestamp", time.time()),
            validation_state=data.get("validation_state", "CONFIGURED"),
        )

    @classmethod
    def load_from_yaml(cls, path: str) -> "MissionProfile":
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Mission profile not found at {path}")
        with open(p, "r") as f:
            data = yaml.safe_load(f)
        return cls.from_dict(data)
