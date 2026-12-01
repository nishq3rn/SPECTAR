"""
PROJECT SPECTAR - Experiment Logger & Reproducibility Tracker
Records deterministic training executions, hyperparameter configs, and evaluation metrics.
"""

from dataclasses import dataclass, asdict
import json
import os
import time
from typing import Dict, List, Optional, Any
import pandas as pd


@dataclass
class ExperimentRecord:
    """Complete engineering trace of an ML training run."""
    experiment_id: str
    timestamp_utc: str
    task_name: str
    dataset_id: str
    source_domain: str
    algorithm: str
    feature_count: int
    training_sample_count: int
    validation_sample_count: int
    test_sample_count: int
    random_seed: int
    hyperparameters: Dict[str, Any]
    metrics: Dict[str, float]
    primary_metric_name: str
    primary_metric_val: float
    training_duration_s: float
    artifact_path: str
    artifact_checksum: str
    split_strategy: str
    status: str = "SUCCESS"


class ExperimentLogger:
    """Manages experiment logging to CSV manifest and structured JSON archives."""

    MANIFEST_PATH = "data/manifests/experiment_registry.csv"
    CONFIGS_DIR = "configs/experiments"

    def __init__(self, manifest_path: Optional[str] = None):
        self.manifest_path = manifest_path or self.MANIFEST_PATH
        os.makedirs(os.path.dirname(self.manifest_path), exist_ok=True)
        os.makedirs(self.CONFIGS_DIR, exist_ok=True)

    def log_experiment(self, record: ExperimentRecord) -> None:
        """Appends experiment record to registry manifest and exports JSON configuration."""
        # 1. Save JSON config
        config_path = os.path.join(self.CONFIGS_DIR, f"{record.experiment_id}.json")
        with open(config_path, "w") as f:
            json.dump(asdict(record), f, indent=2)

        # 2. Append to CSV
        flat_record = {
            "experiment_id": record.experiment_id,
            "timestamp_utc": record.timestamp_utc,
            "task_name": record.task_name,
            "dataset_id": record.dataset_id,
            "source_domain": record.source_domain,
            "algorithm": record.algorithm,
            "feature_count": record.feature_count,
            "training_samples": record.training_sample_count,
            "val_samples": record.validation_sample_count,
            "test_samples": record.test_sample_count,
            "random_seed": record.random_seed,
            "hyperparameters_json": json.dumps(record.hyperparameters),
            "primary_metric_name": record.primary_metric_name,
            "primary_metric_val": round(record.primary_metric_val, 4),
            "training_duration_s": round(record.training_duration_s, 3),
            "artifact_path": record.artifact_path,
            "artifact_checksum": record.artifact_checksum,
            "split_strategy": record.split_strategy,
            "status": record.status,
        }

        row_df = pd.DataFrame([flat_record])
        if os.path.exists(self.manifest_path):
            existing_df = pd.read_csv(self.manifest_path)
            # Replace if experiment_id exists, else append
            existing_df = existing_df[existing_df["experiment_id"] != record.experiment_id]
            updated_df = pd.concat([existing_df, row_df], ignore_index=True)
            updated_df.to_csv(self.manifest_path, index=False)
        else:
            row_df.to_csv(self.manifest_path, index=False)

    def get_all_experiments(self) -> pd.DataFrame:
        """Returns all logged experiment records as a DataFrame."""
        if os.path.exists(self.manifest_path):
            return pd.read_csv(self.manifest_path)
        return pd.DataFrame()
