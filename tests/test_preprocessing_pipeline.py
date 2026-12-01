"""
Project SPECTAR - Phase 3 Automated Preprocessing Pipeline Tests.
Validates schema validation, timestamp monotonicity, unit conversions, causal missingness,
outlier detection, digital filtering, operating regimes, label formulation, leak-free splitting,
and manifest integrity.
"""

import os
import pytest
import numpy as np
import pandas as pd

from ml.preprocessing.schema_validation import SchemaValidator
from ml.preprocessing.timestamp_processing import TimestampProcessor
from ml.preprocessing.unit_conversion import UnitConverter, CONVERSION_FUNCTIONS
from ml.preprocessing.missing_value_handling import MissingValueHandler
from ml.preprocessing.outlier_analysis import OutlierAnalyzer
from ml.preprocessing.signal_filtering import SignalFilter
from ml.preprocessing.operating_condition import OperatingConditionClassifier
from ml.preprocessing.label_preparation import LabelPreparer
from ml.preprocessing.dataset_splitting import DatasetSplitter
from ml.preprocessing.processed_data_validation import ProcessedDataValidator


def test_schema_validator():
    df = pd.DataFrame({
        "rpm": [2000.0, 2100.0],
        "cht": [150.0, 155.0],
        "scenario": ["nominal", "nominal"],
    })
    validator = SchemaValidator(required_columns=["rpm", "cht", "scenario"])
    res = validator.validate(df)
    assert res["is_valid"] is True
    assert len(res["missing_columns"]) == 0

    validator_fail = SchemaValidator(required_columns=["rpm", "egt", "oil_press"])
    res_fail = validator_fail.validate(df)
    assert res_fail["is_valid"] is False
    assert "egt" in res_fail["missing_columns"]
    assert "oil_press" in res_fail["missing_columns"]


def test_timestamp_processor_monotonicity():
    df_mono = pd.DataFrame({"time": [10.0, 11.0, 12.0, 13.0, 14.0]})
    proc = TimestampProcessor(time_column="time")
    df_out, audit = proc.process_timestamp(df_mono)
    assert audit["is_monotonic_increasing"] is True
    assert audit["negative_time_jumps"] == 0
    assert audit["duplicate_timestamps"] == 0
    assert audit["total_duration_sec"] == 4.0

    # Non-monotonic test
    df_non_mono = pd.DataFrame({"time": [10.0, 12.0, 11.0, 13.0]})
    _, audit_bad = proc.process_timestamp(df_non_mono)
    assert audit_bad["is_monotonic_increasing"] is False
    assert audit_bad["negative_time_jumps"] == 1


def test_unit_converter_conversions():
    conv = UnitConverter()

    # Fahrenheit to Celsius
    df_temp = pd.DataFrame({"t_f": [32.0, 212.0]})
    df_c = conv.fahrenheit_to_celsius(df_temp, "t_f", "t_c")
    assert pytest.approx(df_c["t_c"].iloc[0], abs=1e-3) == 0.0
    assert pytest.approx(df_c["t_c"].iloc[1], abs=1e-3) == 100.0

    # PSI to bar
    df_press = pd.DataFrame({"p_psi": [100.0]})
    df_bar = conv.psi_to_bar(df_press, "p_psi", "p_bar")
    assert pytest.approx(df_bar["p_bar"].iloc[0], abs=1e-3) == 6.89476

    # rad/s to RPM
    df_rad = pd.DataFrame({"w": [209.4395]})
    df_rpm = conv.rad_s_to_rpm(df_rad, "w", "rpm")
    assert pytest.approx(df_rpm["rpm"].iloc[0], abs=1e-1) == 2000.0

    # Kelvin to Celsius
    df_k = pd.DataFrame({"t_k": [373.15]})
    df_kc = conv.kelvin_to_celsius(df_k, "t_k", "t_c")
    assert pytest.approx(df_kc["t_c"].iloc[0], abs=1e-3) == 100.0

    # Rankine to Celsius
    df_r = pd.DataFrame({"t_r": [491.67]})
    df_rc = conv.rankine_to_celsius(df_r, "t_r", "t_c")
    assert pytest.approx(df_rc["t_c"].iloc[0], abs=1e-3) == 0.0

    # Pa to bar
    df_pa = pd.DataFrame({"p_pa": [100000.0]})
    df_pabar = conv.pa_to_bar(df_pa, "p_pa", "p_bar")
    assert pytest.approx(df_pabar["p_bar"].iloc[0], abs=1e-3) == 1.0

    # GPH to L/h
    df_gph = pd.DataFrame({"ff_gph": [10.0]})
    df_lph = conv.gph_to_lph(df_gph, "ff_gph", "ff_lph")
    assert pytest.approx(df_lph["ff_lph"].iloc[0], abs=1e-3) == 37.8541


def test_missing_value_handler_causal():
    handler = MissingValueHandler()
    df_missing = pd.DataFrame({
        "rpm": [2000.0, np.nan, np.nan, 2100.0],
        "cht": [150.0, 152.0, np.nan, 155.0],
    })
    df_imp, report = handler.impute_forward_causal(df_missing, ["rpm", "cht"], add_indicator=True, max_gap=2)

    assert "rpm_isna" in df_imp.columns
    assert "cht_isna" in df_imp.columns
    assert df_imp["rpm_isna"].iloc[1] == 1
    assert df_imp["rpm_isna"].iloc[0] == 0
    assert df_imp["rpm"].iloc[1] == 2000.0
    assert df_imp["rpm"].iloc[2] == 2000.0
    assert report["rpm"]["imputed_count"] == 2


def test_outlier_analyzer_bounds():
    analyzer = OutlierAnalyzer(bounds={"rpm": [0.0, 3000.0]})
    df = pd.DataFrame({"rpm": [1500.0, 2000.0, 3500.0, -100.0]})
    df_flagged, report = analyzer.flag_outliers(df, ["rpm"])

    assert "rpm_outlier_flag" in df_flagged.columns
    assert df_flagged["rpm_outlier_flag"].iloc[2] == 1
    assert df_flagged["rpm_outlier_flag"].iloc[3] == 1
    assert df_flagged["rpm_outlier_flag"].iloc[0] == 0
    assert report["rpm"]["outlier_count"] == 2


def test_signal_filter_causal_ema():
    sig = SignalFilter()
    df = pd.DataFrame({"val": [10.0, 12.0, 14.0, 20.0, 15.0]})
    df_filt = sig.causal_exponential_moving_average(df, ["val"], alpha=0.5)

    assert "val_filtered" in df_filt.columns
    assert len(df_filt["val_filtered"]) == len(df)
    # First value should equal initial point
    assert df_filt["val_filtered"].iloc[0] == 10.0
    assert df_filt["val_filtered"].iloc[1] == 11.0  # 0.5 * 12 + 0.5 * 10 = 11.0


def test_operating_condition_classifier():
    classifier = OperatingConditionClassifier()
    df = pd.DataFrame({
        "altitude_m": [10.0, 500.0, 2000.0, 1500.0, 100.0],
        "vspd_mps": [0.0, 3.5, 0.0, -3.0, -2.5],
        "ias_mps": [10.0, 45.0, 50.0, 40.0, 30.0],
        "rpm": [1100.0, 2400.0, 2100.0, 1600.0, 1500.0],
    })
    df_phase = classifier.classify_flight_phase(df)
    assert df_phase["flight_phase"].iloc[0] == "TAXI"
    assert df_phase["flight_phase"].iloc[1] == "CLIMB"
    assert df_phase["flight_phase"].iloc[2] == "CRUISE"
    assert df_phase["flight_phase"].iloc[3] == "DESCENT"
    assert df_phase["flight_phase"].iloc[4] == "APPROACH"

    df_load = classifier.classify_load_regime(df, rpm_col="rpm")
    assert "load_regime" in df_load.columns
    assert df_load["load_regime"].iloc[0] == "LOW_LOAD" or df_load["load_regime"].iloc[0] == "IDLE"


def test_label_preparer_taxonomies():
    prep = LabelPreparer(config={
        "label_mapping": {
            "0": {"category": "NOMINAL", "is_anomaly": 0, "severity": 0.0},
            "1": {"category": "RICH_MIXTURE", "is_anomaly": 1, "severity": 0.7},
        }
    })
    df = pd.DataFrame({"raw": ["0", "1", "0"]})
    df_out = prep.prepare_labels(df, raw_label_col="raw")
    assert df_out["is_anomaly"].tolist() == [0, 1, 0]
    assert df_out["fault_category"].tolist() == ["NOMINAL", "RICH_MIXTURE", "NOMINAL"]
    assert df_out["fault_severity"].tolist() == [0.0, 0.7, 0.0]


def test_piecewise_linear_rul():
    prep = LabelPreparer()
    df_traj = pd.DataFrame({
        "unit_number": [1, 1, 1, 1, 2, 2],
        "time_cycles": [1, 2, 3, 4, 1, 2],
    })
    df_rul = prep.compute_piecewise_linear_rul(df_traj, group_col="unit_number", time_col="time_cycles", max_rul=2.0)
    # Unit 1 max cycle is 4. RUL: min(2, 4 - cycle)
    # cycle 1: 4 - 1 = 3 -> capped at 2.0
    # cycle 2: 4 - 2 = 2 -> 2.0
    # cycle 3: 4 - 3 = 1 -> 1.0
    # cycle 4: 4 - 4 = 0 -> 0.0
    assert df_rul["rul_cycles"].tolist() == [2.0, 2.0, 1.0, 0.0, 1.0, 0.0]


def test_dataset_splitter_leakage_free():
    splitter = DatasetSplitter(config={"split_ratios": {"train": 0.6, "val": 0.2, "test": 0.2}})
    # Create 10 distinct flights
    flights = [f"flight_{i}" for i in range(10)]
    data = []
    for f in flights:
        for _ in range(20):
            data.append({"flight_id": f, "sensor": np.random.randn()})
    df = pd.DataFrame(data)

    df_split = splitter.split_by_group(df, group_col="flight_id")
    check = splitter.verify_split_integrity(df_split, group_col="flight_id")

    assert check["leakage_free"] is True
    assert check["group_stats"]["train_val_overlap"] == 0
    assert check["group_stats"]["train_test_overlap"] == 0
    assert check["group_stats"]["val_test_overlap"] == 0


def test_processed_data_validator():
    validator = ProcessedDataValidator(physical_bounds={"val": [0.0, 100.0]})
    df_raw = pd.DataFrame({"val": [10.0, 20.0, 30.0]})
    df_proc = pd.DataFrame({
        "val": [10.0, 20.0, 30.0],
        "split_partition": ["train", "val", "test"],
    })
    res = validator.validate_dataset(df_raw, df_proc, "test_dataset")
    assert res["status"] == "PASSED"
    assert res["retention_percentage"] == 100.0
    assert res["leakage_free"] is True


def test_preprocessing_manifests_integrity():
    manifest_dir = "data/manifests"
    expected_manifests = [
        "preprocessing_config_registry.csv",
        "unit_conversion_registry.csv",
        "missingness_report.csv",
        "outlier_investigation_registry.csv",
        "processing_exclusion_registry.csv",
        "processed_dataset_registry.csv",
        "feature_source_registry.csv",
        "data_split_registry.csv",
        "processing_execution_registry.csv",
    ]
    for mf in expected_manifests:
        path = os.path.join(manifest_dir, mf)
        assert os.path.exists(path), f"Manifest missing: {mf}"
        df = pd.read_csv(path)
        assert len(df) > 0, f"Manifest empty: {mf}"
