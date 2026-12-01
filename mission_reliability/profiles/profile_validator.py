"""
PROJECT SPECTAR - Mission Profile Validator
Verifies structural completeness, non-negative durations, certified engine limits,
and fuel capacity margins for mission profiles.
"""

from typing import List, Tuple, Dict, Any, Optional
from dataclasses import dataclass, field
from .mission_profile import MissionProfile
from .mission_segment import MissionSegmentType, SegmentRequirements


@dataclass
class ValidationResult:
    is_valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class ProfileValidator:
    """Validates flight mission profiles against physical and operational rules."""

    def __init__(self, max_takeoff_power_kw: float = 132.0, max_continuous_power_kw: float = 126.0):
        self.max_takeoff_power_kw = max_takeoff_power_kw
        self.max_continuous_power_kw = max_continuous_power_kw

    def validate_profile(self, profile: MissionProfile) -> ValidationResult:
        errors = []
        warnings = []

        # 1. Segment Existence
        if not profile.segments:
            errors.append("Mission profile contains zero segments.")
            return ValidationResult(is_valid=False, errors=errors, warnings=warnings)

        # 2. Segment Checks
        for s in profile.segments:
            if s.expected_duration_s <= 0.0:
                errors.append(f"Segment '{s.name}' ({s.segment_id}) has invalid duration <= 0.0s.")

            if s.expected_engine_speed_rpm < 0.0 or s.expected_engine_speed_rpm > 4200.0:
                errors.append(f"Segment '{s.name}' has out-of-limits engine speed: {s.expected_engine_speed_rpm} RPM.")

            # Power and duration limit checks
            if s.segment_type == MissionSegmentType.TAKEOFF:
                if s.expected_power_kw > self.max_takeoff_power_kw + 0.1:
                    errors.append(
                        f"Takeoff power requirement {s.expected_power_kw} kW exceeds certified limit "
                        f"({self.max_takeoff_power_kw} kW)."
                    )
                if s.expected_duration_s > 300.0:
                    errors.append(
                        f"Takeoff segment duration {s.expected_duration_s}s exceeds certified 5-minute (300s) limit."
                    )
            else:
                if s.expected_power_kw > self.max_continuous_power_kw + 0.1:
                    errors.append(
                        f"Continuous segment '{s.name}' requests {s.expected_power_kw} kW exceeding max continuous rating "
                        f"({self.max_continuous_power_kw} kW)."
                    )

        # 3. Fuel Capacity Consistency (if specified)
        if profile.fuel_capacity_l is not None:
            if profile.fuel_capacity_l <= 0.0:
                errors.append(f"Configured fuel capacity ({profile.fuel_capacity_l} L) must be positive.")
            elif profile.total_planned_fuel_l > profile.fuel_capacity_l:
                errors.append(
                    f"Planned fuel burn ({profile.total_planned_fuel_l:.1f} L) exceeds tank capacity "
                    f"({profile.fuel_capacity_l:.1f} L)."
                )
        else:
            warnings.append("Aircraft fuel tank capacity not configured; endurance cannot be calculated.")

        if profile.cruise_speed_kmh is None:
            warnings.append("Aircraft cruise airspeed not configured.")

        is_valid = len(errors) == 0
        return ValidationResult(is_valid=is_valid, errors=errors, warnings=warnings)

    def validate_dict(self, data: Dict[str, Any]) -> ValidationResult:
        try:
            profile = MissionProfile.from_dict(data)
            return self.validate_profile(profile)
        except Exception as e:
            return ValidationResult(is_valid=False, errors=[f"Failed to parse profile: {e}"])

    def validate(self, profile: MissionProfile) -> Tuple[bool, List[str]]:
        """Legacy helper returning (is_valid, errors)."""
        res = self.validate_profile(profile)
        return res.is_valid, res.errors


default_profile_validator = ProfileValidator()
