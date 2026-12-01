"""
PROJECT SPECTAR - Model Loader & Artifact Security Gate
Provides secure deserialization with SHA-256 verification and schema compatibility checks.
"""

import os
from typing import Optional
from ml.models.base_model import SpectarBaseModel, ModelMetadata
from ml.models.model_registry import ModelRegistry


class ModelLoader:
    """Safe, validated model artifact loader for runtime inference."""

    def __init__(self, registry: Optional[ModelRegistry] = None):
        self.registry = registry or ModelRegistry()

    def load_model(self, model_id: str, verify_checksum: bool = True) -> SpectarBaseModel:
        """Loads a model by its registry ID with mandatory security and integrity checks."""
        meta = self.registry.get_metadata(model_id)
        if not meta:
            raise KeyError(f"Model ID '{model_id}' is not registered in the SPECTAR model registry.")

        if not meta.artifact_path or not os.path.exists(meta.artifact_path):
            raise FileNotFoundError(f"Artifact for model '{model_id}' not found on disk: {meta.artifact_path}")

        expected_checksum = meta.checksum_sha256 if verify_checksum else None
        model = SpectarBaseModel.load(meta.artifact_path, expected_checksum=expected_checksum)

        return model

    @classmethod
    def verify_artifact_integrity(cls, filepath: str, expected_checksum: str) -> tuple[bool, str]:
        """Calculates SHA-256 and compares against expected checksum."""
        import hashlib
        if not os.path.exists(filepath):
            return False, f"File does not exist: {filepath}"
        sha256 = hashlib.sha256()
        with open(filepath, "rb") as f:
            while chunk := f.read(65536):
                sha256.update(chunk)
        computed = sha256.hexdigest()
        if computed != expected_checksum:
            return False, f"Checksum mismatch: expected {expected_checksum}, got {computed}"
        return True, "Checksum verified"
