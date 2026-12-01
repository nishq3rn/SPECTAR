"""
PROJECT SPECTAR - Mission Segment Model
Data representations for individual operational segments of a UAV flight profile.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import uuid


class MissionSegmentType(str, Enum):
    GROUND_PREPARATION = "GROUND_PREPARATION"
    ENGINE_START = "ENGINE_START"
    STARTUP_TAXI = "GROUND_PREPARATION"
    TAKEOFF = "TAKEOFF"
    CLIMB = "CLIMB"
    CRUISE = "CRUISE"
    INGRESS_CRUISE = "CRUISE"
    EGRESS_CRUISE = "CRUISE"
    LOITER = "LOITER"
    LOITER_OBSERVATION = "LOITER"
    DESCENT = "DESCENT"
    LANDING = "LANDING"
    APPROACH_LANDING = "LANDING"
    POST_FLIGHT = "POST_FLIGHT"
    POST_FLIGHT_COOLDOWN = "POST_FLIGHT"


class SegmentRequirements:
    """Operating conditions, power demands, and sensor requirements for a mission segment."""

    def __init__(
        self,
        segment_id: Optional[str] = None,
        name: Optional[str] = None,
        segment_type: MissionSegmentType = MissionSegmentType.CRUISE,
        expected_duration_s: Optional[float] = None,
        expected_engine_speed_rpm: float = 2100.0,
        expected_power_kw: Optional[float] = None,
        expected_fuel_rate_lph: Optional[float] = None,
        target_altitude_m: float = 0.0,
        ambient_temperature_c: float = 15.0,
        critical_sensors: Optional[List[str]] = None,
        max_allowable_residuals: Optional[Dict[str, float]] = None,
        notes: str = "",
        # Common alternative parameter names for convenience
        required_power_kw: Optional[float] = None,
        maximum_duration_s: Optional[float] = None,
        altitude_m: Optional[float] = None,
        criticality: str = "MEDIUM",
        **kwargs,
    ):
        p_kw = expected_power_kw if expected_power_kw is not None else (required_power_kw if required_power_kw is not None else 80.0)
        dur_s = expected_duration_s if expected_duration_s is not None else (maximum_duration_s if maximum_duration_s is not None else 1800.0)
        alt_m = target_altitude_m if target_altitude_m != 0.0 else (altitude_m if altitude_m is not None else 0.0)
        
        # Estimate fuel rate if not specified (AE330 typical ~ 0.25 L/kWh approx)
        if expected_fuel_rate_lph is None:
            fuel_rate = max(5.0, p_kw * 0.28)
        else:
            fuel_rate = expected_fuel_rate_lph

        st = segment_type
        if isinstance(st, str):
            try:
                st = MissionSegmentType[st] if hasattr(MissionSegmentType, st) else MissionSegmentType(st)
            except (ValueError, KeyError):
                st = MissionSegmentType.CRUISE

        self.segment_id = segment_id or f"SEG_{uuid.uuid4().hex[:6].upper()}"
        self.name = name or f"{st.value} Segment"
        self.segment_type = st
        self.expected_duration_s = float(dur_s)
        self.expected_engine_speed_rpm = float(expected_engine_speed_rpm)
        self.expected_power_kw = float(p_kw)
        self.expected_fuel_rate_lph = float(fuel_rate)
        self.target_altitude_m = float(alt_m)
        self.ambient_temperature_c = float(ambient_temperature_c)
        self.critical_sensors = critical_sensors or []
        self.max_allowable_residuals = max_allowable_residuals or {}
        self.notes = notes
        self.criticality = criticality

    @property
    def required_power_kw(self) -> float:
        return self.expected_power_kw

    @property
    def maximum_duration_s(self) -> float:
        return self.expected_duration_s

    @property
    def altitude_m(self) -> float:
        return self.target_altitude_m

    def to_dict(self) -> Dict[str, Any]:
        return {
            "segment_id": self.segment_id,
            "name": self.name,
            "segment_type": self.segment_type.value,
            "expected_duration_s": self.expected_duration_s,
            "expected_engine_speed_rpm": self.expected_engine_speed_rpm,
            "expected_power_kw": self.expected_power_kw,
            "expected_fuel_rate_lph": self.expected_fuel_rate_lph,
            "target_altitude_m": self.target_altitude_m,
            "ambient_temperature_c": self.ambient_temperature_c,
            "critical_sensors": self.critical_sensors,
            "max_allowable_residuals": self.max_allowable_residuals,
            "notes": self.notes,
            "criticality": self.criticality,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SegmentRequirements":
        st_val = data.get("segment_type", "CRUISE")
        try:
            st = MissionSegmentType(st_val)
        except ValueError:
            st = MissionSegmentType.CRUISE

        return cls(
            segment_id=data.get("segment_id"),
            name=data.get("name"),
            segment_type=st,
            expected_duration_s=data.get("expected_duration_s", data.get("maximum_duration_s")),
            expected_engine_speed_rpm=float(data.get("expected_engine_speed_rpm", 2100.0)),
            expected_power_kw=data.get("expected_power_kw", data.get("required_power_kw")),
            expected_fuel_rate_lph=data.get("expected_fuel_rate_lph"),
            target_altitude_m=float(data.get("target_altitude_m", data.get("altitude_m", 0.0))),
            ambient_temperature_c=float(data.get("ambient_temperature_c", 15.0)),
            critical_sensors=data.get("critical_sensors", []),
            max_allowable_residuals=data.get("max_allowable_residuals", {}),
            notes=data.get("notes", ""),
            criticality=data.get("criticality", "MEDIUM"),
        )
