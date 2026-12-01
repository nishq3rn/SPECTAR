"""
PROJECT SPECTAR - Base AI Model Interface & Universal Prediction Contracts
Defines standardized model classes, metadata containers, and prediction response schemas.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
import hashlib
import json
import os
import time
from typing import Dict, List, Optional, Any, Union
import joblib
import numpy as np
import pandas as pd


class TaskType(str, Enum):
    """Supported predictive and diagnostic machine learning tasks."""
    ANOMALY_DETECTION = "ANOMALY_DETECTION"
    FAULT_CLASSIFICATION = "FAULT_CLASSIFICATION"
    SENSOR_FAULT_DETECTION = "SENSOR_FAULT_DETECTION"
    HEALTH_ASSESSMENT = "HEALTH_ASSESSMENT"
    RUL_PROGNOSTICS = "RUL_PROGNOSTICS"


class DomainType(str, Enum):
    """Propulsion and flight operational domains."""
    AERO_PISTON = "AERO_PISTON"
    GENERAL_AVIATION = "GENERAL_AVIATION"
    PISTON_TESTBED = "PISTON_TESTBED"
    TURBOFAN_PROXY = "TURBOFAN_PROXY"
    AUTOMOTIVE_PROXY = "AUTOMOTIVE_PROXY"
    UNKNOWN = "UNKNOWN"


class ModelStatus(str, Enum):
    """Lifecycle governance states for trained model artifacts."""
    EXPERIMENTAL = "EXPERIMENTAL"
    VALIDATED = "VALIDATED"
    REJECTED = "REJECTED"
    DEPRECATED = "DEPRECATED"


@dataclass
class ModelMetadata:
    """Complete engineering provenance and validation metadata for a serialized model."""
    model_id: str
    model_name: str
    task: TaskType
    version: str
    algorithm: str
    dataset_id: str
    domain: DomainType
    feature_names: List[str]
    hyperparameters: Dict[str, Any]
    metrics: Dict[str, float]
    status: ModelStatus = ModelStatus.EXPERIMENTAL
    created_at: str = field(default_factory=lambda: time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()))
    artifact_path: Optional[str] = None
    checksum_sha256: Optional[str] = None
    known_limitations: Optional[str] = None


@dataclass
class PredictionOutput:
    """Standardized response contract returned by all SPECTAR model inference calls."""
    prediction_id: str
    task: str
    model_id: str
    model_version: str
    timestamp: float
    dataset_domain: str
    prediction: Any
    scores: Dict[str, float] = field(default_factory=dict)
    anomaly_score: Optional[float] = None
    confidence_status: str = "HIGH"  # HIGH, MEDIUM, LOW, UNCALIBRATED
    input_quality_status: str = "PRISTINE"  # PRISTINE, IMPUTED, DEGRADED
    out_of_domain: bool = False
    contributing_features: List[Dict[str, Any]] = field(default_factory=list)
    explanation: str = ""
    limitations: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Converts output contract to serializable Python dictionary."""
        return {
            "prediction_id": self.prediction_id,
            "task": self.task,
            "model_id": self.model_id,
            "model_version": self.model_version,
            "timestamp": self.timestamp,
            "dataset_domain": self.dataset_domain,
            "prediction": self.prediction,
            "scores": self.scores,
            "anomaly_score": self.anomaly_score,
            "confidence_status": self.confidence_status,
            "input_quality_status": self.input_quality_status,
            "out_of_domain": self.out_of_domain,
            "contributing_features": self.contributing_features,
            "explanation": self.explanation,
            "limitations": self.limitations,
        }


class SpectarBaseModel(ABC):
    """Abstract base class for all machine learning models in Project SPECTAR."""

    def __init__(self, metadata: ModelMetadata):
        self.metadata = metadata
        self.is_fitted = False

    @abstractmethod
    def fit(self, X: pd.DataFrame, y: Optional[Union[pd.Series, np.ndarray]] = None, groups: Optional[pd.Series] = None) -> "SpectarBaseModel":
        """Fits model strictly using training data, respecting recording/flight groups."""
        pass

    @abstractmethod
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Generates primary task predictions."""
        pass

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Returns class probabilities or continuous scores where supported."""
        raise NotImplementedError(f"Model {self.metadata.model_id} does not support probability prediction.")

    def decision_function(self, X: pd.DataFrame) -> np.ndarray:
        """Returns distance from separating hyperplane or decision margin."""
        raise NotImplementedError(f"Model {self.metadata.model_id} does not support decision function.")

    def anomaly_score(self, X: pd.DataFrame) -> np.ndarray:
        """Returns continuous anomaly score normalized to [0, 100]."""
        raise NotImplementedError(f"Model {self.metadata.model_id} does not support anomaly scoring.")

    def explain(self, X: pd.DataFrame, sample_idx: int = 0) -> Dict[str, Any]:
        """Generates local feature importance or attribution for an inference sample."""
        return {
            "sample_index": sample_idx,
            "method": "DEFAULT_FEATURE_MAGNITUDE",
            "feature_contributions": [],
            "summary": "Local feature explanation not explicitly overridden by model subclass.",
        }

    def save(self, filepath: str) -> str:
        """Serializes model artifact and computes cryptographic SHA-256 checksum."""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        joblib.dump(self, filepath)

        # Compute SHA-256
        sha256 = hashlib.sha256()
        with open(filepath, "rb") as f:
            while chunk := f.read(65536):
                sha256.update(chunk)
        checksum = sha256.hexdigest()

        self.metadata.artifact_path = filepath
        self.metadata.checksum_sha256 = checksum
        return checksum

    @classmethod
    def load(cls, filepath: str, expected_checksum: Optional[str] = None) -> "SpectarBaseModel":
        """Deserializes model artifact with optional SHA-256 verification."""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Model artifact not found at: {filepath}")

        sha256 = hashlib.sha256()
        with open(filepath, "rb") as f:
            while chunk := f.read(65536):
                sha256.update(chunk)
        computed = sha256.hexdigest()

        if expected_checksum and computed != expected_checksum:
            raise ValueError(
                f"Model artifact integrity check failed! Expected {expected_checksum}, found {computed}."
            )

        model = joblib.load(filepath)
        model.metadata.checksum_sha256 = computed
        model.metadata.artifact_path = filepath
        return model
