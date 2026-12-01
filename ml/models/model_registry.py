"""
PROJECT SPECTAR - Model Governance & Central Model Registry
Tracks model lineage, hyperparameters, metrics, approval states, and SHA-256 checksums.
"""

import json
import os
from typing import Dict, List, Optional
import pandas as pd

from ml.models.base_model import SpectarBaseModel, ModelMetadata, ModelStatus, TaskType


class ModelRegistry:
    """Manages lifecycle governance, serialization verification, and active model cataloging."""

    REGISTRY_CSV = "data/manifests/model_registry.csv"
    REGISTRY_JSON = "data/manifests/model_registry.json"

    def __init__(self, registry_csv: Optional[str] = None, registry_json: Optional[str] = None):
        self.registry_csv = registry_csv or self.REGISTRY_CSV
        self.registry_json = registry_json or self.REGISTRY_JSON
        self._models: Dict[str, SpectarBaseModel] = {}
        self._metadata_catalog: Dict[str, ModelMetadata] = {}
        self.load_catalog()

    def register_model(
        self,
        model: SpectarBaseModel,
        artifact_dir: Optional[str] = None,
        artifacts_dir: Optional[str] = None,
        status: ModelStatus = ModelStatus.EXPERIMENTAL,
    ) -> str:
        """Serializes and records a trained model in the registry."""
        target_dir = artifact_dir or artifacts_dir or "artifacts/models/experimental"
        meta = model.metadata
        meta.status = status

        artifact_name = f"{meta.model_id}.joblib"
        artifact_path = os.path.join(target_dir, artifact_name)

        # Save and calculate checksum
        checksum = model.save(artifact_path)
        meta.checksum_sha256 = checksum
        meta.artifact_path = artifact_path

        self._models[meta.model_id] = model
        self._metadata_catalog[meta.model_id] = meta

        self.export_catalog()
        return checksum

    def get_metadata(self, model_id: str) -> Optional[ModelMetadata]:
        """Retrieves metadata record for a model ID."""
        return self._metadata_catalog.get(model_id)

    def get_model(self, model_id: str) -> Optional[SpectarBaseModel]:
        """Returns loaded model instance, loading from artifact if not in memory."""
        if model_id in self._models:
            return self._models[model_id]

        meta = self._metadata_catalog.get(model_id)
        if meta and meta.artifact_path and os.path.exists(meta.artifact_path):
            model = SpectarBaseModel.load(meta.artifact_path, expected_checksum=meta.checksum_sha256)
            self._models[model_id] = model
            return model
        return None

    def list_models(
        self,
        task: Optional[TaskType] = None,
        status: Optional[ModelStatus] = None,
    ) -> List[ModelMetadata]:
        """Filters catalog by task and approval status."""
        results = []
        for meta in self._metadata_catalog.values():
            if task and meta.task != task:
                continue
            if status and meta.status != status:
                continue
            results.append(meta)
        return results

    def set_approval_status(self, model_id: str, new_status: ModelStatus) -> None:
        """Updates approval lifecycle state for a model."""
        if model_id in self._metadata_catalog:
            self._metadata_catalog[model_id].status = new_status
            if model_id in self._models:
                self._models[model_id].metadata.status = new_status
            self.export_catalog()

    def export_catalog(self) -> None:
        """Exports catalog to CSV and JSON manifests."""
        records = []
        json_dict = {}

        for m_id, meta in self._metadata_catalog.items():
            records.append({
                "model_id": meta.model_id,
                "model_name": meta.model_name,
                "task": str(meta.task.value if hasattr(meta.task, "value") else meta.task),
                "version": meta.version,
                "algorithm": meta.algorithm,
                "dataset_id": meta.dataset_id,
                "domain": str(meta.domain.value if hasattr(meta.domain, "value") else meta.domain),
                "feature_count": len(meta.feature_names),
                "status": str(meta.status.value if hasattr(meta.status, "value") else meta.status),
                "created_at": meta.created_at,
                "artifact_path": meta.artifact_path or "",
                "checksum_sha256": meta.checksum_sha256 or "",
                "primary_metric_name": list(meta.metrics.keys())[0] if meta.metrics else "N/A",
                "primary_metric_value": list(meta.metrics.values())[0] if meta.metrics else 0.0,
                "known_limitations": meta.known_limitations or "",
            })
            json_dict[m_id] = {
                "model_id": meta.model_id,
                "model_name": meta.model_name,
                "task": str(meta.task.value if hasattr(meta.task, "value") else meta.task),
                "version": meta.version,
                "algorithm": meta.algorithm,
                "dataset_id": meta.dataset_id,
                "domain": str(meta.domain.value if hasattr(meta.domain, "value") else meta.domain),
                "feature_names": meta.feature_names,
                "hyperparameters": meta.hyperparameters,
                "metrics": meta.metrics,
                "status": str(meta.status.value if hasattr(meta.status, "value") else meta.status),
                "created_at": meta.created_at,
                "artifact_path": meta.artifact_path,
                "checksum_sha256": meta.checksum_sha256,
                "known_limitations": meta.known_limitations,
            }

        os.makedirs(os.path.dirname(self.registry_csv), exist_ok=True)
        pd.DataFrame(records).to_csv(self.registry_csv, index=False)

        os.makedirs(os.path.dirname(self.registry_json), exist_ok=True)
        with open(self.registry_json, "w") as f:
            json.dump(json_dict, f, indent=2)

    def load_catalog(self) -> None:
        """Loads catalog from existing JSON or CSV manifest if present."""
        if os.path.exists(self.registry_json):
            try:
                with open(self.registry_json, "r") as f:
                    data = json.load(f)
                for m_id, item in data.items():
                    self._metadata_catalog[m_id] = ModelMetadata(
                        model_id=item["model_id"],
                        model_name=item["model_name"],
                        task=TaskType(item["task"]),
                        version=item["version"],
                        algorithm=item["algorithm"],
                        dataset_id=item["dataset_id"],
                        domain=item["domain"],
                        feature_names=item["feature_names"],
                        hyperparameters=item["hyperparameters"],
                        metrics=item["metrics"],
                        status=ModelStatus(item["status"]),
                        created_at=item["created_at"],
                        artifact_path=item.get("artifact_path"),
                        checksum_sha256=item.get("checksum_sha256"),
                        known_limitations=item.get("known_limitations"),
                    )
            except Exception:
                pass
