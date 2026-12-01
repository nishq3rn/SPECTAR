"""
Tests for Alert Severity Grading, Deduplication, and Lifecycle Management.
"""

import pytest
from diagnostics.alerts.alert_manager import AlertManager
from diagnostics.alerts.event_lifecycle import LifecycleState
from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis, HypothesisState
from diagnostics.taxonomy.fault_registry import FaultSeverity, SubsystemType


def test_alert_generation_and_acknowledgment():
    mgr = AlertManager()

    hyp = FaultHypothesis.create(
        fault_code="FAULT_OIL_PRESS_LOSS",
        fault_name="Oil Delivery Pressure Loss",
        subsystem=SubsystemType.LUBRICATION,
        severity=FaultSeverity.EMERGENCY,
        initial_confidence=0.95,
        timestamp=100.0,
        recommended_action="Reduce power immediately; prepare forced landing.",
    )
    hyp.state = HypothesisState.CONFIRMED_BY_EVIDENCE

    # Sync hypotheses
    alerts = mgr.sync_hypotheses(
        engine_id="AE330_TEST_01",
        timestamp=100.0,
        active_hypotheses=[hyp],
    )
    assert len(alerts) == 1
    alert = alerts[0]
    assert alert.severity == "EMERGENCY"
    assert alert.lifecycle_state == LifecycleState.RAISED
    assert alert.fault_code == "FAULT_OIL_PRESS_LOSS"

    # Acknowledge alert
    success = mgr.acknowledge_alert(alert.alert_id)
    assert success is True
    assert alert.lifecycle_state == LifecycleState.ACKNOWLEDGED


def test_alert_resolution_on_hypothesis_clearance():
    mgr = AlertManager()
    hyp = FaultHypothesis.create(
        fault_code="FAULT_RAD_FOULING",
        fault_name="Radiator Fouling",
        subsystem=SubsystemType.COOLING,
        severity=FaultSeverity.WARNING,
        initial_confidence=0.80,
        timestamp=10.0,
    )
    hyp.state = HypothesisState.EVALUATING

    # 1. Raise alert
    mgr.sync_hypotheses("AE330_TEST_01", 10.0, [hyp])
    assert len(mgr.get_active_alerts()) == 1

    # 2. Re-sync with NO active hypotheses (fault cleared)
    mgr.sync_hypotheses("AE330_TEST_01", 11.0, [])
    # Open alerts should now be 0 (the previous one marked RESOLVED)
    assert len(mgr.get_active_alerts()) == 0
