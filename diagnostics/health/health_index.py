"""
PROJECT SPECTAR - Engine Health Index (EHI) Calculator
Synthesizes physics observer residuals, active fault hypotheses, and sensor telemetry
into structured subsystem health metrics and global composite EHI.
"""

from typing import Dict, List, Set, Tuple, Optional
from .health_state import EngineHealthState, SubsystemHealthScore
from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis, HypothesisState
from diagnostics.taxonomy.fault_registry import SubsystemType


class HealthIndexCalculator:
    """Calculates multi-dimensional subsystem scores and global Engine Health Index."""

    def __init__(self):
        # Subsystem weights summing to 1.0
        self.subsystem_weights: Dict[str, float] = {
            "LUBRICATION": 0.30,
            "COOLING": 0.25,
            "FUEL": 0.20,
            "INDUCTION": 0.10,
            "MECHANICAL": 0.10,
            "INSTRUMENTATION": 0.05,
        }

    def compute_subsystem_scores(
        self,
        active_hypotheses: List[FaultHypothesis],
        residuals: Dict[str, float],
        z_scores: Dict[str, float],
        degraded_sensors: Set[str],
    ) -> Dict[str, SubsystemHealthScore]:
        """Calculates 0-100 score for each engine subsystem."""
        scores: Dict[str, float] = {sub: 100.0 for sub in self.subsystem_weights}
        degrading_factors: Dict[str, List[str]] = {sub: [] for sub in self.subsystem_weights}

        # 1. Penalize for active fault hypotheses
        for hyp in active_hypotheses:
            sub = hyp.subsystem.value
            if sub not in scores:
                sub = "MECHANICAL"

            # Severity multiplier
            sev_multiplier = {
                "INFO": 2.0,
                "ADVISORY": 5.0,
                "CAUTION": 12.0,
                "WARNING": 25.0,
                "CRITICAL": 45.0,
                "EMERGENCY": 60.0,
            }.get(hyp.severity.value, 15.0)

            # State multiplier
            state_multiplier = {
                HypothesisState.SUSPECTED: 0.50,
                HypothesisState.EVALUATING: 0.85,
                HypothesisState.CONFIRMED_BY_EVIDENCE: 1.00,
                HypothesisState.CONFIRMED_BY_GROUND_TRUTH: 1.00,
                HypothesisState.DISMISSED: 0.0,
            }.get(hyp.state, 0.50)

            penalty = sev_multiplier * state_multiplier * hyp.confidence
            scores[sub] = max(0.0, scores[sub] - penalty)
            degrading_factors[sub].append(
                f"{hyp.fault_name} ({hyp.state.value}, conf: {hyp.confidence:.1%}, -{penalty:.1f} pts)"
            )

        # 2. Penalize for normalized z-score residuals
        z_subsystem_map = {
            "coolant_temperature_c": "COOLING",
            "cylinder_head_temperature_c": "COOLING",
            "oil_temperature_c": "LUBRICATION",
            "oil_pressure_bar": "LUBRICATION",
            "manifold_pressure_bar": "INDUCTION",
            "fuel_flow_lph": "FUEL",
            "engine_speed_rpm": "MECHANICAL",
            "indicated_torque_nm": "MECHANICAL",
        }
        for var, z in z_scores.items():
            abs_z = abs(z)
            if abs_z > 2.0:
                sub = z_subsystem_map.get(var, "MECHANICAL")
                excess_z = abs_z - 2.0
                z_pen = min(25.0, excess_z * 3.5)
                scores[sub] = max(0.0, scores[sub] - z_pen)
                degrading_factors[sub].append(f"Residual z-score on {var} is {z:.2f} (-{z_pen:.1f} pts)")

        # 3. Penalize instrumentation for degraded sensors
        for deg_s in degraded_sensors:
            scores["INSTRUMENTATION"] = max(0.0, scores["INSTRUMENTATION"] - 20.0)
            degrading_factors["INSTRUMENTATION"].append(f"Sensor channel {deg_s} degraded (-20.0 pts)")

        # Build SubsystemHealthScore objects
        sub_results: Dict[str, SubsystemHealthScore] = {}
        for sub, score in scores.items():
            if score >= 85.0:
                st = EngineHealthState.NORMAL
            elif score >= 70.0:
                st = EngineHealthState.ADVISORY
            elif score >= 55.0:
                st = EngineHealthState.DEGRADED
            elif score >= 40.0:
                st = EngineHealthState.ANOMALOUS
            else:
                st = EngineHealthState.CRITICAL

            sub_results[sub] = SubsystemHealthScore(
                subsystem=sub,
                score=score,
                status=st,
                degrading_factors=degrading_factors[sub],
            )

        return sub_results

    def compute_composite_health_index(
        self,
        subsystem_scores: Dict[str, SubsystemHealthScore],
    ) -> Tuple[float, EngineHealthState]:
        """Aggregates weighted subsystem scores into overall Engine Health Index (0-100)."""
        composite = 0.0
        total_w = 0.0

        for sub, weight in self.subsystem_weights.items():
            sub_score = subsystem_scores.get(sub)
            s_val = sub_score.score if sub_score else 100.0
            composite += s_val * weight
            total_w += weight

        if total_w > 0:
            composite = composite / total_w

        # Hard safety ceiling: If ANY critical subsystem (e.g. LUBRICATION) is CRITICAL (<40),
        # the overall engine state cannot be NORMAL or ADVISORY!
        lub = subsystem_scores.get("LUBRICATION")
        if lub and lub.score < 40.0:
            composite = min(composite, 39.0)

        # Categorize overall health state
        if composite >= 85.0:
            state = EngineHealthState.NORMAL
        elif composite >= 70.0:
            state = EngineHealthState.ADVISORY
        elif composite >= 55.0:
            state = EngineHealthState.DEGRADED
        elif composite >= 40.0:
            state = EngineHealthState.ANOMALOUS
        else:
            state = EngineHealthState.CRITICAL

        return composite, state


default_health_index_calculator = HealthIndexCalculator()
