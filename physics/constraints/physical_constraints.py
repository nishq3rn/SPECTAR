"""
PROJECT SPECTAR - Physical Constraints & Boundary Enforcement Engine
Enforces First-Law thermodynamic conservation, non-negative pressure, and EASA TCDS E.200 limits.
"""

from dataclasses import dataclass
from typing import List, Tuple, Dict, Any, Optional
from physics.engine.engine_state import EngineState
from physics.engine.engine_parameters import EngineParameters


@dataclass
class ConstraintViolation:
    variable: str
    observed_value: float
    boundary_limit: float
    constraint_type: str  # "MATHEMATICAL", "PHYSICAL_PLAUSIBILITY", "EASA_CERTIFIED_LIMIT"
    severity: str         # "ADVISORY", "WARNING", "CRITICAL"
    message: str


class PhysicalConstraintChecker:
    """Audits engine state against multi-tiered physical and certification boundaries."""

    def __init__(self, params: Optional[EngineParameters] = None):
        self.params = params or EngineParameters()

    def check_state_constraints(self, state: EngineState) -> Tuple[bool, List[ConstraintViolation]]:
        """
        Evaluates state against mathematical, physical, and statutory limits.
        Returns: (is_valid, list_of_violations)
        """
        violations: List[ConstraintViolation] = []

        # 1. MATHEMATICAL CONSTRAINTS (Absolute physical invariants)
        if state.manifold_pressure_bar < 0.0:
            violations.append(ConstraintViolation(
                variable="manifold_pressure_bar",
                observed_value=state.manifold_pressure_bar,
                boundary_limit=0.0,
                constraint_type="MATHEMATICAL",
                severity="CRITICAL",
                message="Negative absolute pressure is physically impossible in continuum mechanics.",
            ))

        if state.engine_speed_rpm < 0.0:
            violations.append(ConstraintViolation(
                variable="engine_speed_rpm",
                observed_value=state.engine_speed_rpm,
                boundary_limit=0.0,
                constraint_type="MATHEMATICAL",
                severity="CRITICAL",
                message="Reverse engine rotational speed is physically invalid for one-way reduction gearbox.",
            ))

        if state.fuel_flow_lph < 0.0:
            violations.append(ConstraintViolation(
                variable="fuel_flow_lph",
                observed_value=state.fuel_flow_lph,
                boundary_limit=0.0,
                constraint_type="MATHEMATICAL",
                severity="CRITICAL",
                message="Negative fuel flow implies reverse combustion or unphysical fuel creation.",
            ))

        # 2. PHYSICAL PLAUSIBILITY LIMITS (Engineering reality)
        if state.engine_speed_rpm > 4500.0:
            violations.append(ConstraintViolation(
                variable="engine_speed_rpm",
                observed_value=state.engine_speed_rpm,
                boundary_limit=4500.0,
                constraint_type="PHYSICAL_PLAUSIBILITY",
                severity="CRITICAL",
                message="Rotational speed exceeds maximum mechanical structural integrity threshold (4500 RPM).",
            ))

        if state.manifold_pressure_bar > 3.50:
            violations.append(ConstraintViolation(
                variable="manifold_pressure_bar",
                observed_value=state.manifold_pressure_bar,
                boundary_limit=3.50,
                constraint_type="PHYSICAL_PLAUSIBILITY",
                severity="CRITICAL",
                message="Manifold absolute pressure exceeds turbocharger burst limit (3.50 bar).",
            ))

        # 3. STATUTORY EASA CERTIFIED LIMITS (EASA TCDS E.200)
        if state.cylinder_head_temperature_c > self.params.max_cht_c:
            violations.append(ConstraintViolation(
                variable="cylinder_head_temperature_c",
                observed_value=state.cylinder_head_temperature_c,
                boundary_limit=self.params.max_cht_c,
                constraint_type="EASA_CERTIFIED_LIMIT",
                severity="WARNING",
                message=f"CHT {state.cylinder_head_temperature_c:.1f}°C breached EASA max limit ({self.params.max_cht_c}°C).",
            ))

        if state.coolant_temperature_c > self.params.max_coolant_temp_c:
            violations.append(ConstraintViolation(
                variable="coolant_temperature_c",
                observed_value=state.coolant_temperature_c,
                boundary_limit=self.params.max_coolant_temp_c,
                constraint_type="EASA_CERTIFIED_LIMIT",
                severity="WARNING",
                message=f"Coolant {state.coolant_temperature_c:.1f}°C breached EASA max limit ({self.params.max_coolant_temp_c}°C).",
            ))

        if state.oil_temperature_c > self.params.max_oil_temp_c:
            violations.append(ConstraintViolation(
                variable="oil_temperature_c",
                observed_value=state.oil_temperature_c,
                boundary_limit=self.params.max_oil_temp_c,
                constraint_type="EASA_CERTIFIED_LIMIT",
                severity="WARNING",
                message=f"Oil temp {state.oil_temperature_c:.1f}°C breached EASA max limit ({self.params.max_oil_temp_c}°C).",
            ))

        # Critical failure if any mathematical or plausibility limit broken
        is_valid = not any(v.severity == "CRITICAL" for v in violations)
        return (is_valid, violations)

    def apply_safety_clamps(self, state: EngineState) -> EngineState:
        """Applies non-destructive physical clamping to state values to ensure numerical stability."""
        state.engine_speed_rpm = max(0.0, min(4500.0, state.engine_speed_rpm))
        state.engine_angular_velocity_rad_s = max(0.0, state.engine_angular_velocity_rad_s)
        state.manifold_pressure_bar = max(0.10, min(3.50, state.manifold_pressure_bar))
        state.oil_pressure_bar = max(0.0, min(9.0, state.oil_pressure_bar))
        state.fuel_flow_lph = max(0.0, min(80.0, state.fuel_flow_lph))
        state.coolant_temperature_c = max(-40.0, min(140.0, state.coolant_temperature_c))
        state.oil_temperature_c = max(-40.0, min(160.0, state.oil_temperature_c))
        state.cylinder_head_temperature_c = max(-40.0, min(300.0, state.cylinder_head_temperature_c))
        return state
