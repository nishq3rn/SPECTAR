"""
PROJECT SPECTAR - Unified Model Prediction Service
Production inference service for FastAPI routing and real-time telemetry pipelines.
"""

import time
from typing import Dict, List, Optional, Any
import numpy as np
import pandas as pd

from ml.models.base_model import PredictionOutput, TaskType, DomainType
from ml.models.model_registry import ModelRegistry
from ml.inference.input_validator import InputValidator
from ml.explainability.feature_contributions import EngineeringExplainer


class PredictionService:
    """Orchestrates model lookup, input validation, inference, explainability, and error handling."""

    def __init__(self, registry: Optional[ModelRegistry] = None):
        self.registry = registry or ModelRegistry()

    def predict(
        self,
        task_id: str,
        telemetry: Dict[str, Any],
        model_id: Optional[str] = None,
        domain: str = "AERO_PISTON",
    ) -> PredictionOutput:
        """
        Executes end-to-end model inference.
        task_id: "ANOMALY_DETECTION", "FAULT_CLASSIFICATION", "SENSOR_FAULT_DETECTION", etc.
        """
        timestamp = time.time()
        pred_id = f"PRED_{task_id[:4]}_{int(timestamp)}_{np.random.randint(100, 999)}"

        # 1. Resolve Model
        target_model = None
        if model_id:
            target_model = self.registry.get_model(model_id)
        else:
            # Pick first validated model for this task
            models = self.registry.list_models(task=TaskType(task_id))
            if models:
                target_model = self.registry.get_model(models[0].model_id)

        if not target_model:
            return PredictionOutput(
                prediction_id=pred_id,
                task=task_id,
                model_id=model_id or "NONE_AVAILABLE",
                model_version="0.0.0",
                timestamp=timestamp,
                dataset_domain=domain,
                prediction=None,
                scores={},
                confidence_status="UNCALIBRATED",
                input_quality_status="DEGRADED",
                out_of_domain=(domain not in InputValidator.COMPATIBLE_DOMAINS),
                explanation="No validated model artifact currently loaded for requested task.",
                limitations="Model service requires active registered model.",
            )

        # 2. Input Validation
        expected_feats = target_model.metadata.feature_names
        is_valid, df_row, quality_status, is_out_of_domain, err_msg = InputValidator.validate_input(
            telemetry, expected_feats, domain=domain
        )

        if not is_valid:
            return PredictionOutput(
                prediction_id=pred_id,
                task=task_id,
                model_id=target_model.metadata.model_id,
                model_version=target_model.metadata.version,
                timestamp=timestamp,
                dataset_domain=domain,
                prediction=None,
                scores={},
                confidence_status="UNCALIBRATED",
                input_quality_status=quality_status,
                out_of_domain=is_out_of_domain,
                explanation=f"Inference rejected: {err_msg}",
                limitations=target_model.metadata.known_limitations or "",
            )

        # 3. Model Inference
        raw_pred = target_model.predict(df_row)[0]
        scores_dict = {}
        anom_score = None
        confidence_status = "HIGH"

        # Check probabilities
        if hasattr(target_model, "predict_proba"):
            try:
                probs = target_model.predict_proba(df_row)[0]
                classes = getattr(target_model, "classes_", [f"Class_{i}" for i in range(len(probs))])
                scores_dict = {str(c): round(float(p), 4) for c, p in zip(classes, probs)}
                max_p = float(np.max(probs))
                if max_p < 0.50:
                    confidence_status = "LOW"
                elif max_p < 0.75:
                    confidence_status = "MEDIUM"
            except Exception:
                pass

        # Check anomaly score
        if hasattr(target_model, "anomaly_score"):
            try:
                anom_score = float(target_model.anomaly_score(df_row)[0])
                if is_out_of_domain:
                    confidence_status = "UNCALIBRATED"
            except Exception:
                pass

        if is_out_of_domain:
            confidence_status = "UNCALIBRATED"

        # 4. Local Explanation
        explanation_data = target_model.explain(df_row, sample_idx=0)
        contributions = explanation_data.get("feature_contributions", [])

        # 5. Natural Engineering Explanation
        summary_text = EngineeringExplainer.synthesize_explanation(
            task=task_id,
            predicted_state=str(raw_pred),
            top_features=contributions,
            confidence=max(scores_dict.values()) if scores_dict else None,
        )

        return PredictionOutput(
            prediction_id=pred_id,
            task=task_id,
            model_id=target_model.metadata.model_id,
            model_version=target_model.metadata.version,
            timestamp=timestamp,
            dataset_domain=domain,
            prediction=str(raw_pred) if isinstance(raw_pred, (str, np.str_)) else int(raw_pred) if isinstance(raw_pred, (int, np.integer)) else float(raw_pred),
            scores=scores_dict,
            anomaly_score=round(anom_score, 2) if anom_score is not None else None,
            confidence_status=confidence_status,
            input_quality_status=quality_status,
            out_of_domain=is_out_of_domain,
            contributing_features=contributions,
            explanation=summary_text,
            limitations=target_model.metadata.known_limitations or "",
        )
