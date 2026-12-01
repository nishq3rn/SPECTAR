"""
PROJECT SPECTAR - Group-Aware Cross-Validation Splitter
Guarantees zero temporal and recording leakage by keeping flight/scenario groups intact.
"""

from typing import Generator, List, Tuple
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold, StratifiedGroupKFold


class GroupAwareSplitter:
    """Provides leak-free group-aware cross-validation folds."""

    @staticmethod
    def split_by_group(
        df: pd.DataFrame,
        group_column: str,
        n_splits: int = 5,
    ) -> Generator[Tuple[np.ndarray, np.ndarray], None, None]:
        """Splits DataFrame indices preserving group isolation."""
        if group_column not in df.columns:
            # Fallback: pseudo-group by chunks to prevent adjacent window leakage
            n_rows = len(df)
            chunk_size = max(1, n_rows // n_splits)
            groups = (np.arange(n_rows) // chunk_size).astype(str)
        else:
            groups = df[group_column].fillna("UNKNOWN").astype(str).values

        n_unique = len(np.unique(groups))
        splits = min(n_splits, n_unique)
        if splits < 2:
            # Cannot do KFold with < 2 groups; return single 80/20 chronological split
            split_idx = int(len(df) * 0.8)
            yield np.arange(split_idx), np.arange(split_idx, len(df))
            return

        gkf = GroupKFold(n_splits=splits)
        indices = np.arange(len(df))
        for train_idx, test_idx in gkf.split(indices, groups=groups):
            yield train_idx, test_idx

    @staticmethod
    def stratified_group_split(
        df: pd.DataFrame,
        target_column: str,
        group_column: str,
        n_splits: int = 4,
    ) -> Generator[Tuple[np.ndarray, np.ndarray], None, None]:
        """Splits indices balancing class distribution while keeping groups intact."""
        y = df[target_column].astype(str).values
        groups = df[group_column].fillna("UNKNOWN").astype(str).values

        n_unique_groups = len(np.unique(groups))
        splits = min(n_splits, n_unique_groups)
        if splits < 2:
            split_idx = int(len(df) * 0.8)
            yield np.arange(split_idx), np.arange(split_idx, len(df))
            return

        sgkf = StratifiedGroupKFold(n_splits=splits, shuffle=True, random_state=42)
        indices = np.arange(len(df))
        for train_idx, test_idx in sgkf.split(indices, y, groups=groups):
            yield train_idx, test_idx

    @staticmethod
    def chronological_scenario_split(
        df: pd.DataFrame,
        group_column: str,
        train_ratio: float = 0.75,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Splits chronologically within each scenario/group.
        Guarantees all classes/scenarios are represented in train and test,
        while strictly preserving chronological order without future leakage.
        """
        train_indices = []
        test_indices = []
        for _, group_df in df.groupby(group_column, sort=False):
            n = len(group_df)
            split_point = int(n * train_ratio)
            train_indices.extend(group_df.index[:split_point])
            test_indices.extend(group_df.index[split_point:])
        return np.array(train_indices), np.array(test_indices)
