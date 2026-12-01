"""
PROJECT SPECTAR - Class Imbalance Mitigation Utilities
Computes balanced class weights and stratified group sampling matrices.
"""

from typing import Dict, List, Optional, Any, Union
import numpy as np
import pandas as pd


class ClassImbalanceHandler:
    """Provides mathematically sound class weighting and stratified sampling."""

    @staticmethod
    def compute_balanced_weights(y: Union[pd.Series, np.ndarray]) -> Dict[Any, float]:
        """
        Calculates inverse frequency class weights:
        w_c = N_total / (K * N_c)
        """
        s = pd.Series(y)
        counts = s.value_counts()
        total_samples = len(s)
        n_classes = len(counts)

        weights = {}
        for cls_name, count in counts.items():
            weights[cls_name] = total_samples / (n_classes * max(1, count))
        return weights

    @staticmethod
    def compute_sample_weights(y: Union[pd.Series, np.ndarray]) -> np.ndarray:
        """Returns sample-by-sample weight array based on balanced class frequencies."""
        s = pd.Series(y)
        weights_dict = ClassImbalanceHandler.compute_balanced_weights(s)
        return s.map(weights_dict).values
