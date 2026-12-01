"""
PROJECT SPECTAR - Engine Health Assessor
Master assessment orchestrator synthesizing twin states, active hypotheses,
uncertainty boundaries, and temporal degradation velocity into an EngineHealthAssessment.
"""

from typing import Dict, List, Set, Optional, Any
import logging

from .health_state import EngineHealthState, SubsystemHealthScore, EngineHealthAssessment
from .health_index import HealthIndexCalculator, default_health_index_calculator
from .health_uncertainty import HealthUncertaintyEngine, default_uncertainty_engine
from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis
from diagnostics.temporal.trend_analysis import TrendAnalyzer, default_trend_analyzer
from physics.engine.engine_state import EngineOutputs
from telemetry.quality.sensor_quality import ChannelQualityReport, QualityStatus

logger = logging.getLogger("spectar.diagnostics.assessor")


class EngineHealthAssessor:
    """Master evaluator generating unified engine health reports."""

    def __init__(
        self,
        calculator: Optional[HealthIndexCalculator] = None,
        uncertainty_engine: Optional[HealthUncertaintyEngine] = None,
        trend_analyzer: Optional[TrendAnalyzer] = None,
    ):
        self.calculator = calculator or default_health_index_calculator
        self.uncertainty_engine = uncertainty_engine or default_uncertainty_engine
        self.trend_analyzer = trend_analyzer or default_trend_analyzer

    def assess_health(
        self,
        engine_id: str,
        timestamp: float,
        twin_outputs: EngineOutputs,
        active_hypotheses: List[FaultHypothesis],
        quality_reports: Optional[Dict[str, ChannelQualityReport]] = None,
        dataset_domain: str = "AERO_PISTON",
        is_transient: bool = False,
    ) -> EngineHealthAssessment:
        """Executes full diagnostic health assessment for an engine observation."""
        residuals = twin_outputs.residuals or {}
        z_scores = twin_outputs.normalized_z_residuals or {}

        # Identify degraded sensors
        available_sensors = set(quality_reports.keys()) if quality_reports else set(residuals.keys())
        degraded_sensors = set()
        if quality_reports:
            for ch, rep in quality_reports.items():
                if rep.status != QualityStatus.HEALTHY:
                    degraded_sensors.add(ch)

        # 1. Compute Subsystem Health Scores
        sub_scores = self.calculator.compute_subsystem_scores(
            active_hypotheses=active_hypotheses,
            residuals=residuals,
            z_scores=z_scores,
            degraded_sensors=degraded_sensors,
        )

        # 2. Compute Global Engine Health Index
        composite_ehi, overall_state = self.calculator.compute_composite_health_index(sub_scores)

        # 3. Update Trend Buffer & Compute Degradation Velocity
        self.trend_analyzer.push(f"EHI_{engine_id}", timestamp, composite_ehi)
        slope_per_sec = self.trend_analyzer.compute_slope(f"EHI_{engine_id}", window_seconds=60.0)
        velocity_per_min = slope_per_sec * 60.0

        # If rapid degradation velocity is detected, escalate state if currently NORMAL
        if velocity_per_min <= -5.0 and overall_state == EngineHealthState.NORMAL:
            overall_state = EngineHealthState.ADVISORY

        # 4. Compute Uncertainty Bounds
        unc_metrics = self.uncertainty_engine.compute_uncertainty(
            available_sensors=available_sensors,
            degraded_sensors=degraded_sensors,
            dataset_domain=dataset_domain,
            is_transient=is_transient,
        )
        bounds = self.uncertainty_engine.compute_bounds(composite_ehi, unc_metrics["margin_ehi"])
        uncertainty_dict = {
            "lower_bound": bounds["lower_bound"],
            "upper_bound": bounds["upper_bound"],
            "margin_ehi": bounds["margin"],
            "epistemic": unc_metrics["epistemic"],
            "aleatoric": unc_metrics["aleatoric"],
            "composite": unc_metrics["composite_uncertainty"],
        }

        # 5. Formulate Diagnostic Summary & Recommended Action
        if not active_hypotheses:
            if overall_state == EngineHealthState.NORMAL:
                summary = "All monitored propulsion subsystems operating within certified flight boundaries."
                action = "Continue standard flight operations. Monitor regular telemetry sweeps."
            else:
                summary = f"Engine health state is {overall_state.value} due to residual deviations or degraded sensors."
                action = "Review flagged sensor channels and thermodynamic margins."
        else:
            primary_hyp = max(active_hypotheses, key=lambda h: (h.severity.value, h.confidence))
            summary = (
                f"Active hypothesis {primary_hyp.fault_name} ({primary_hyp.state.value}) "
                f"with {primary_hyp.confidence:.1%} confidence on {primary_hyp.subsystem.value} subsystem."
            )
            action = primary_hyp.recommended_action or "Consult flight operating manual for contingency procedure."

        prov_ref = {
            "timestamp": timestamp,
            "engine_id": engine_id,
            "domain": dataset_domain,
            "twin_validity": twin_outputs.state.validity_status,
            "active_hypotheses_count": len(active_hypotheses),
        }

        return EngineHealthAssessment.create(
            engine_id=engine_id,
            timestamp=timestamp,
            health_index=composite_ehi,
            overall_state=overall_state,
            uncertainty_bounds=uncertainty_dict,
            subsystem_scores=sub_scores,
            active_hypotheses=active_hypotheses,
            degradation_velocity_per_min=velocity_per_min,
            diagnostic_summary=summary,
            recommended_action=action,
            provenance_reference=prov_ref,
        )


default_health_assessor = EngineHealthAssessor()
