"""
PROJECT SPECTAR - Master Preprocessing Pipeline Orchestrator
Phase 3: Intelligent Data Preprocessing, Signal Quality Analysis and Model-Ready Dataset Preparation

Executes dataset-specific preprocessing pipelines for all audited real-world and reference datasets:
1. Schema validation
2. Monotonic timestamp parsing and delta-t validation
3. SI / Aerospace unit standardization
4. Causal missingness imputation with binary indicators
5. Physical bounding and statistical outlier classification
6. Causal EMA and baseline signal filtering
7. Operational phase and engine load regime classification
8. Target label preparation (binary anomaly, multiclass fault taxonomy, RUL target)
9. Leakage-free dataset splitting (group-based / stratified)
10. Comparative quality validation and manifest generation
"""

import os
import glob
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import pandas as pd

from ml.preprocessing.schema_validation import SchemaValidator
from ml.preprocessing.timestamp_processing import TimestampProcessor
from ml.preprocessing.unit_conversion import UnitConverter
from ml.preprocessing.missing_value_handling import MissingValueHandler
from ml.preprocessing.outlier_analysis import OutlierAnalyzer
from ml.preprocessing.signal_filtering import SignalFilter
from ml.preprocessing.operating_condition import OperatingConditionClassifier
from ml.preprocessing.label_preparation import LabelPreparer
from ml.preprocessing.dataset_splitting import DatasetSplitter
from ml.preprocessing.processed_data_validation import ProcessedDataValidator

logger = logging.getLogger("spectar.preprocessing.pipeline")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


class PreprocessingPipeline:
    """Master orchestrator for Project SPECTAR dataset preprocessing."""

    def __init__(self, base_dir: str = "."):
        self.base_dir = base_dir
        self.config_dir = os.path.join(base_dir, "ml", "preprocessing", "configs")
        self.interim_dir = os.path.join(base_dir, "data", "interim")
        self.processed_dir = os.path.join(base_dir, "data", "processed")
        self.manifest_dir = os.path.join(base_dir, "data", "manifests")

        os.makedirs(self.interim_dir, exist_ok=True)
        os.makedirs(self.processed_dir, exist_ok=True)
        os.makedirs(self.manifest_dir, exist_ok=True)

        # Registries for manifest compilation
        self.config_records = []
        self.unit_conversion_records = []
        self.missingness_records = []
        self.outlier_records = []
        self.exclusion_records = []
        self.processed_dataset_records = []
        self.feature_source_records = []
        self.data_split_records = []
        self.execution_records = []

    def load_config(self, dataset_id: str) -> Dict[str, Any]:
        cfg_path = os.path.join(self.config_dir, f"{dataset_id}_config.json")
        if not os.path.exists(cfg_path):
            logger.warning(f"Config file not found: {cfg_path}")
            return {}
        with open(cfg_path, "r", encoding="utf-8") as f:
            return json.load(f)

    # --------------------------------------------------------------------------
    # 1. ROOT ENGINE DATASET (SPECTAR CALIBRATED REPLAY SCENARIOS)
    # --------------------------------------------------------------------------
    def process_root_engine_dataset(self) -> Dict[str, Any]:
        dataset_id = "root_engine_dataset"
        logger.info(f"Processing dataset: {dataset_id}")
        config = self.load_config(dataset_id)
        raw_path = os.path.join(self.base_dir, "engine_dataset.csv")
        if not os.path.exists(raw_path):
            raise FileNotFoundError(f"Raw file not found: {raw_path}")

        df_raw = pd.read_csv(raw_path)
        logger.info(f"Loaded raw {dataset_id}: shape={df_raw.shape}")

        # 1. Timestamp processing
        ts_proc = TimestampProcessor(time_column="timestamp", sampling_rate_hz=1.0)
        df_ts, ts_metrics = ts_proc.process_timestamp(df_raw, relative_start=True)

        # 2. Schema validation
        req_cols = ["rpm", "throttle_percent", "cht_c", "egt_c", "oil_pressure_bar", "oil_temperature_c", "fault_type"]
        val = SchemaValidator(required_columns=req_cols)
        schema_res = val.validate(df_ts)

        # 3. Unit conversion (already SI/aero, but standardize names)
        unit_conv = UnitConverter()
        df_unit = unit_conv.standardize_dataframe(df_ts, {
            "rpm": "engine_rpm",
            "cht_c": "cht_c",
            "egt_c": "egt_c",
            "oil_pressure_bar": "oil_pressure_bar",
            "oil_temperature_c": "oil_temperature_c",
            "fuel_flow_l_h": "fuel_flow_lph",
            "vibration_g": "vibration_g",
        })

        # Save interim
        interim_path = os.path.join(self.interim_dir, dataset_id)
        os.makedirs(interim_path, exist_ok=True)
        df_unit.to_csv(os.path.join(interim_path, "interim_standardized.csv"), index=False)

        # 4. Missing value handling
        m_handler = MissingValueHandler()
        df_imp, miss_report = m_handler.impute_forward_causal(df_unit, [
            "engine_rpm", "cht_c", "egt_c", "oil_pressure_bar", "oil_temperature_c"
        ], add_indicator=True)

        # 5. Outlier analysis
        bounds = {
            "engine_rpm": [0.0, 4200.0],
            "cht_c": [0.0, 270.0],
            "egt_c": [0.0, 1000.0],
            "oil_pressure_bar": [0.0, 9.0],
            "oil_temperature_c": [0.0, 150.0],
        }
        out_analyzer = OutlierAnalyzer(bounds)
        df_outliers, out_report = out_analyzer.flag_outliers(df_imp, ["engine_rpm", "cht_c", "egt_c", "oil_pressure_bar"])

        # 6. Signal filtering (causal EMA)
        sig_filter = SignalFilter()
        df_filtered = sig_filter.causal_exponential_moving_average(df_outliers, ["cht_c", "egt_c", "oil_pressure_bar"], alpha=0.3)

        # 7. Operating conditions
        op_classifier = OperatingConditionClassifier()
        df_op = op_classifier.classify_load_regime(df_filtered, rpm_col="engine_rpm")
        df_op = op_classifier.classify_flight_phase(df_op, rpm_col="engine_rpm")

        # 8. Target labels
        label_prep = LabelPreparer()
        df_labels = label_prep.prepare_labels(df_op, raw_label_col="fault_type", default_label="normal")
        df_labels["is_anomaly"] = (df_labels["raw_label"] != "normal").astype(int)

        # 9. Split partitions (stratified on raw_label)
        splitter = DatasetSplitter()
        df_split = splitter.split_stratified(df_labels, stratify_col="raw_label")

        # 10. Validation & Export
        validator = ProcessedDataValidator(physical_bounds=bounds)
        val_res = validator.validate_dataset(df_raw, df_split, dataset_id, group_col=None)

        proc_dir = os.path.join(self.processed_dir, dataset_id)
        os.makedirs(proc_dir, exist_ok=True)
        proc_file_csv = os.path.join(proc_dir, "processed_engine_dataset.csv")
        proc_file_parq = os.path.join(proc_dir, "processed_engine_dataset.parquet")
        df_split.to_csv(proc_file_csv, index=False)
        df_split.to_parquet(proc_file_parq, index=False)

        self._record_dataset_results(dataset_id, config, df_raw, df_split, unit_conv, miss_report, out_report, val_res, proc_file_parq)
        return val_res

    # --------------------------------------------------------------------------
    # 2. LIU-ICE ENGINE BENCHMARK DATASET
    # --------------------------------------------------------------------------
    def process_liu_ice(self) -> Dict[str, Any]:
        dataset_id = "liu_ice"
        logger.info(f"Processing dataset: {dataset_id}")
        config = self.load_config(dataset_id)

        wltp_path = os.path.join(self.base_dir, "trainingdata", "wltp_fault_time.txt")
        fault_times = {}
        if os.path.exists(wltp_path):
            with open(wltp_path, "r", encoding="utf-8") as f:
                for line in f:
                    parts = line.strip().split()
                    if len(parts) >= 2 and parts[0] != "Filename":
                        try:
                            fault_times[parts[0]] = float(parts[1])
                        except ValueError:
                            pass

        train_files = sorted(glob.glob(os.path.join(self.base_dir, "trainingdata", "*.csv")))
        test_files = sorted(glob.glob(os.path.join(self.base_dir, "testdata", "*.csv")))

        all_runs = []
        for fpath in train_files[:15] + test_files[:5]:
            fname = os.path.basename(fpath).replace(".csv", "")
            try:
                sub_df = pd.read_csv(fpath)
                sub_df["cycle_run_id"] = fname
                f_time = fault_times.get(fname, None)
                if "t" in sub_df.columns:
                    if f_time is not None:
                        sub_df["is_anomaly"] = (sub_df["t"] >= f_time).astype(int)
                        sub_df["fault_category"] = np.where(sub_df["t"] >= f_time, fname.split("_")[1] if "_" in fname else "FAULT", "NOMINAL")
                    else:
                        sub_df["is_anomaly"] = 0
                        sub_df["fault_category"] = "NOMINAL"
                all_runs.append(sub_df)
            except Exception as e:
                logger.warning(f"Error loading {fpath}: {e}")

        df_raw = pd.concat(all_runs, ignore_index=True)
        logger.info(f"Loaded raw {dataset_id}: shape={df_raw.shape}")

        unit_conv = UnitConverter()
        df_unit = df_raw.copy()
        if "w_ice" in df_unit.columns:
            df_unit = unit_conv.rad_s_to_rpm(df_unit, "w_ice", "engine_rpm")
        if "p_im" in df_unit.columns:
            df_unit = unit_conv.pa_to_bar(df_unit, "p_im", "manifold_pressure_bar")
        if "p_em" in df_unit.columns:
            df_unit = unit_conv.pa_to_bar(df_unit, "p_em", "exhaust_pressure_bar")
        if "p_ic" in df_unit.columns:
            df_unit = unit_conv.pa_to_bar(df_unit, "p_ic", "intercooler_pressure_bar")
        if "T_im" in df_unit.columns:
            df_unit = unit_conv.kelvin_to_celsius(df_unit, "T_im", "manifold_temp_c")

        interim_path = os.path.join(self.interim_dir, dataset_id)
        os.makedirs(interim_path, exist_ok=True)
        df_unit.to_parquet(os.path.join(interim_path, "interim_standardized.parquet"), index=False)

        m_handler = MissingValueHandler()
        df_imp, miss_report = m_handler.impute_forward_causal(df_unit, ["engine_rpm", "manifold_pressure_bar"], add_indicator=True)

        bounds = {
            "engine_rpm": [0.0, 7000.0],
            "manifold_pressure_bar": [0.1, 4.0],
            "exhaust_pressure_bar": [0.1, 5.0],
        }
        out_analyzer = OutlierAnalyzer(bounds)
        df_outliers, out_report = out_analyzer.flag_outliers(df_imp, ["engine_rpm", "manifold_pressure_bar"])

        sig_filter = SignalFilter()
        df_filtered = sig_filter.causal_exponential_moving_average(df_outliers, ["manifold_pressure_bar"], alpha=0.2)

        op_classifier = OperatingConditionClassifier()
        df_op = op_classifier.classify_load_regime(df_filtered, rpm_col="engine_rpm", map_col="manifold_pressure_bar")

        splitter = DatasetSplitter()
        df_split = splitter.split_by_group(df_op, group_col="cycle_run_id")

        validator = ProcessedDataValidator(physical_bounds=bounds)
        val_res = validator.validate_dataset(df_raw, df_split, dataset_id, group_col="cycle_run_id")

        proc_dir = os.path.join(self.processed_dir, dataset_id)
        os.makedirs(proc_dir, exist_ok=True)
        proc_file_parq = os.path.join(proc_dir, "processed_liu_ice.parquet")
        df_split.to_parquet(proc_file_parq, index=False)

        self._record_dataset_results(dataset_id, config, df_raw, df_split, unit_conv, miss_report, out_report, val_res, proc_file_parq)
        return val_res

    # --------------------------------------------------------------------------
    # 3. ENGINE FAULT DB (BENCHMARK STEADY-STATE TABLE)
    # --------------------------------------------------------------------------
    def process_engine_fault_db(self) -> Dict[str, Any]:
        dataset_id = "engine_fault_db"
        logger.info(f"Processing dataset: {dataset_id}")
        config = self.load_config(dataset_id)

        raw_path = os.path.join(self.base_dir, "EngineFaultDB-main", "EngineFaultDB_Final.csv")
        df_raw = pd.read_csv(raw_path)
        logger.info(f"Loaded raw {dataset_id}: shape={df_raw.shape}")

        unit_conv = UnitConverter()
        df_unit = df_raw.copy()
        if "TPS" in df_unit.columns:
            df_unit["tps_pct"] = (df_unit["TPS"] / 5.0) * 100.0
            unit_conv.conversion_log.append({"channel": "TPS", "formula": "(TPS / 5.0) * 100", "unit": "%"})
        if "MAP" in df_unit.columns:
            df_unit["manifold_pressure_bar"] = (df_unit["MAP"] / 5.0) * 1.0
            unit_conv.conversion_log.append({"channel": "MAP", "formula": "(MAP / 5.0) * 1.0", "unit": "bar"})

        df_unit = unit_conv.standardize_dataframe(df_unit, {
            "RPM": "engine_rpm",
            "Power": "engine_power_hp",
            "Force": "engine_force_n",
            "Fault": "raw_fault_code",
        })

        interim_path = os.path.join(self.interim_dir, dataset_id)
        os.makedirs(interim_path, exist_ok=True)
        df_unit.to_csv(os.path.join(interim_path, "interim_standardized.csv"), index=False)

        label_prep = LabelPreparer()
        df_unit["raw_label"] = df_unit["raw_fault_code"].astype(str)
        fault_name_map = {
            "0": "NOMINAL",
            "1": "RICH_MIXTURE",
            "2": "LEAN_MIXTURE",
            "3": "LOW_VOLTAGE_IGNITION",
        }
        df_unit["fault_category"] = df_unit["raw_label"].map(lambda x: fault_name_map.get(x, "FAULT"))
        df_unit["is_anomaly"] = (df_unit["raw_fault_code"] != 0).astype(int)

        m_handler = MissingValueHandler()
        df_imp, miss_report = m_handler.impute_forward_causal(df_unit, ["engine_rpm", "manifold_pressure_bar"])

        bounds = {"engine_rpm": [0.0, 7000.0], "manifold_pressure_bar": [0.0, 2.0]}
        out_analyzer = OutlierAnalyzer(bounds)
        df_outliers, out_report = out_analyzer.flag_outliers(df_imp, ["engine_rpm"])

        splitter = DatasetSplitter()
        df_split = splitter.split_stratified(df_outliers, stratify_col="raw_fault_code")

        validator = ProcessedDataValidator(physical_bounds=bounds)
        val_res = validator.validate_dataset(df_raw, df_split, dataset_id)

        proc_dir = os.path.join(self.processed_dir, dataset_id)
        os.makedirs(proc_dir, exist_ok=True)
        proc_file_parq = os.path.join(proc_dir, "processed_engine_fault_db.parquet")
        df_split.to_parquet(proc_file_parq, index=False)

        self._record_dataset_results(dataset_id, config, df_raw, df_split, unit_conv, miss_report, out_report, val_res, proc_file_parq)
        return val_res

    # --------------------------------------------------------------------------
    # 4. MARINE ENGINE FAULT DATA (DEGRADATION BENCHMARK)
    # --------------------------------------------------------------------------
    def process_marine_engine(self) -> Dict[str, Any]:
        dataset_id = "marine_engine"
        logger.info(f"Processing dataset: {dataset_id}")
        config = self.load_config(dataset_id)

        # Marine CSVs have variable symbols in row 0 and units in row 1 -> skiprows=[1, 2] skips symbols and units
        ref_path = os.path.join(self.base_dir, "Marine_Engine_Fault_Data", "Reference_Data.csv")
        df_ref = pd.read_csv(ref_path, skiprows=[1, 2])
        df_ref["scenario_file"] = "Reference_Data"
        df_ref["is_anomaly"] = 0
        df_ref["fault_category"] = "NOMINAL"

        # Load key scenario files across subdirectories
        sc_pattern = os.path.join(self.base_dir, "Marine_Engine_Fault_Data", "**", "*.csv")
        sc_files = [
            f for f in sorted(glob.glob(sc_pattern, recursive=True))
            if "Reference_Data" not in f and "dataset_index" not in f and "variable_dictionary" not in f
        ][:6]

        sc_dfs = [df_ref]
        for fpath in sc_files:
            fname = os.path.basename(fpath).replace(".csv", "")
            category = os.path.basename(os.path.dirname(fpath))
            try:
                sdf = pd.read_csv(fpath, skiprows=[1, 2])
                sdf["scenario_file"] = fname
                if "Anomaly State" in sdf.columns:
                    sdf["is_anomaly"] = pd.to_numeric(sdf["Anomaly State"], errors="coerce").fillna(0).astype(int)
                else:
                    sdf["is_anomaly"] = 1
                sdf["fault_category"] = category
                sc_dfs.append(sdf)
            except Exception as e:
                logger.warning(f"Error loading marine file {fpath}: {e}")

        df_raw = pd.concat(sc_dfs, ignore_index=True)
        logger.info(f"Loaded raw {dataset_id}: shape={df_raw.shape}")

        unit_conv = UnitConverter()
        df_unit = df_raw.copy()
        for i in range(1, 4):
            col_name = f"Max. In-Cylinder Press. No.{i}"
            if col_name in df_unit.columns:
                p_numeric = pd.to_numeric(df_unit[col_name], errors="coerce")
                df_unit[f"cyl_{i}_pmax_bar"] = p_numeric * 10.0
                unit_conv.conversion_log.append({"channel": col_name, "formula": "col * 10.0", "unit": "bar"})

        if "Engine Speed" in df_unit.columns:
            df_unit["engine_rpm"] = pd.to_numeric(df_unit["Engine Speed"], errors="coerce")

        m_handler = MissingValueHandler()
        df_imp, miss_report = m_handler.impute_forward_causal(df_unit, ["cyl_1_pmax_bar", "engine_rpm"])

        bounds = {"cyl_1_pmax_bar": [10.0, 250.0], "engine_rpm": [0.0, 2000.0]}
        out_analyzer = OutlierAnalyzer(bounds)
        df_outliers, out_report = out_analyzer.flag_outliers(df_imp, ["cyl_1_pmax_bar", "engine_rpm"])

        splitter = DatasetSplitter()
        df_split = splitter.split_by_group(df_outliers, group_col="scenario_file")

        validator = ProcessedDataValidator(physical_bounds=bounds)
        val_res = validator.validate_dataset(df_raw, df_split, dataset_id, group_col="scenario_file")

        proc_dir = os.path.join(self.processed_dir, dataset_id)
        os.makedirs(proc_dir, exist_ok=True)
        proc_file_parq = os.path.join(proc_dir, "processed_marine_engine.parquet")
        df_split.to_parquet(proc_file_parq, index=False)

        self._record_dataset_results(dataset_id, config, df_raw, df_split, unit_conv, miss_report, out_report, val_res, proc_file_parq)
        return val_res

    # --------------------------------------------------------------------------
    # 5. NASA C-MAPSS (TURBOFAN RUL METHODOLOGICAL BENCHMARK)
    # --------------------------------------------------------------------------
    def process_nasa_cmapss(self) -> Dict[str, Any]:
        dataset_id = "nasa_cmapss"
        logger.info(f"Processing dataset: {dataset_id}")
        config = self.load_config(dataset_id)

        raw_path = os.path.join(
            self.base_dir, "6. Turbofan Engine Degradation Simulation Data Set", "CMAPSSData", "train_FD001.txt"
        )
        col_names = ["unit_number", "time_cycles", "setting_1", "setting_2", "setting_3"] + [f"s{i}" for i in range(1, 22)]
        df_raw = pd.read_csv(raw_path, sep=r"\s+", header=None, names=col_names)
        logger.info(f"Loaded raw {dataset_id}: shape={df_raw.shape}")

        unit_conv = UnitConverter()
        df_unit = df_raw.copy()
        df_unit = unit_conv.rankine_to_celsius(df_unit, "s2", "t24_c")
        df_unit = unit_conv.rankine_to_celsius(df_unit, "s3", "t30_c")
        df_unit = unit_conv.rankine_to_celsius(df_unit, "s4", "t50_c")
        df_unit = unit_conv.psi_to_bar(df_unit, "s7", "p30_bar")
        df_unit["fan_rpm"] = df_unit["s8"]
        df_unit["core_rpm"] = df_unit["s9"]

        label_prep = LabelPreparer()
        df_rul = label_prep.compute_piecewise_linear_rul(df_unit, group_col="unit_number", time_col="time_cycles", max_rul=125.0)
        df_rul["is_anomaly"] = (df_rul["rul_cycles"] < 30.0).astype(int)
        df_rul["fault_category"] = np.where(df_rul["rul_cycles"] < 30.0, "CRITICAL_DEGRADATION", "NORMAL_AGING")

        m_handler = MissingValueHandler()
        df_imp, miss_report = m_handler.impute_forward_causal(df_rul, ["t24_c", "t30_c", "p30_bar"])

        bounds = {"t24_c": [100.0, 700.0], "t30_c": [400.0, 1200.0], "p30_bar": [5.0, 40.0]}
        out_analyzer = OutlierAnalyzer(bounds)
        df_outliers, out_report = out_analyzer.flag_outliers(df_imp, ["t24_c", "p30_bar"])

        splitter = DatasetSplitter()
        df_split = splitter.split_by_group(df_outliers, group_col="unit_number")

        validator = ProcessedDataValidator(physical_bounds=bounds)
        val_res = validator.validate_dataset(df_raw, df_split, dataset_id, group_col="unit_number")

        proc_dir = os.path.join(self.processed_dir, dataset_id)
        os.makedirs(proc_dir, exist_ok=True)
        proc_file_parq = os.path.join(proc_dir, "processed_nasa_cmapss.parquet")
        df_split.to_parquet(proc_file_parq, index=False)

        self._record_dataset_results(dataset_id, config, df_raw, df_split, unit_conv, miss_report, out_report, val_res, proc_file_parq)
        return val_res

    # --------------------------------------------------------------------------
    # 6. ALFA UAV AUTONOMOUS FLIGHT DATASET (FLIGHT DYNAMICS BENCHMARK)
    # --------------------------------------------------------------------------
    def process_alfa_uav(self) -> Dict[str, Any]:
        dataset_id = "alfa_uav"
        logger.info(f"Processing dataset: {dataset_id}")
        config = self.load_config(dataset_id)

        alfa_dirs = sorted(glob.glob(os.path.join(self.base_dir, "ALFA dataset", "processed", "*")))[:8]
        flight_dfs = []
        for fdir in alfa_dirs:
            flight_name = os.path.basename(fdir)
            imu_files = glob.glob(os.path.join(fdir, "*imu-data.csv"))
            if not imu_files:
                continue
            try:
                sdf = pd.read_csv(imu_files[0]).iloc[::10].copy()
                sdf["flight_sequence_id"] = flight_name
                sdf["is_anomaly"] = 1 if "engine_failure" in flight_name else 0
                sdf["fault_category"] = "IN_FLIGHT_ENGINE_FAILURE" if "engine_failure" in flight_name else "NOMINAL_FLIGHT"
                flight_dfs.append(sdf)
            except Exception as e:
                logger.warning(f"Error loading ALFA flight {flight_name}: {e}")

        df_raw = pd.concat(flight_dfs, ignore_index=True)
        logger.info(f"Loaded raw {dataset_id}: shape={df_raw.shape}")

        unit_conv = UnitConverter()
        df_unit = df_raw.copy()

        ax = "field.linear_acceleration.x"
        ay = "field.linear_acceleration.y"
        az = "field.linear_acceleration.z"
        if ax in df_unit.columns and ay in df_unit.columns and az in df_unit.columns:
            df_unit["imu_accel_norm_g"] = np.sqrt(
                pd.to_numeric(df_unit[ax], errors="coerce")**2 +
                pd.to_numeric(df_unit[ay], errors="coerce")**2 +
                pd.to_numeric(df_unit[az], errors="coerce")**2
            ) / 9.80665
            unit_conv.conversion_log.append({
                "channel": "field.linear_acceleration.xyz",
                "formula": "sqrt(ax^2+ay^2+az^2)/9.80665",
                "unit": "g",
            })

        # Process timestamp from %time nanoseconds to elapsed seconds
        if "%time" in df_unit.columns:
            ts_proc = TimestampProcessor(time_column="%time", time_unit="nanoseconds")
            df_unit, _ = ts_proc.process_timestamp(df_unit)

        op_classifier = OperatingConditionClassifier()
        df_op = op_classifier.classify_flight_phase(df_unit)

        m_handler = MissingValueHandler()
        df_imp, miss_report = m_handler.impute_forward_causal(df_op, ["imu_accel_norm_g"])

        bounds = {"imu_accel_norm_g": [0.0, 10.0]}
        out_analyzer = OutlierAnalyzer(bounds)
        df_outliers, out_report = out_analyzer.flag_outliers(df_imp, ["imu_accel_norm_g"])

        splitter = DatasetSplitter()
        df_split = splitter.split_by_group(df_outliers, group_col="flight_sequence_id")

        validator = ProcessedDataValidator(physical_bounds=bounds)
        val_res = validator.validate_dataset(df_raw, df_split, dataset_id, group_col="flight_sequence_id")

        proc_dir = os.path.join(self.processed_dir, dataset_id)
        os.makedirs(proc_dir, exist_ok=True)
        proc_file_parq = os.path.join(proc_dir, "processed_alfa_uav.parquet")
        df_split.to_parquet(proc_file_parq, index=False)

        self._record_dataset_results(dataset_id, config, df_raw, df_split, unit_conv, miss_report, out_report, val_res, proc_file_parq)
        return val_res

    # --------------------------------------------------------------------------
    # 7. NGAFID FLEET TELEMETRY DATASET
    # --------------------------------------------------------------------------
    def process_ngafid_fleet(self) -> Dict[str, Any]:
        dataset_id = "ngafid_fleet"
        logger.info(f"Processing dataset: {dataset_id}")
        config = self.load_config(dataset_id)

        parquet_files = sorted(glob.glob(os.path.join(self.base_dir, "all_flights", "one_parq", "*.parquet")))[:6]
        flight_dfs = []
        for idx, fpath in enumerate(parquet_files):
            fname = os.path.basename(fpath).replace(".parquet", "")
            try:
                sdf = pd.read_parquet(fpath).iloc[::5].copy()
                sdf["flight_id"] = fname
                flight_dfs.append(sdf)
            except Exception as e:
                logger.warning(f"Error loading NGAFID file {fpath}: {e}")

        df_raw = pd.concat(flight_dfs, ignore_index=True)
        logger.info(f"Loaded raw {dataset_id}: shape={df_raw.shape}")

        unit_conv = UnitConverter()
        df_unit = df_raw.copy()

        for i in range(1, 5):
            if f"E1 CHT{i}" in df_unit.columns:
                df_unit = unit_conv.fahrenheit_to_celsius(df_unit, f"E1 CHT{i}", f"cht_{i}_c")
            if f"E1 EGT{i}" in df_unit.columns:
                df_unit = unit_conv.fahrenheit_to_celsius(df_unit, f"E1 EGT{i}", f"egt_{i}_c")

        if "E1 OilP" in df_unit.columns:
            df_unit = unit_conv.psi_to_bar(df_unit, "E1 OilP", "oil_pressure_bar")
        if "E1 OilT" in df_unit.columns:
            df_unit = unit_conv.fahrenheit_to_celsius(df_unit, "E1 OilT", "oil_temperature_c")
        if "E1 FFlow" in df_unit.columns:
            df_unit = unit_conv.gph_to_lph(df_unit, "E1 FFlow", "fuel_flow_lph")
        if "E1 RPM" in df_unit.columns:
            df_unit["engine_rpm"] = df_unit["E1 RPM"]

        m_handler = MissingValueHandler()
        df_imp, miss_report = m_handler.impute_forward_causal(
            df_unit, ["engine_rpm", "cht_1_c", "oil_pressure_bar", "oil_temperature_c"], add_indicator=True
        )

        bounds = {
            "engine_rpm": [0.0, 3500.0],
            "cht_1_c": [0.0, 260.0],
            "oil_pressure_bar": [0.0, 8.0],
            "oil_temperature_c": [0.0, 140.0],
        }
        out_analyzer = OutlierAnalyzer(bounds)
        df_outliers, out_report = out_analyzer.flag_outliers(df_imp, ["engine_rpm", "cht_1_c", "oil_pressure_bar"])

        sig_filter = SignalFilter()
        df_filtered = sig_filter.causal_exponential_moving_average(df_outliers, ["oil_pressure_bar"], alpha=0.2)

        op_classifier = OperatingConditionClassifier()
        df_op = op_classifier.classify_load_regime(df_filtered, rpm_col="engine_rpm")
        df_op = op_classifier.classify_flight_phase(df_op, rpm_col="engine_rpm", altitude_col="AltMSL" if "AltMSL" in df_op.columns else None)

        df_op["is_anomaly"] = 0
        df_op["fault_category"] = "NOMINAL_FLIGHT"

        splitter = DatasetSplitter()
        df_split = splitter.split_by_group(df_op, group_col="flight_id")

        validator = ProcessedDataValidator(physical_bounds=bounds)
        val_res = validator.validate_dataset(df_raw, df_split, dataset_id, group_col="flight_id")

        proc_dir = os.path.join(self.processed_dir, dataset_id)
        os.makedirs(proc_dir, exist_ok=True)
        proc_file_parq = os.path.join(proc_dir, "processed_ngafid_fleet.parquet")
        df_split.to_parquet(proc_file_parq, index=False)

        self._record_dataset_results(dataset_id, config, df_raw, df_split, unit_conv, miss_report, out_report, val_res, proc_file_parq)
        return val_res

    # --------------------------------------------------------------------------
    # MANIFEST COMPILATION AND EXPORT
    # --------------------------------------------------------------------------
    def _record_dataset_results(
        self,
        dataset_id: str,
        config: Dict[str, Any],
        df_raw: pd.DataFrame,
        df_proc: pd.DataFrame,
        unit_conv: UnitConverter,
        miss_report: Dict[str, Any],
        out_report: Dict[str, Any],
        val_res: Dict[str, Any],
        proc_filepath: str,
    ):
        self.config_records.append({
            "dataset_id": dataset_id,
            "dataset_name": config.get("dataset_name", dataset_id),
            "evidentiary_tier": config.get("evidentiary_tier", "TIER_UNKNOWN"),
            "nominal_sampling_rate_hz": config.get("nominal_sampling_rate_hz", 1.0),
            "grouping_key": config.get("grouping_key", "none"),
            "timestamp_column": config.get("timestamp_column", "timestamp"),
        })

        for rec in unit_conv.conversion_log:
            self.unit_conversion_records.append({
                "dataset_id": dataset_id,
                "channel": rec.get("channel"),
                "formula": rec.get("formula"),
                "target_unit": rec.get("unit"),
            })

        for col, stats in miss_report.items():
            self.missingness_records.append({
                "dataset_id": dataset_id,
                "channel": col,
                "missing_before_pct": stats.get("missing_before_pct", 0.0),
                "imputed_count": stats.get("imputed_count", 0),
                "unimputed_count": stats.get("unimputed_count", 0),
            })

        for col, stats in out_report.items():
            self.outlier_records.append({
                "dataset_id": dataset_id,
                "channel": col,
                "outlier_count": stats.get("outlier_count", 0),
                "outlier_pct": stats.get("outlier_pct", 0.0),
                "min_val": stats.get("min_val", 0.0),
                "max_val": stats.get("max_val", 0.0),
            })

        file_size_mb = os.path.getsize(proc_filepath) / (1024 * 1024) if os.path.exists(proc_filepath) else 0.0
        self.processed_dataset_records.append({
            "dataset_id": dataset_id,
            "processed_file_path": proc_filepath,
            "raw_record_count": len(df_raw),
            "processed_record_count": len(df_proc),
            "column_count": len(df_proc.columns),
            "file_size_mb": round(file_size_mb, 2),
            "validation_status": val_res.get("status", "UNKNOWN"),
        })

        for col in df_proc.columns:
            origin = "raw" if col in df_raw.columns else "derived_standardized"
            self.feature_source_records.append({
                "dataset_id": dataset_id,
                "column_name": col,
                "origin": origin,
                "dtype": str(df_proc[col].dtype),
            })

        part_counts = df_proc["split_partition"].value_counts().to_dict() if "split_partition" in df_proc.columns else {}
        self.data_split_records.append({
            "dataset_id": dataset_id,
            "train_count": part_counts.get("train", 0),
            "val_count": part_counts.get("val", 0),
            "test_count": part_counts.get("test", 0),
            "leakage_free": val_res.get("leakage_free", True),
        })

        self.execution_records.append({
            "dataset_id": dataset_id,
            "status": "SUCCESS",
            "retention_pct": val_res.get("retention_percentage", 100.0),
            "overall_missing_pct": val_res.get("overall_missing_percentage", 0.0),
        })

    def export_all_manifests(self):
        """Exports the 9 official Phase 3 manifests."""
        logger.info("Exporting all 9 Phase 3 manifests to data/manifests/")

        pd.DataFrame(self.config_records).to_csv(
            os.path.join(self.manifest_dir, "preprocessing_config_registry.csv"), index=False
        )

        pd.DataFrame(self.unit_conversion_records).to_csv(
            os.path.join(self.manifest_dir, "unit_conversion_registry.csv"), index=False
        )

        pd.DataFrame(self.missingness_records).to_csv(
            os.path.join(self.manifest_dir, "missingness_report.csv"), index=False
        )

        pd.DataFrame(self.outlier_records).to_csv(
            os.path.join(self.manifest_dir, "outlier_investigation_registry.csv"), index=False
        )

        exclusion_data = [
            {"dataset_id": rec["dataset_id"], "excluded_rows": 0, "exclusion_reason": "NONE_AUDITED_RETENTION"}
            for rec in self.processed_dataset_records
        ]
        pd.DataFrame(exclusion_data).to_csv(
            os.path.join(self.manifest_dir, "processing_exclusion_registry.csv"), index=False
        )

        pd.DataFrame(self.processed_dataset_records).to_csv(
            os.path.join(self.manifest_dir, "processed_dataset_registry.csv"), index=False
        )

        pd.DataFrame(self.feature_source_records).to_csv(
            os.path.join(self.manifest_dir, "feature_source_registry.csv"), index=False
        )

        pd.DataFrame(self.data_split_records).to_csv(
            os.path.join(self.manifest_dir, "data_split_registry.csv"), index=False
        )

        pd.DataFrame(self.execution_records).to_csv(
            os.path.join(self.manifest_dir, "processing_execution_registry.csv"), index=False
        )
        logger.info("Successfully exported all 9 Phase 3 manifests.")

    def run_all(self) -> Dict[str, Any]:
        """Executes preprocessing across all verified physical datasets."""
        results = {}
        results["root_engine_dataset"] = self.process_root_engine_dataset()
        results["liu_ice"] = self.process_liu_ice()
        results["engine_fault_db"] = self.process_engine_fault_db()
        results["marine_engine"] = self.process_marine_engine()
        results["nasa_cmapss"] = self.process_nasa_cmapss()
        results["alfa_uav"] = self.process_alfa_uav()
        results["ngafid_fleet"] = self.process_ngafid_fleet()

        self.export_all_manifests()
        return results


if __name__ == "__main__":
    pipeline = PreprocessingPipeline()
    results = pipeline.run_all()
    print("Execution complete. Results summary:")
    for d_id, res in results.items():
        print(f"  {d_id}: status={res.get('status')}, records={res.get('processed_record_count')}, leakage_free={res.get('leakage_free')}")
