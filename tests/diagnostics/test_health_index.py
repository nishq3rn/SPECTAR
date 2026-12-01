"""
Tests for Subsystem Health Scores and Composite Engine Health Index (EHI).
"""

import pytest
from diagnostics.health.health_index import HealthIndexCalculator
from diagnostics.health.health_state import EngineHealthState
from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis, HypothesisState
from diagnostics.taxonomy.fault_registry import FaultSeverity, SubsystemType


def test_nominal_baseline_health_index():
    calc = HealthIndexCalculator()
    sub_scores = calc.compute_subsystem_scores(
        active_hypotheses=[],
        residuals={},
        z_scores={},
        degraded_sensors=set(),
    )
    assert len(sub_scores) == 6
    for sub, score_obj in sub_scores.items():
        assert score_obj.score == 100.0
        assert score_obj.status == EngineHealthState.NORMAL

    ehi, state = calc.compute_composite_health_index(sub_scores)
    assert ehi == 100.0
    assert state == EngineHealthState.NORMAL


def test_lubrication_critical_ceiling():
    calc = HealthIndexCalculator()

    # Active emergency hypothesis on lubrication
    hyp = FaultHypothesis.create(
        fault_code="FAULT_OIL_PRESS_LOSS",
        fault_name="Oil Delivery Pressure Loss",
        subsystem=SubsystemType.LUBRICATION,
        severity=FaultSeverity.EMERGENCY,
        initial_confidence=0.95,
        timestamp=10.0,
    )
    hyp.state = HypothesisState.CONFIRMED_BY_EVIDENCE

    sub_scores = calc.compute_subsystem_scores(
        active_hypotheses=[hyp],
        residuals={"oil_pressure_bar": -1.5},
        z_scores={"oil_pressure_bar": -7.0},
        degraded_sensors=set(),
    )

    lub_score = sub_scores["LUBRICATION"]
    assert lub_score.score < 40.0
    assert lub_score.status == EngineHealthState.CRITICAL

    ehi, state = calc.compute_composite_health_index(sub_scores)
    # The lubrication ceiling must cap overall EHI below 40.0 (CRITICAL)!
    assert ehi <= 39.0
    assert state == EngineHealthState.CRITICAL
