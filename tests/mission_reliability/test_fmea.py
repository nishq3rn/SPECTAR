"""
Tests for Failure Mode and Effects Analysis (FMEA) Engine.
Verifies failure mode retrieval, criticality ranking, mitigations, and subsystem coverage.
"""

import pytest
from mission_reliability.risk.fmea_engine import FMEAEngine, FMEAEntry, default_fmea_engine


def test_fmea_engine_defaults():
    engine = default_fmea_engine
    # Must cover critical engine subsystems
    subsystems = {e.subsystem for e in engine.entries.values()}
    assert "LUBRICATION" in subsystems
    assert "COOLING" in subsystems
    assert "INDUCTION" in subsystems


def test_fmea_entry_lookup():
    engine = default_fmea_engine
    entry = engine.get_entry("FAULT_OIL_PRESS_LOSS")
    assert entry is not None
    assert entry.criticality_rank == 5  # Catastrophic
    assert "seizure" in entry.potential_mission_effect.lower()
    assert "emergency" in entry.mitigation_action.lower()


def test_fmea_filter_by_criticality():
    engine = default_fmea_engine
    high_crit = [e for e in engine.entries.values() if e.criticality_rank >= 4]
    assert len(high_crit) >= 2
