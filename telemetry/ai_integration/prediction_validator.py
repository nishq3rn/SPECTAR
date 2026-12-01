"""
PROJECT SPECTAR - AI Prediction Validator
Audits AI prediction outputs against canonical ML inference contracts.
"""

from typing import Dict, Any, Tuple, List, Optional
from ml.models.base_model import PredictionOutput


class PredictionValidator:
    """Validates structural and numeric integrity of model predictions."""

    @staticmethod
    def validate_prediction(prediction: PredictionOutput) -> Tuple[bool, List[str]]:
        """
        Validates prediction output dataclass.
        Returns: (is_valid, error_list)
        """
        errors = []
        if not prediction.prediction_id:
            errors.append("PredictionOutput missing mandatory 'prediction_id'.")

        if not prediction.task:
            errors.append("PredictionOutput missing mandatory 'task'.")

        if not prediction.model_id:
            errors.append("PredictionOutput missing mandatory 'model_id'.")

        if prediction.timestamp <= 0:
            errors.append(f"Invalid prediction timestamp: {prediction.timestamp}")

        if not isinstance(prediction.scores, dict):
            errors.append("Prediction 'scores' must be a dictionary.")

        return len(errors) == 0, errors
