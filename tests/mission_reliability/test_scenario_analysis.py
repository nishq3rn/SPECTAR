"""
Tests for Scenario Management and Comparative Analysis.
Verifies benchmark scenario catalog, side-by-side comparison, and feasibility ranking.
"""

import pytest
from mission_reliability.scenarios.scenario_manager import ScenarioManager, default_scenario_manager, MissionScenario
from mission_reliability.scenarios.scenario_comparator import ScenarioComparator, default_scenario_comparator


def test_scenario_manager_catalog():
    mgr = default_scenario_manager
    all_scenarios = mgr.list_all()
    assert len(all_scenarios) >= 4

    baseline = mgr.get_scenario("SCENARIO_A_BASELINE")
    assert baseline is not None
    assert baseline.is_synthetic is False
    assert baseline.initial_ehi == 100.0

    oil_loss = mgr.get_scenario("SCENARIO_C_OIL_LOSS_EMERGENCY")
    assert oil_loss is not None
    assert "FAULT_OIL_PRESS_LOSS" in oil_loss.injected_fault_codes


def test_scenario_comparator_side_by_side():
    comparator = default_scenario_comparator
    res = comparator.compare_scenarios(
        scenario_ids=["SCENARIO_A_BASELINE", "SCENARIO_C_OIL_LOSS_EMERGENCY"]
    )
    assert res["scenarios_evaluated_count"] == 2
    comps = res["comparisons"]

    # Baseline should be feasible
    assert comps[0]["scenario_id"] == "SCENARIO_A_BASELINE"
    assert comps[0]["is_mission_feasible"] is True

    # Oil loss emergency should be severe/unfeasible
    assert comps[1]["scenario_id"] == "SCENARIO_C_OIL_LOSS_EMERGENCY"
    assert comps[1]["is_mission_feasible"] is False
    assert comps[1]["risk_category"] in ["CRITICAL", "HIGH"]
