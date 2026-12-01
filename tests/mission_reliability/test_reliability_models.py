"""
Tests for Reliability Models and Survival Analysis.
Verifies constant failure rate exponential, Weibull survival, and condition-based health projection.
"""

import pytest
from mission_reliability.reliability.survival_analysis import SurvivalAnalysisEngine, default_survival_engine
from mission_reliability.reliability.reliability_model import ConditionBasedReliabilityModel, default_condition_model
from mission_reliability.reliability.failure_data_validation import FailureDataValidator, default_failure_data_validator
from diagnostics.health.health_state import EngineHealthAssessment, EngineHealthState


def test_exponential_reliability_calculation():
    engine = default_survival_engine
    # 10 hours at lambda = 1e-4 -> R(10) = exp(-0.0010) ~ 0.99900
    res = engine.calculate_exponential_reliability(duration_hours=10.0, assumed_failure_rate_per_hour=1e-4)
    assert res["status"] == "DEMONSTRATION_ONLY"
    assert 0.998 < res["calculated_reliability"] < 1.0
    assert "DO NOT USE FOR FLIGHT AUTHORIZATION" in res["certification_caveat"]


def test_weibull_conditional_reliability():
    engine = default_survival_engine
    # Operating at 500 hours, next 10 hours
    res = engine.calculate_weibull_reliability(operating_hours=500.0, mission_duration_hours=10.0)
    assert res["status"] == "DEMONSTRATION_ONLY"
    assert 0.0 < res["conditional_reliability"] <= 1.0


def test_condition_based_margin_projection():
    model = default_condition_model
    # Create healthy assessment
    assessment = EngineHealthAssessment.create(
        engine_id="AE330_TEST_01",
        timestamp=100.0,
        health_index=95.0,
        overall_state=EngineHealthState.NORMAL,
        uncertainty_bounds={"epistemic": 0.05, "aleatoric": 0.05},
        subsystem_scores={},
        active_hypotheses=[],
        degradation_velocity_per_min=-0.05,  # Very slow drop
        diagnostic_summary="Nominal flight baseline",
        recommended_action="Continue nominal monitoring",
        provenance_reference={},
    )
    # Remaining 3600 seconds = 60 minutes
    # Projected drop = -0.05 * 60 = -3.0 -> Projected EHI = 92.0
    res = model.evaluate_condition_margin(health_assessment=assessment, remaining_duration_s=3600.0)

    assert res["status"] == "SPECTAR_VERIFIED"
    assert res["is_mission_sustainable"] is True
    assert abs(res["projected_health_index_at_completion"] - 92.0) < 0.5
    assert res["projected_margin_above_critical"] > 40.0


def test_failure_data_validator():
    validator = default_failure_data_validator
    # Negative lambda must fail
    res_neg = validator.validate_exponential_parameters(lambda_per_hour=-1e-4)
    assert res_neg.is_valid is False

    # Valid lambda passes
    res_pos = validator.validate_exponential_parameters(lambda_per_hour=1e-4)
    assert res_pos.is_valid is True
