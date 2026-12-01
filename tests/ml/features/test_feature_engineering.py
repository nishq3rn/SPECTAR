"""
PROJECT SPECTAR - Feature Engineering & Model-Ready Dataset Test Suite
Verifies causal extraction, semantic mapping, physical formulas, domain firewalls,
leakage audits, real-time buffer contracts, and model-ready dataset integrity.
"""

import json
import os
import numpy as np
import pandas as pd
import pytest

from ml.features.feature_config import FeatureDefinition, WindowConfig, FeatureCategory
from ml.features.semantic_mapping import SensorSemanticMapper
from ml.features.statistical_features import StatisticalFeatureExtractor
from ml.features.temporal_features import TemporalFeatureExtractor
from ml.features.thermal_features import ThermalFeatureExtractor
from ml.features.mechanical_features import MechanicalFeatureExtractor
from ml.features.pressure_features import PressureFeatureExtractor
from ml.features.fuel_features import FuelFeatureExtractor
from ml.features.operating_condition_features import OperatingConditionFeatureExtractor
from ml.features.cross_sensor_features import CrossSensorFeatureExtractor
from ml.features.signal_features import SignalDomainFeatureExtractor
from ml.features.reference_model_features import ReferenceModelFeatureExtractor
from ml.features.feature_validation import FeatureValidator
from ml.features.feature_selection import FeatureSelector
from ml.features.leakage_audit import FeatureLeakageAuditor
from ml.features.realtime_features import RealTimeFeatureBuffer
from ml.features.model_dataset_builder import ModelReadyDatasetBuilder


# ==============================================================================
# 1. SENSOR SEMANTIC MAPPING TESTS
# ==============================================================================

def test_sensor_semantic_mapping_resolution():
    """Verifies that SensorSemanticMapper resolves raw dataset columns to standardized semantics."""
    mapper = SensorSemanticMapper()

    # Verify resolution across different datasets
    assert mapper.get_source_column("root_engine_dataset", "engine_speed_rpm") == "rpm"
    assert mapper.get_source_column("synthetic_ae330", "engine_speed_rpm") == "engine_rpm"
    assert mapper.get_source_column("liu_ice", "engine_speed_rpm") == "engine_speed"
    assert mapper.get_source_column("ngafid_fleet", "engine_speed_rpm") == "E1 RPM"
    assert mapper.get_source_column("marine_engine", "engine_speed_rpm") == "Engine Speed"

    # Test mapping dictionary retrieval
    fleet_map = mapper.get_semantic_mapping("ngafid_fleet")
    assert fleet_map["E1 RPM"] == "engine_speed_rpm"
    assert fleet_map["E1 CHT1"] == "cht_1_c"


def test_sensor_semantic_view_creation():
    """Verifies creation of standardized semantic DataFrame views with metadata preservation."""
    mapper = SensorSemanticMapper()
    raw_df = pd.DataFrame({
        "rpm": [2100.0, 2150.0, 2200.0],
        "oil_press": [4.2, 4.3, 4.4],
        "flight_id": ["FLT_01", "FLT_01", "FLT_01"],
    })

    view = mapper.create_semantic_view(raw_df, "root_engine_dataset")
    assert "engine_speed_rpm" in view.columns
    assert "flight_id" in view.columns  # Preserved original column
    assert len(view) == 3
    assert view["engine_speed_rpm"].iloc[0] == 2100.0


# ==============================================================================
# 2. STATISTICAL FEATURES & CAUSALITY TESTS
# ==============================================================================

def test_statistical_features_causality():
    """
    CRITICAL TEST: Verifies that statistical rolling calculations are strictly causal.
    Modifying future samples must NOT alter current or past rolling values.
    """
    data_orig = pd.Series([10.0, 12.0, 14.0, 16.0, 18.0, 20.0, 22.0, 24.0])
    data_perturbed = pd.Series([10.0, 12.0, 14.0, 16.0, 999.0, 999.0, 999.0, 999.0])

    mean_orig = StatisticalFeatureExtractor.rolling_mean(data_orig, window=4)
    mean_pert = StatisticalFeatureExtractor.rolling_mean(data_perturbed, window=4)

    # Values at index 0..3 (before the perturbation at index 4) must match identically
    for idx in range(4):
        assert mean_orig.iloc[idx] == pytest.approx(mean_pert.iloc[idx], rel=1e-5), (
            f"Causality leak detected at index {idx}: past value altered by future change!"
        )

    # Standard deviation and range
    std_orig = StatisticalFeatureExtractor.rolling_std(data_orig, window=3)
    assert std_orig.iloc[0] == 0.0  # Single sample returns 0 std
    assert std_orig.iloc[2] > 0.0

    r_range = StatisticalFeatureExtractor.rolling_range(data_orig, window=3)
    assert r_range.iloc[2] == pytest.approx(4.0, rel=1e-5)  # 14.0 - 10.0 = 4.0

    cv = StatisticalFeatureExtractor.rolling_cv(data_orig, window=3)
    assert cv.iloc[2] > 0.0


def test_statistical_suite_extraction():
    """Verifies bulk statistical extraction for a given channel."""
    df = pd.DataFrame({"engine_rpm": np.linspace(2000, 2200, 50)})
    stats_df = StatisticalFeatureExtractor.extract_channel_stats(df, "engine_rpm", window=5)

    assert "engine_rpm_roll_mean_5" in stats_df.columns
    assert "engine_rpm_roll_std_5" in stats_df.columns
    assert "engine_rpm_roll_range_5" in stats_df.columns
    assert "engine_rpm_roll_cv_5" in stats_df.columns
    assert len(stats_df) == 50


# ==============================================================================
# 3. TEMPORAL DYNAMICS & RATE OF CHANGE TESTS
# ==============================================================================

def test_temporal_features_rate_of_change():
    """Verifies first differences and physical rate of change dx/dt calculations."""
    time_s = pd.Series([0.0, 1.0, 2.0, 3.0, 5.0])  # dt = 1.0, 1.0, 1.0, 2.0
    val_s = pd.Series([100.0, 110.0, 120.0, 130.0, 150.0])  # dx = 0, 10, 10, 10, 20

    first_diff = TemporalFeatureExtractor.first_difference(val_s)
    assert first_diff.iloc[0] == 0.0
    assert first_diff.iloc[1] == 10.0

    roc = TemporalFeatureExtractor.rate_of_change(val_s, time_series=time_s)
    assert roc.iloc[1] == pytest.approx(10.0, rel=1e-4)  # 10 / 1.0
    assert roc.iloc[4] == pytest.approx(10.0, rel=1e-4)  # 20 / 2.0 = 10.0


def test_temporal_ema_and_trend():
    """Verifies causal EMA smoothing and linear trend estimation."""
    series = pd.Series([10.0, 15.0, 20.0, 25.0, 30.0, 35.0])
    ema = TemporalFeatureExtractor.causal_ema(series, alpha=0.2)
    assert len(ema) == len(series)
    assert ema.iloc[0] == 10.0

    trend = TemporalFeatureExtractor.rolling_linear_trend(series, window=4)
    # Slope of linear sequence with step 5.0 is 5.0
    assert trend.iloc[5] == pytest.approx(5.0, rel=1e-3)


# ==============================================================================
# 4. THERMAL ENGINEERING FEATURES TESTS
# ==============================================================================

def test_thermal_features_spread_and_ratios():
    """Verifies multi-cylinder thermal dispersion and thermodynamic ratios."""
    df = pd.DataFrame({
        "cht_cyl1_c": [120.0, 122.0, 150.0],
        "cht_cyl2_c": [118.0, 121.0, 122.0],
        "cht_cyl3_c": [119.0, 120.0, 121.0],
        "cht_cyl4_c": [121.0, 123.0, 124.0],
        "egt_avg_c": [650.0, 660.0, 350.0],
        "cht_avg_c": [120.0, 122.0, 129.0],
        "oil_temperature_c": [95.0, 96.0, 110.0],
        "coolant_temperature_c": [85.0, 86.0, 88.0],
    })

    # Cylinder spread
    cht_spread = ThermalFeatureExtractor.compute_temperature_spread(
        df, ["cht_cyl1_c", "cht_cyl2_c", "cht_cyl3_c", "cht_cyl4_c"]
    )
    assert cht_spread.iloc[0] == pytest.approx(3.0)   # 121 - 118
    assert cht_spread.iloc[2] == pytest.approx(29.0)  # 150 - 121 (thermal anomaly)

    # EGT to CHT ratio
    ratio = ThermalFeatureExtractor.compute_egt_to_cht_ratio(df, "egt_avg_c", "cht_avg_c")
    assert ratio.iloc[0] == pytest.approx(650.0 / 120.0, rel=1e-3)

    # Oil to coolant gradient
    oil_cool_grad = ThermalFeatureExtractor.compute_oil_coolant_gradient(
        df, "oil_temperature_c", "coolant_temperature_c"
    )
    assert oil_cool_grad.iloc[0] == pytest.approx(10.0)
    assert oil_cool_grad.iloc[2] == pytest.approx(22.0)


# ==============================================================================
# 5. MECHANICAL ROTATIONAL STABILITY TESTS
# ==============================================================================

def test_mechanical_features_rpm_stability():
    """Verifies crankshaft rotational coefficient of variation and hunting range."""
    # Stable speed
    stable_rpm = pd.Series([2200.0 + (i % 2) * 5.0 for i in range(20)])
    # Hunting speed
    hunting_rpm = pd.Series([2200.0 + ((i % 4) - 2) * 80.0 for i in range(20)])

    cv_stable = MechanicalFeatureExtractor.compute_rpm_stability(stable_rpm, window=5)
    cv_hunting = MechanicalFeatureExtractor.compute_rpm_stability(hunting_rpm, window=5)

    assert cv_hunting.iloc[10] > cv_stable.iloc[10] * 5.0

    hunting_amp = MechanicalFeatureExtractor.compute_rpm_hunting_amplitude(hunting_rpm, window=5)
    assert hunting_amp.iloc[10] >= 160.0


def test_rotational_acceleration_and_vibration():
    """Verifies angular acceleration d(omega)/dt and vibration RMS."""
    rpm = pd.Series([2000.0, 2100.0, 2200.0])  # +100 RPM/s
    accel = MechanicalFeatureExtractor.compute_rotational_acceleration(rpm, default_dt_sec=1.0)
    expected_rad_s2 = 100.0 * (2.0 * np.pi / 60.0)
    assert accel.iloc[1] == pytest.approx(expected_rad_s2, rel=1e-3)

    vib = pd.Series([1.0, -1.0, 1.0, -1.0])
    rms = MechanicalFeatureExtractor.compute_vibration_rms(vib, window=4)
    assert rms.iloc[3] == pytest.approx(1.0, rel=1e-3)


# ==============================================================================
# 6. PRESSURE & TURBOCHARGER BOOST TESTS
# ==============================================================================

def test_pressure_boost_and_oil_ratio():
    """Verifies boost ratio and oil pressure per kRPM delivery index."""
    df = pd.DataFrame({
        "manifold_pressure_bar": [1.0, 1.8, 2.4],
        "ambient_pressure_bar": [1.0, 1.0, 0.8],
        "oil_pressure_bar": [2.0, 4.4, 5.5],
        "engine_speed_rpm": [1000.0, 2000.0, 2500.0],
    })

    boost = PressureFeatureExtractor.compute_boost_ratio(
        df, "manifold_pressure_bar", "ambient_pressure_bar"
    )
    assert boost.iloc[0] == pytest.approx(1.0)
    assert boost.iloc[1] == pytest.approx(1.8)
    assert boost.iloc[2] == pytest.approx(3.0)  # 2.4 / 0.8

    oil_ratio = PressureFeatureExtractor.compute_oil_pressure_to_rpm_ratio(
        df, "oil_pressure_bar", "engine_speed_rpm"
    )
    assert oil_ratio.iloc[0] == pytest.approx(2.0 / 1.0)
    assert oil_ratio.iloc[1] == pytest.approx(4.4 / 2.0)


# ==============================================================================
# 7. FUEL SYSTEM FEATURE TESTS
# ==============================================================================

def test_fuel_features():
    """Verifies fuel per 1000 RPM delivery metric and suite extraction."""
    df = pd.DataFrame({
        "fuel_flow_lph": [10.0, 22.0, 36.0],
        "engine_speed_rpm": [1000.0, 2000.0, 2400.0],
    })

    fuel_per_rpm = FuelFeatureExtractor.compute_fuel_per_rpm(df, "fuel_flow_lph", "engine_speed_rpm")
    assert fuel_per_rpm.iloc[0] == pytest.approx(10.0)
    assert fuel_per_rpm.iloc[1] == pytest.approx(11.0)  # 22 / 2.0
    assert fuel_per_rpm.iloc[2] == pytest.approx(15.0)  # 36 / 2.4


# ==============================================================================
# 8. OPERATING CONDITION CLASSIFICATION & CONDITIONING TESTS
# ==============================================================================

def test_operating_condition_classification():
    """Verifies rule-based flight regime classifier."""
    # IDLE
    assert OperatingConditionFeatureExtractor.classify_operating_regime(rpm=800.0, throttle_pct=5.0) == "IDLE"
    # TAKEOFF
    assert OperatingConditionFeatureExtractor.classify_operating_regime(rpm=3700.0, throttle_pct=95.0) == "TAKEOFF"
    # CLIMB
    assert OperatingConditionFeatureExtractor.classify_operating_regime(rpm=3500.0, throttle_pct=80.0, altitude_rate_mps=2.0) == "CLIMB"
    # DESCENT
    assert OperatingConditionFeatureExtractor.classify_operating_regime(rpm=1800.0, throttle_pct=30.0, altitude_rate_mps=-2.0) == "DESCENT"
    # LOITER
    assert OperatingConditionFeatureExtractor.classify_operating_regime(rpm=2000.0, throttle_pct=45.0) == "LOITER"
    # CRUISE
    assert OperatingConditionFeatureExtractor.classify_operating_regime(rpm=2200.0, throttle_pct=65.0) == "CRUISE"


def test_operating_condition_suite():
    """Verifies operating condition suite extracts regime, transients, and conditioned deviations."""
    df = pd.DataFrame({
        "engine_speed_rpm": [1000.0, 2200.0, 3700.0],
        "throttle_pct": [10.0, 65.0, 95.0],
        "oil_pressure_bar": [1.8, 4.5, 5.8],
    })

    suite = OperatingConditionFeatureExtractor.extract_operating_condition_suite(df)
    assert "operating_regime" in suite.columns
    assert "is_transient_operating_condition" in suite.columns
    assert suite["operating_regime"].iloc[0] == "IDLE"
    assert suite["operating_regime"].iloc[1] == "CRUISE"
    assert suite["operating_regime"].iloc[2] == "TAKEOFF"


# ==============================================================================
# 9. CROSS-SENSOR PHYSICAL RELATIONSHIP TESTS
# ==============================================================================

def test_cross_sensor_relationships():
    """Verifies cross-channel interaction features and balance ratios."""
    df = pd.DataFrame({
        "throttle_pct": [50.0, 80.0],
        "manifold_pressure_bar": [1.5, 2.2],
        "fuel_flow_lph": [18.0, 30.0],
        "engine_speed_rpm": [2000.0, 2300.0],
    })

    cross = CrossSensorFeatureExtractor.extract_cross_sensor_suite(df)
    assert "map_to_throttle_ratio" in cross.columns
    assert "fuel_to_map_ratio" in cross.columns
    assert cross["map_to_throttle_ratio"].iloc[0] == pytest.approx(1.5 / 0.5)
    assert cross["fuel_to_map_ratio"].iloc[0] == pytest.approx(18.0 / 1.5)


# ==============================================================================
# 10. SIGNAL DOMAIN & CONDITIONAL SPECTRAL TESTS
# ==============================================================================

def test_signal_domain_features():
    """Verifies higher-order statistical waveform factors (Crest, Shape, Kurtosis)."""
    t = np.linspace(0, 1, 100)
    sine_wave = pd.Series(np.sin(2 * np.pi * 5 * t) + 2.0)

    moments_df = SignalDomainFeatureExtractor.compute_time_domain_moments(sine_wave, window=20)
    assert "rms" in moments_df.columns
    assert "crest_factor" in moments_df.columns
    assert "shape_factor" in moments_df.columns
    assert (moments_df["rms"].iloc[25:] > 0.0).all()

    # Test conditional FFT execution based on sampling frequency
    # Low sampling frequency (< 10 Hz) should return is_spectral_valid = 0.0
    low_freq_res = SignalDomainFeatureExtractor.compute_spectral_features(sine_wave.values, sampling_rate_hz=1.0)
    assert low_freq_res["is_spectral_valid"] == 0.0

    # High sampling frequency (>= 10 Hz) should execute FFT
    high_freq_res = SignalDomainFeatureExtractor.compute_spectral_features(sine_wave.values, sampling_rate_hz=100.0)
    assert high_freq_res["is_spectral_valid"] == 1.0
    assert high_freq_res["spectral_centroid_hz"] > 0.0


# ==============================================================================
# 11. REFERENCE ENGINE OBSERVER & DOMAIN FIREWALL TESTS
# ==============================================================================

def test_reference_model_domain_firewall():
    """
    CRITICAL SAFETY TEST:
    Verifies that the reference observer calculates residuals for aero-piston engines
    and rigidly blocks marine, turbofan, and electric UAV domains.
    """
    ext = ReferenceModelFeatureExtractor()

    # 1. Compatible aero-piston synthetic dataset
    compatible_df = pd.DataFrame({
        "throttle_pct": [70.0, 75.0],
        "ambient_pressure_bar": [1.013, 1.013],
        "ambient_temperature_c": [15.0, 15.0],
        "altitude_m": [0.0, 100.0],
        "rpm": [2100.0, 2150.0],
        "manifold_pressure_bar": [1.8, 1.9],
        "fuel_flow_lph": [22.0, 24.0],
        "oil_pressure_bar": [4.5, 4.6],
    })

    comp_res = ext.extract_reference_residuals(compatible_df, dataset_id="synthetic_ae330")
    assert comp_res["is_reference_model_compatible"].iloc[0] == 1
    assert "rpm_model_residual" in comp_res.columns
    assert "fuel_flow_model_residual" in comp_res.columns

    # 2. Incompatible Marine Diesel dataset
    incompatible_df = pd.DataFrame({
        "Engine RPM": [600.0, 600.0],
        "Fuel Flow": [150.0, 150.0],
    })

    incomp_res = ext.extract_reference_residuals(incompatible_df, dataset_id="marine_engine")
    assert incomp_res["is_reference_model_compatible"].iloc[0] == 0
    assert incomp_res["rpm_model_residual"].iloc[0] == 0.0
    assert incomp_res["fuel_flow_model_residual"].iloc[0] == 0.0


# ==============================================================================
# 12. FEATURE VALIDATION & SELECTION TESTS
# ==============================================================================

def test_feature_validator_and_selector():
    """Verifies feature quality screening (completeness, variance, collinearity)."""
    df = pd.DataFrame({
        "constant_col": [5.0, 5.0, 5.0, 5.0, 5.0],
        "varying_col": [1.0, 2.0, 3.0, 4.0, 5.0],
        "collinear_col": [2.0, 4.0, 6.0, 8.0, 10.0],  # r = 1.0 with varying_col
        "nan_col": [np.nan, np.nan, 1.0, 2.0, 3.0],
    })

    # Completeness
    comp = FeatureValidator.audit_completeness(df)
    assert len(comp) == 4
    nan_row = comp[comp["column_name"] == "nan_col"].iloc[0]
    assert nan_row["missing_count"] == 2

    # Variability
    var_rep = FeatureValidator.audit_variability(df)
    const_row = var_rep[var_rep["column_name"] == "constant_col"].iloc[0]
    assert const_row["is_near_constant"] == 1

    # Variance Screening
    retained, rejected = FeatureSelector.screen_variance(df, variance_threshold=1e-4)
    assert "constant_col" in rejected
    assert "varying_col" in retained

    # Collinearity Screening
    retained_collinear, pruned_pairs = FeatureSelector.screen_collinearity(
        df, candidate_columns=["varying_col", "collinear_col"], correlation_threshold=0.99
    )
    assert len(retained_collinear) == 1
    assert len(pruned_pairs) == 1


# ==============================================================================
# 13. DATA LEAKAGE AUDIT TESTS
# ==============================================================================

def test_feature_leakage_auditor():
    """Verifies detection of target labels, ground truth, and non-causal timestamps."""
    feature_cols = [
        "engine_speed_rpm",
        "oil_pressure_bar",
        "fault_type_injection",  # LEAK!
        "piston_health_state_gt",  # LEAK!
        "simulation_id",  # METADATA LEAK!
    ]

    violations = FeatureLeakageAuditor.audit_column_naming_leakage(feature_cols)
    flagged = [v["column_name"] for v in violations]
    assert "fault_type_injection" in flagged
    assert "piston_health_state_gt" in flagged
    assert "simulation_id" in flagged
    assert "engine_speed_rpm" not in flagged

    # Timestamp causality check
    df_inverted_time = pd.DataFrame({
        "time_sec": [10.0, 9.0, 12.0],
        "val": [1, 2, 3],
    })
    time_audit = FeatureLeakageAuditor.audit_temporal_causality(df_inverted_time, "time_sec")
    assert time_audit["is_causal"] is False
    assert time_audit["negative_time_steps"] > 0


# ==============================================================================
# 14. REAL-TIME STREAMING BUFFER TESTS
# ==============================================================================

def test_realtime_feature_buffer():
    """Verifies circular ring buffer mechanics and incremental feature generation."""
    buffer = RealTimeFeatureBuffer(max_window_size=10)

    # Push 5 samples
    for i in range(5):
        features = buffer.update({
            "engine_speed_rpm": 2000.0 + i * 20.0,
            "oil_pressure_bar": 4.0 + i * 0.1,
        }, time_sec=float(i))

    assert "rpm_stability_cv_10" in features
    assert "rpm_hunting_range_10" in features
    assert "oil_pressure_to_rpm_ratio" in features

    # Verify buffer contents
    rpm_buf = buffer.get_buffer("engine_speed_rpm")
    assert len(rpm_buf) == 5
    assert rpm_buf[-1] == 2080.0

    # Reset buffer
    buffer.reset()
    assert len(buffer.get_buffer("engine_speed_rpm")) == 0


# ==============================================================================
# 15. MODEL-READY DATASETS & MANIFESTS INTEGRITY
# ==============================================================================

def test_phase_5_manifests_integrity():
    """Verifies existence and non-empty status of all required Phase 5 manifests."""
    manifest_paths = [
        "data/manifests/semantic_feature_mapping.csv",
        "data/manifests/feature_registry.csv",
        "data/manifests/feature_registry.json",
        "data/manifests/feature_quality_report.csv",
        "data/manifests/feature_selection_candidates.csv",
        "data/manifests/model_dataset_registry.csv",
    ]

    for path in manifest_paths:
        assert os.path.exists(path), f"Phase 5 manifest missing: {path}"
        assert os.path.getsize(path) > 0, f"Phase 5 manifest is empty: {path}"

    # Verify JSON structure
    with open("data/manifests/feature_registry.json", "r") as f:
        registry = json.load(f)
    assert len(registry) > 0
    first_id = next(iter(registry.keys()))
    assert "formula" in registry[first_id] or "mathematical_formula" in registry[first_id]
    assert "name" in registry[first_id] or "feature_name" in registry[first_id]


def test_model_ready_datasets_exist_and_valid():
    """Verifies that all 4 task-specific model-ready datasets exist with valid schemas."""
    tasks = [
        ("data/model_ready/anomaly_detection", "anomaly_detection"),
        ("data/model_ready/fault_diagnosis", "fault_diagnosis"),
        ("data/model_ready/sensor_disambiguation", "sensor_disambiguation"),
        ("data/model_ready/rul_prognostics", "rul_prognostics"),
    ]

    for task_dir, prefix in tasks:
        parquet_file = os.path.join(task_dir, f"{prefix}_model_ready.parquet")
        csv_file = os.path.join(task_dir, f"{prefix}_model_ready.csv")
        json_file = os.path.join(task_dir, f"{prefix}_metadata.json")

        assert os.path.exists(parquet_file), f"Missing parquet dataset: {parquet_file}"
        assert os.path.exists(csv_file), f"Missing csv sample: {csv_file}"
        assert os.path.exists(json_file), f"Missing metadata JSON: {json_file}"

        # Verify Parquet loads and has rows
        df = pd.read_parquet(parquet_file)
        assert len(df) > 0, f"Model-ready dataset {parquet_file} has 0 rows"
        assert len(df.columns) > 10, f"Model-ready dataset {parquet_file} has insufficient features"

        # Verify Metadata JSON
        with open(json_file, "r") as f:
            meta = json.load(f)
        assert meta["record_count"] == len(df)
