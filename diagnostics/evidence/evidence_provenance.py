"""
PROJECT SPECTAR - Evidence Provenance Generator
Builds auditable metadata tracking each evidence item to its raw sensors,
physical equations, AI model versions, and dataset domains.
"""

from typing import Dict, List, Optional, Any
import time
from .evidence_schema import EvidenceProvenance


class ProvenanceBuilder:
    """Helper for constructing strictly auditable provenance blocks."""

    @staticmethod
    def from_sensor_quality(
        sensor_id: str,
        channel: str,
        raw_value: float,
        timestamp: float,
        domain: str = "AERO_PISTON",
    ) -> EvidenceProvenance:
        return EvidenceProvenance(
            source_identifier=sensor_id,
            timestamp=timestamp,
            feature_names=[channel],
            raw_values={channel: raw_value},
            model_version=None,
            dataset_domain=domain,
            formula_reference="SPEC-DOC-112: Sensor Quality & Boundary Monitor",
        )

    @staticmethod
    def from_physics_residual(
        variable_name: str,
        observed_value: float,
        expected_value: float,
        residual: float,
        z_score: float,
        timestamp: float,
        domain: str = "AERO_PISTON",
    ) -> EvidenceProvenance:
        return EvidenceProvenance(
            source_identifier=f"PHYSICS_OBSERVER_{variable_name.upper()}",
            timestamp=timestamp,
            feature_names=[variable_name],
            raw_values={
                "observed": observed_value,
                "expected": expected_value,
                "residual": residual,
                "z_score": z_score,
            },
            model_version="AE330_TCDS_E200_REV12",
            dataset_domain=domain,
            formula_reference="SPEC-DOC-084: Expected Engine Behaviour & Observer Residuals",
        )

    @staticmethod
    def from_ai_model(
        model_id: str,
        model_version: str,
        task_id: str,
        feature_vector: Dict[str, float],
        prediction_confidence: float,
        timestamp: float,
        domain: str = "AERO_PISTON",
    ) -> EvidenceProvenance:
        return EvidenceProvenance(
            source_identifier=f"{task_id}_{model_id}",
            timestamp=timestamp,
            feature_names=list(feature_vector.keys())[:10],
            raw_values={"confidence": prediction_confidence},
            model_version=model_version,
            dataset_domain=domain,
            formula_reference="SPEC-DOC-070: Supervised Fault Classification & Model Governance",
        )
