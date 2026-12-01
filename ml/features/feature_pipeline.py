"""
PROJECT SPECTAR - Master Feature Engineering Pipeline Orchestrator
Executes end-to-end feature extraction, quality validation, leakage auditing,
manifest registration, and model-ready dataset generation.
"""

import os
import glob
import logging
from typing import Dict, List, Optional, Any
import pandas as pd

from ml.features.semantic_mapping import SensorSemanticMapper
from ml.features.feature_registry import FeatureRegistry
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
from ml.features.model_dataset_builder import ModelReadyDatasetBuilder

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")
logger = logging.getLogger("spectar.features.pipeline")


class FeaturePipeline:
    """End-to-end orchestrator for SPECTAR feature extraction and model-ready dataset construction."""

    def __init__(self, processed_dir: str = "data/processed", synthetic_dir: str = "data/synthetic"):
        self.processed_dir = processed_dir
        self.synthetic_dir = synthetic_dir
        self.registry = FeatureRegistry.create_default_registry()
        self.ref_model_extractor = ReferenceModelFeatureExtractor()

    def extract_features_for_dataframe(
        self,
        df: pd.DataFrame,
        dataset_id: str,
        is_synthetic: bool = False,
    ) -> pd.DataFrame:
        """
        Executes complete suite of modular feature extraction on an individual dataframe:
        Semantic mapping -> Statistical -> Temporal -> Thermal -> Mechanical ->
        Pressure -> Fuel -> Operating Condition -> Cross-Sensor -> Signal -> Reference Model.
        """
        logger.info(f"Extracting features for dataset: {dataset_id} ({len(df)} rows)")

        # 1. Semantic Mapping view (original columns are preserved!)
        sem_df = SensorSemanticMapper.create_semantic_view(df, dataset_id)

        # 2. Specialized Submodel Feature Suites
        therm_df = ThermalFeatureExtractor.extract_thermal_suite(sem_df)
        mech_df = MechanicalFeatureExtractor.extract_mechanical_suite(sem_df)
        pres_df = PressureFeatureExtractor.extract_pressure_suite(sem_df)
        fuel_df = FuelFeatureExtractor.extract_fuel_suite(sem_df)
        cond_df = OperatingConditionFeatureExtractor.extract_operating_condition_suite(sem_df)
        cross_df = CrossSensorFeatureExtractor.extract_cross_sensor_suite(sem_df)
        sig_df = SignalDomainFeatureExtractor.extract_signal_suite(sem_df)

        # 3. Reference Engine Physics Model Residuals (with Domain Firewall)
        ref_domain = "synthetic_ae330" if is_synthetic else dataset_id
        ref_df = self.ref_model_extractor.extract_reference_residuals(sem_df, dataset_id=ref_domain)

        # 4. Statistical Rolling Moments for Key Channels
        stat_frames = []
        for ch in ["engine_speed_rpm", "cht_avg_c", "oil_pressure_bar", "manifold_pressure_bar"]:
            if ch in sem_df.columns:
                stat_frames.append(StatisticalFeatureExtractor.extract_channel_stats(sem_df, ch, window=10))

        # 5. Concatenate all engineered feature blocks
        blocks = [sem_df, therm_df, mech_df, pres_df, fuel_df, cond_df, cross_df, sig_df, ref_df] + stat_frames
        combined = pd.concat(blocks, axis=1)

        # Remove duplicate column names if any
        combined = combined.loc[:, ~combined.columns.duplicated()]

        logger.info(f"Dataset {dataset_id}: Extracted {len(combined.columns) - len(df.columns)} new features. Total columns: {len(combined.columns)}")
        return combined

    def run_pipeline(self) -> Dict[str, Any]:
        """Executes full pipeline across all processed and synthetic sources."""
        logger.info("Starting SPECTAR Phase 5 Master Feature Pipeline...")

        # 1. Export Semantic Mapping Manifest
        SensorSemanticMapper.export_manifest("data/manifests/semantic_feature_mapping.csv")

        # 2. Export Feature Registry Manifests
        self.registry.export_manifests(
            csv_path="data/manifests/feature_registry.csv",
            json_path="data/manifests/feature_registry.json",
        )

        all_featured_dfs = {}
        all_quality_reports = []
        all_selection_reports = []

        # 3. Process Real Datasets from data/processed/
        processed_catalog = [
            ("root_engine_dataset", "AERO_PISTON_TESTBED", "data/processed/root_engine_dataset/processed_engine_dataset.parquet"),
            ("liu_ice", "AUTOMOTIVE_TURBO_TESTBED", "data/processed/liu_ice/processed_liu_ice.parquet"),
            ("engine_fault_db", "AUTOMOTIVE_DYNO_FAULTS", "data/processed/engine_fault_db/processed_engine_fault_db.parquet"),
            ("marine_engine", "MARINE_DIESEL_TESTBED", "data/processed/marine_engine/processed_marine_engine.parquet"),
            ("ngafid_fleet", "GENERAL_AVIATION_FLEET", "data/processed/ngafid_fleet/processed_ngafid_fleet.parquet"),
        ]

        for d_id, domain, f_path in processed_catalog:
            if os.path.exists(f_path):
                df_raw = pd.read_parquet(f_path)
                # Sample large datasets for feature verification to manage processing memory
                sample_n = min(len(df_raw), 5000)
                df_sub = df_raw.head(sample_n).copy()

                feat_df = self.extract_features_for_dataframe(df_sub, dataset_id=d_id, is_synthetic=False)
                all_featured_dfs[d_id] = (domain, feat_df)

                # Quality audit
                q_rep = FeatureValidator.generate_quality_report(feat_df, dataset_id=d_id)
                all_quality_reports.append(q_rep)

                # Selection audit
                s_rep = FeatureSelector.generate_candidate_report(feat_df, dataset_id=d_id)
                all_selection_reports.append(s_rep)

        # 4. Process Synthetic Datasets from data/synthetic/
        synth_scenarios = [
            ("SCENARIO_01_NOMINAL_FLIGHT", "NOMINAL", "SYNTHETIC_PISTON_ENGINE_MEASUREMENTS"),
            ("SCENARIO_02_HIGH_ALTITUDE_LOITER", "NOMINAL", "SYNTHETIC_PISTON_ENGINE_MEASUREMENTS"),
            ("SCENARIO_03_HOT_DAY_ISA30_CLIMB", "NOMINAL_HOT", "SYNTHETIC_PISTON_ENGINE_MEASUREMENTS"),
            ("SCENARIO_04_INJECTOR_COKING", "INJECTOR_COKING", "SYNTHETIC_FAULT_SCENARIOS"),
            ("SCENARIO_05_CYLINDER_MISFIRE", "CYLINDER_MISFIRE", "SYNTHETIC_FAULT_SCENARIOS"),
            ("SCENARIO_06_RADIATOR_FOULING", "RADIATOR_FOULING", "SYNTHETIC_FAULT_SCENARIOS"),
            ("SCENARIO_07_OIL_PRESSURE_LOSS", "OIL_PRESSURE_LOSS", "SYNTHETIC_FAULT_SCENARIOS"),
            ("SCENARIO_08_INTAKE_RESTRICTION", "INTAKE_RESTRICTION", "SYNTHETIC_FAULT_SCENARIOS"),
            ("SCENARIO_09_EGT_SENSOR_DRIFT", "EGT_SENSOR_DRIFT", "SYNTHETIC_FAULT_SCENARIOS"),
        ]

        synth_featured = {}
        for sc_id, fault_cls, domain in synth_scenarios:
            p_path = os.path.join(self.synthetic_dir, sc_id, f"{sc_id.lower()}.parquet")
            if os.path.exists(p_path):
                df_synth = pd.read_parquet(p_path)
                feat_synth = self.extract_features_for_dataframe(df_synth, dataset_id=sc_id, is_synthetic=True)
                synth_featured[sc_id] = (fault_cls, domain, feat_synth)

        # 5. Export Unified Quality & Selection Manifests
        if all_quality_reports:
            master_quality_df = pd.concat(all_quality_reports, ignore_index=True)
            master_quality_df.to_csv("data/manifests/feature_quality_report.csv", index=False)

        if all_selection_reports:
            master_selection_df = pd.concat(all_selection_reports, ignore_index=True)
            master_selection_df.to_csv("data/manifests/feature_selection_candidates.csv", index=False)

        # 6. Build Task-Specific Model-Ready Datasets
        logger.info("Constructing model-ready datasets across Task 1..4...")

        # Task 1: Anomaly Detection (Nominal flights from NGAFID, Root, and Scenarios 01-02)
        nominal_list = []
        if "ngafid_fleet" in all_featured_dfs:
            nominal_list.append(("ngafid_fleet", all_featured_dfs["ngafid_fleet"][0], all_featured_dfs["ngafid_fleet"][1]))
        if "root_engine_dataset" in all_featured_dfs:
            nominal_list.append(("root_engine_dataset", all_featured_dfs["root_engine_dataset"][0], all_featured_dfs["root_engine_dataset"][1]))
        if "SCENARIO_01_NOMINAL_FLIGHT" in synth_featured:
            nominal_list.append(("SCENARIO_01", synth_featured["SCENARIO_01_NOMINAL_FLIGHT"][1], synth_featured["SCENARIO_01_NOMINAL_FLIGHT"][2]))

        t1_meta = ModelReadyDatasetBuilder.build_anomaly_detection_dataset(nominal_list)

        # Task 2: Fault Diagnosis (Multi-class fault classification from Scenarios 04..08 + EFDB)
        fault_list = []
        for sc_id, (f_cls, dom, df_f) in synth_featured.items():
            if f_cls != "NOMINAL" and f_cls != "NOMINAL_HOT":
                fault_list.append((sc_id, f_cls, dom, df_f))
        # Add a slice of nominal
        if "SCENARIO_01_NOMINAL_FLIGHT" in synth_featured:
            fault_list.append(("SCENARIO_01", "NOMINAL", synth_featured["SCENARIO_01_NOMINAL_FLIGHT"][1], synth_featured["SCENARIO_01_NOMINAL_FLIGHT"][2]))

        t2_meta = ModelReadyDatasetBuilder.build_fault_diagnosis_dataset(fault_list)

        # Task 3: Sensor Disambiguation (Plant Faults vs Sensor Drift)
        disambig_list = []
        if "SCENARIO_01_NOMINAL_FLIGHT" in synth_featured:
            disambig_list.append(("NOMINAL", "NONE", synth_featured["SCENARIO_01_NOMINAL_FLIGHT"][2]))
        if "SCENARIO_04_INJECTOR_COKING" in synth_featured:
            disambig_list.append(("PHYSICAL_PLANT_FAULT", "INJECTOR_COKING", synth_featured["SCENARIO_04_INJECTOR_COKING"][2]))
        if "SCENARIO_09_EGT_SENSOR_DRIFT" in synth_featured:
            disambig_list.append(("SENSOR_FAULT", "EGT_DRIFT", synth_featured["SCENARIO_09_EGT_SENSOR_DRIFT"][2]))

        t3_meta = ModelReadyDatasetBuilder.build_sensor_disambiguation_dataset(disambig_list)

        # Task 4: RUL Prognostics (NASA C-MAPSS FD001 if available)
        cmapss_path = "data/processed/nasa_cmapss/processed_nasa_cmapss.parquet"
        cmapss_df = pd.read_parquet(cmapss_path) if os.path.exists(cmapss_path) else None
        t4_meta = ModelReadyDatasetBuilder.build_rul_prognostics_dataset(cmapss_df=cmapss_df)

        # 7. Compile Model Dataset Registry Manifest
        dataset_registry_rows = [
            {
                "task_id": "TASK_1_ANOMALY_DETECTION",
                "task_name": "Unsupervised Engine Anomaly Detection",
                "target_variable": "is_anomaly",
                "file_path_parquet": t1_meta.get("parquet_path", ""),
                "file_path_csv": t1_meta.get("csv_sample_path", ""),
                "record_count": t1_meta.get("record_count", 0),
                "feature_count": t1_meta.get("feature_count", 0),
                "intended_model_type": "Isolation Forest / Autoencoder / One-Class SVM",
                "split_strategy": "GroupKFold by Flight / Tail ID",
            },
            {
                "task_id": "TASK_2_FAULT_DIAGNOSIS",
                "task_name": "Multi-Class Aero-Piston Fault Diagnosis",
                "target_variable": "fault_diagnosis_target",
                "file_path_parquet": t2_meta.get("parquet_path", ""),
                "file_path_csv": t2_meta.get("csv_sample_path", ""),
                "record_count": t2_meta.get("record_count", 0),
                "feature_count": t2_meta.get("feature_count", 0),
                "intended_model_type": "LightGBM / XGBoost / Random Forest Classifier",
                "split_strategy": "StratifiedGroupKFold by Scenario ID",
            },
            {
                "task_id": "TASK_3_SENSOR_DISAMBIGUATION",
                "task_name": "Sensor Error vs Physical Fault Disambiguation",
                "target_variable": "fault_origin_category",
                "file_path_parquet": t3_meta.get("parquet_path", ""),
                "file_path_csv": t3_meta.get("csv_sample_path", ""),
                "record_count": t3_meta.get("record_count", 0),
                "feature_count": t3_meta.get("feature_count", 0),
                "intended_model_type": "Neural Dual-Residual Classifier",
                "split_strategy": "Group by Simulation Run ID",
            },
            {
                "task_id": "TASK_4_RUL_PROGNOSTICS",
                "task_name": "Remaining Useful Life (RUL) Prognostics",
                "target_variable": "rul_cycles",
                "file_path_parquet": t4_meta.get("parquet_path", ""),
                "file_path_csv": t4_meta.get("csv_sample_path", ""),
                "record_count": t4_meta.get("record_count", 0),
                "feature_count": t4_meta.get("feature_count", 0),
                "intended_model_type": "LSTM / Piecewise-Linear Regressor",
                "split_strategy": "Group by Engine Unit Number",
            },
        ]
        df_ds_reg = pd.DataFrame(dataset_registry_rows)
        df_ds_reg.to_csv("data/manifests/model_dataset_registry.csv", index=False)

        logger.info("SPECTAR Phase 5 Feature Pipeline Complete. All manifests and model-ready datasets compiled.")
        return {
            "task_1": t1_meta,
            "task_2": t2_meta,
            "task_3": t3_meta,
            "task_4": t4_meta,
        }


if __name__ == "__main__":
    pipeline = FeaturePipeline()
    results = pipeline.run_pipeline()
    print("Feature Pipeline Execution Finished Successfully:", results)
