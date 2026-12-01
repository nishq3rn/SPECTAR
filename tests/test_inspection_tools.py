"""
Project SPECTAR - Ingestion & Dataset Inspection Test Suite.
Validates dataset discovery, schema inspection, column profiling,
timestamp analysis, missingness calculation, and manifest generation.
"""

import pytest
import numpy as np
import pandas as pd
from pathlib import Path
import tempfile

from ml.ingestion.dataset_discovery import DatasetDiscovery
from ml.ingestion.schema_inspector import SchemaInspector
from ml.ingestion.column_profiler import ColumnProfiler
from ml.ingestion.timestamp_inspector import TimestampInspector
from ml.ingestion.missingness_analyzer import MissingnessAnalyzer
from ml.ingestion.domain_classifier import DomainClassifier
from ml.ingestion.label_auditor import LabelAuditor
from ml.ingestion.dataset_manifest import ManifestGenerator


@pytest.fixture
def sample_dataframe():
    """Generates synthetic test fixture dataframe (explicitly marked as test data)."""
    np.random.seed(42)
    n = 100
    timestamps = np.linspace(0.0, 9.9, n)  # 10 Hz
    rpm = 2400.0 + 50.0 * np.sin(timestamps)
    cht = 180.0 + np.random.normal(0, 2.0, n)
    constant_col = np.ones(n) * 42.0

    # Introduce some nulls into cht
    cht_with_nulls = cht.copy()
    cht_with_nulls[10:15] = np.nan

    return pd.DataFrame({
        "time": timestamps,
        "rpm": rpm,
        "cht": cht_with_nulls,
        "constant_param": constant_col,
        "mode": ["CRUISE"] * 80 + ["DESCENT"] * 20,
    })


def test_column_profiler_statistics(sample_dataframe):
    """Verifies that ColumnProfiler accurately calculates numerical statistics and constant detection."""
    profiles = ColumnProfiler.profile_dataframe(sample_dataframe)

    assert "rpm" in profiles
    rpm_prof = profiles["rpm"]
    assert rpm_prof["is_numeric"] is True
    assert rpm_prof["min"] < 2400.0
    assert rpm_prof["max"] > 2400.0
    assert rpm_prof["null_count"] == 0
    assert rpm_prof["null_pct"] == 0.0
    assert rpm_prof["is_constant"] is False

    # Verify constant column detection
    const_prof = profiles["constant_param"]
    assert const_prof["is_constant"] is True
    assert const_prof["unique_count"] == 1


def test_missingness_analyzer(sample_dataframe):
    """Verifies that MissingnessAnalyzer computes accurate cell counts and tiers."""
    analysis = MissingnessAnalyzer.audit_missingness(sample_dataframe)

    assert analysis["total_rows"] == 100
    assert analysis["total_columns"] == 5
    assert analysis["total_cells"] == 500
    assert analysis["total_missing_cells"] == 5  # rows 10:15 in cht
    assert analysis["overall_missing_pct"] == 1.0  # 5 / 500 = 1%

    col_meta = analysis["column_missingness"]["cht"]
    assert col_meta["null_count"] == 5
    assert col_meta["null_pct"] == 5.0
    assert col_meta["completeness_tier"] == "MODERATE"


def test_timestamp_inspector_frequency(sample_dataframe):
    """Verifies that TimestampInspector calculates correct sampling rate (10 Hz) and monotonicity."""
    res = TimestampInspector.analyze_timestamps(sample_dataframe["time"])

    assert res["has_timestamp"] is True
    assert res["is_monotonic_increasing"] is True
    assert res["duplicate_timestamps_count"] == 0
    assert res["negative_time_jumps_count"] == 0
    assert np.isclose(res["median_delta_sec"], 0.1, atol=1e-3)
    assert np.isclose(res["estimated_sampling_rate_hz"], 10.0, atol=0.2)


def test_schema_inspector_csv(tmp_path, sample_dataframe):
    """Verifies that SchemaInspector correctly inspects CSV files without loading full data."""
    csv_path = tmp_path / "test_engine_fixture.csv"
    sample_dataframe.to_csv(csv_path, index=False)

    schema = SchemaInspector.inspect_csv(csv_path)
    assert schema["format"] == "CSV"
    assert schema["total_records"] == 100
    assert schema["column_count"] == 5
    col_names = [c["column_name"] for c in schema["columns"]]
    assert "rpm" in col_names
    assert "time" in col_names


def test_domain_classifier_profiles():
    """Verifies that DomainClassifier retrieves documented domain profiles and falls back on unknown."""
    p_ngafid = DomainClassifier.get_profile("ngafid_fleet")
    assert p_ngafid["evidentiary_tier"] == "TIER_1_REAL_FLIGHT_EVIDENCE"
    assert "Lycoming" in p_ngafid["propulsion_type"]

    p_liu = DomainClassifier.get_profile("liu_ice")
    assert p_liu["evidentiary_tier"] == "TIER_2_GROUND_TEST_BENCH"
    assert "Automotive" in p_liu["propulsion_type"]
    assert "Turbocharged" in p_liu["aspiration"]

    p_unknown = DomainClassifier.get_profile("non_existent_dataset")
    assert p_unknown["evidentiary_tier"] == "UNKNOWN"


def test_label_auditor_profile():
    """Verifies that LabelAuditor correctly retrieves feasibility classifications."""
    audit_liu = LabelAuditor.get_audit("liu_ice")
    assert audit_liu["has_exact_onset_timestamp"] is True
    assert "DIRECTLY_SUPPORTED" in audit_liu["feasibility"]["fault_classification"]

    audit_cmapss = LabelAuditor.get_audit("nasa_cmapss")
    assert audit_cmapss["is_run_to_failure"] is True
    assert "DIRECTLY_SUPPORTED" in audit_cmapss["feasibility"]["rul_estimation"]


def test_manifest_generator(tmp_path):
    """Verifies that ManifestGenerator exports structured CSV files to the target directory."""
    gen = ManifestGenerator(tmp_path)
    rec = [{"dataset_id": "test_id", "dataset_name": "Test Dataset", "tier": "TIER_1"}]
    out_path = gen.export_dataset_registry(rec)

    assert out_path.exists()
    df_read = pd.read_csv(out_path)
    assert len(df_read) == 1
    assert df_read.iloc[0]["dataset_id"] == "test_id"
