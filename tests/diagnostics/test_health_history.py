"""
Tests for Health History Buffer and SQLite Database Persistence.
"""

import pytest
import tempfile
import os
from diagnostics.history.health_history import HealthHistoryBuffer
from diagnostics.history.diagnostic_history import DiagnosticHistoryRepository
from diagnostics.health.health_state import EngineHealthAssessment, EngineHealthState
from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis, HypothesisState
from diagnostics.taxonomy.fault_registry import FaultSeverity, SubsystemType


def test_in_memory_health_buffer():
    buf = HealthHistoryBuffer(capacity=10)
    for i in range(15):
        ass = EngineHealthAssessment.create(
            engine_id="AE330_TEST_01",
            timestamp=float(i),
            health_index=90.0,
            overall_state=EngineHealthState.NORMAL,
            uncertainty_bounds={"margin_ehi": 2.0},
            subsystem_scores={},
            active_hypotheses=[],
            degradation_velocity_per_min=0.0,
            diagnostic_summary="Nominal",
            recommended_action="None",
            provenance_reference={},
        )
        buf.append(ass)

    history = buf.get_history("AE330_TEST_01", limit=20)
    assert len(history) == 10  # Bounded to capacity 10
    latest = buf.get_latest("AE330_TEST_01")
    assert latest.timestamp == 14.0


def test_sqlite_diagnostic_persistence():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = tmp.name

    try:
        repo = DiagnosticHistoryRepository(db_path=db_path)

        ass = EngineHealthAssessment.create(
            engine_id="AE330_DB_TEST",
            timestamp=120.0,
            health_index=84.5,
            overall_state=EngineHealthState.ADVISORY,
            uncertainty_bounds={"margin_ehi": 3.5},
            subsystem_scores={},
            active_hypotheses=[],
            degradation_velocity_per_min=-1.2,
            diagnostic_summary="Minor residual drift",
            recommended_action="Monitor telemetry",
            provenance_reference={"source": "test"},
        )
        repo.save_assessment(ass)

        hyp = FaultHypothesis.create(
            fault_code="FAULT_RAD_FOULING",
            fault_name="Radiator Fouling",
            subsystem=SubsystemType.COOLING,
            severity=FaultSeverity.WARNING,
            initial_confidence=0.85,
            timestamp=120.0,
        )
        hyp.state = HypothesisState.EVALUATING
        repo.save_hypothesis("AE330_DB_TEST", hyp)

        # Query back
        latest = repo.get_latest_assessment("AE330_DB_TEST")
        assert latest is not None
        assert latest["health_index"] == 84.5
        assert latest["overall_state"] == "ADVISORY"

        active_hyps = repo.get_active_hypotheses("AE330_DB_TEST")
        assert len(active_hyps) == 1
        assert active_hyps[0]["fault_code"] == "FAULT_RAD_FOULING"
        assert active_hyps[0]["state"] == "EVALUATING"
    finally:
        if os.path.exists(db_path):
            os.remove(db_path)
