"""
PROJECT SPECTAR - Model Training & Cross-Validation Package
"""

from ml.training.cross_validation import GroupAwareSplitter
from ml.training.training_pipeline import TrainingPipeline

__all__ = ["GroupAwareSplitter", "TrainingPipeline"]
