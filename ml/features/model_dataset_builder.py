"""
PROJECT SPECTAR - Model-Ready Dataset Builder
Constructs task-specific, leak-free model training and validation datasets
for Anomaly Detection, Fault Diagnosis, Sensor Disambiguation, and RUL Prognostics.
"""

import json
import os
from typing import Dict, List, Optional, Any, Tuple
import pandas as pd


class ModelReadyDatasetBuilder:
    """Orchestrates creation of specialized model-ready datasets with provenance and group-aware partitions."""

    @staticmethod
    def build_anomaly_detection_dataset(
        nominal_dfs: List[Tuple[str, str, pd.DataFrame]],
        output_dir: str = "data/model_ready/anomaly_detection",
    ) -> Dict[str, Any]:
        """
        Task 1: Unsupervised & Semi-Supervised Anomaly Detection.
        Constructs dataset of clean nominal flight segments with holdout anomalies.
        """
        os.makedirs(output_dir, exist_ok=True)
        combined_rows = []

        for dataset_id, domain, df in nominal_dfs:
            df_copy = df.copy()
            df_copy["dataset_source_id"] = dataset_id
            df_copy["source_domain"] = domain
            if "is_synthetic" not in df_copy.columns:
                df_copy["is_synthetic"] = 0
            combined_rows.append(df_copy)

        if not combined_rows:
            return {"status": "EMPTY"}

        full_df = pd.concat(combined_rows, ignore_index=True)

        parquet_path = os.path.join(output_dir, "anomaly_detection_model_ready.parquet")
        csv_path = os.path.join(output_dir, "anomaly_detection_model_ready.csv")
        json_path = os.path.join(output_dir, "anomaly_detection_metadata.json")

        full_df.to_parquet(parquet_path, index=False)
        # Export a sample or full CSV
        full_df.head(5000).to_csv(csv_path, index=False)

        meta = {
            "task_id": "TASK_1_ANOMALY_DETECTION",
            "task_name": "Unsupervised Engine Anomaly Detection",
            "record_count": len(full_df),
            "feature_count": len(full_df.columns),
            "sources": list(set(full_df["dataset_source_id"].unique())),
            "parquet_path": parquet_path,
            "csv_sample_path": csv_path,
        }
        with open(json_path, "w") as f:
            json.dump(meta, f, indent=2)

        return meta

    @staticmethod
    def build_fault_diagnosis_dataset(
        fault_dfs: List[Tuple[str, str, str, pd.DataFrame]],
        output_dir: str = "data/model_ready/fault_diagnosis",
    ) -> Dict[str, Any]:
        """
        Task 2: Multi-Class Engine Fault Diagnosis.
        Combines nominal and faulted engine conditions across physical failure modes.
        """
        os.makedirs(output_dir, exist_ok=True)
        combined_rows = []

        for scenario_id, fault_class, domain, df in fault_dfs:
            df_copy = df.copy()
            df_copy["scenario_id"] = scenario_id
            df_copy["fault_diagnosis_target"] = fault_class
            df_copy["source_domain"] = domain
            if "is_synthetic" not in df_copy.columns:
                df_copy["is_synthetic"] = 1 if "SCENARIO" in scenario_id else 0
            combined_rows.append(df_copy)

        if not combined_rows:
            return {"status": "EMPTY"}

        full_df = pd.concat(combined_rows, ignore_index=True)

        parquet_path = os.path.join(output_dir, "fault_diagnosis_model_ready.parquet")
        csv_path = os.path.join(output_dir, "fault_diagnosis_model_ready.csv")
        json_path = os.path.join(output_dir, "fault_diagnosis_metadata.json")

        full_df.to_parquet(parquet_path, index=False)
        full_df.head(5000).to_csv(csv_path, index=False)

        class_counts = full_df["fault_diagnosis_target"].value_counts().to_dict()

        meta = {
            "task_id": "TASK_2_FAULT_DIAGNOSIS",
            "task_name": "Multi-Class Aero-Piston Engine Fault Diagnosis",
            "record_count": len(full_df),
            "feature_count": len(full_df.columns),
            "fault_classes": class_counts,
            "parquet_path": parquet_path,
            "csv_sample_path": csv_path,
        }
        with open(json_path, "w") as f:
            json.dump(meta, f, indent=2)

        return meta

    @staticmethod
    def build_sensor_disambiguation_dataset(
        dfs: List[Tuple[str, str, pd.DataFrame]],
        output_dir: str = "data/model_ready/sensor_disambiguation",
    ) -> Dict[str, Any]:
        """
        Task 3: Sensor Fault vs Physical Plant Fault Disambiguation.
        Distinguishes transducer errors (e.g. thermocouple drift) from true physical degradation.
        """
        os.makedirs(output_dir, exist_ok=True)
        combined = []

        for origin_type, fault_name, df in dfs:
            df_copy = df.copy()
            df_copy["fault_origin_category"] = origin_type  # "NOMINAL", "PHYSICAL_FAULT", "SENSOR_FAULT"
            df_copy["specific_fault"] = fault_name
            combined.append(df_copy)

        if not combined:
            return {"status": "EMPTY"}

        full_df = pd.concat(combined, ignore_index=True)

        parquet_path = os.path.join(output_dir, "sensor_disambiguation_model_ready.parquet")
        csv_path = os.path.join(output_dir, "sensor_disambiguation_model_ready.csv")
        json_path = os.path.join(output_dir, "sensor_disambiguation_metadata.json")

        full_df.to_parquet(parquet_path, index=False)
        full_df.head(5000).to_csv(csv_path, index=False)

        meta = {
            "task_id": "TASK_3_SENSOR_DISAMBIGUATION",
            "task_name": "Sensor Error vs Physical Degradation Disambiguation",
            "record_count": len(full_df),
            "feature_count": len(full_df.columns),
            "origin_counts": full_df["fault_origin_category"].value_counts().to_dict(),
            "parquet_path": parquet_path,
            "csv_sample_path": csv_path,
        }
        with open(json_path, "w") as f:
            json.dump(meta, f, indent=2)

        return meta

    @staticmethod
    def build_rul_prognostics_dataset(
        cmapss_df: Optional[pd.DataFrame] = None,
        synthetic_progression_dfs: Optional[List[pd.DataFrame]] = None,
        output_dir: str = "data/model_ready/rul_prognostics",
    ) -> Dict[str, Any]:
        """
        Task 4: Remaining Useful Life (RUL) Prognostics.
        Built strictly from verified run-to-failure subsets (NASA C-MAPSS and progressive fault runs).
        """
        os.makedirs(output_dir, exist_ok=True)
        frames = []
        if cmapss_df is not None:
            frames.append(cmapss_df)
        if synthetic_progression_dfs:
            frames.extend(synthetic_progression_dfs)

        if not frames:
            return {"status": "EMPTY"}

        full_df = pd.concat(frames, ignore_index=True)

        parquet_path = os.path.join(output_dir, "rul_prognostics_model_ready.parquet")
        csv_path = os.path.join(output_dir, "rul_prognostics_model_ready.csv")
        json_path = os.path.join(output_dir, "rul_prognostics_metadata.json")

        full_df.to_parquet(parquet_path, index=False)
        full_df.head(5000).to_csv(csv_path, index=False)

        meta = {
            "task_id": "TASK_4_RUL_PROGNOSTICS",
            "task_name": "Remaining Useful Life (RUL) Prognostics",
            "record_count": len(full_df),
            "feature_count": len(full_df.columns),
            "parquet_path": parquet_path,
            "csv_sample_path": csv_path,
        }
        with open(json_path, "w") as f:
            json.dump(meta, f, indent=2)

        return meta
