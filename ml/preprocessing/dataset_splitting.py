"""
PROJECT SPECTAR - Leakage-Resistant Dataset Splitting Module
Phase 3: Intelligent Data Preprocessing and Signal Quality Analysis

Splits datasets into train, validation, and test partitions while preventing data leakage:
1. Group-based partitioning: Ensures entire flights, engine units, or cycles belong to exactly one split.
2. Temporal partitioning: Chronological cut for single continuous sequences without future lookahead.
3. Stratified partitioning: For stationary operating tables (EngineFaultDB) to preserve class balance.
Verifies zero partition overlap and exports split metadata.
"""

from typing import Dict, Any, Optional, Tuple, List, Set
import numpy as np
import pandas as pd
import logging

logger = logging.getLogger("spectar.preprocessing.dataset_splitting")


class DatasetSplitter:
    """Provides leak-free partitioning across diverse operational paradigms."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.split_ratios = self.config.get("split_ratios", {"train": 0.70, "val": 0.15, "test": 0.15})
        self.random_state = self.config.get("random_state", 42)

    def split_by_group(
        self,
        df: pd.DataFrame,
        group_col: str,
        target_col: str = "split_partition",
    ) -> pd.DataFrame:
        """
        Allocates entire groups (flights, engines, cycles) to train, val, or test.
        Guarantees zero group overlap across partitions.
        """
        df_out = df.copy()
        unique_groups = df_out[group_col].dropna().unique()
        n_groups = len(unique_groups)

        if n_groups < 3:
            # Fallback if too few groups: allocate temporally within groups
            logger.warning("Fewer than 3 unique groups (%d). Falling back to within-group temporal split.", n_groups)
            return self.split_temporally(df_out, target_col=target_col)

        np.random.seed(self.random_state)
        shuffled_groups = np.random.permutation(unique_groups)

        n_train = int(np.round(n_groups * self.split_ratios.get("train", 0.70)))
        n_val = int(np.round(n_groups * self.split_ratios.get("val", 0.15)))
        n_train = max(1, n_train)
        n_val = max(1, n_val)
        if n_train + n_val >= n_groups:
            n_val = max(1, n_groups - n_train - 1)

        train_groups = set(shuffled_groups[:n_train])
        val_groups = set(shuffled_groups[n_train:n_train + n_val])
        test_groups = set(shuffled_groups[n_train + n_val:])
        if not test_groups:
            test_groups = val_groups

        def assign_partition(val):
            if val in train_groups:
                return "train"
            elif val in val_groups:
                return "val"
            else:
                return "test"

        df_out[target_col] = df_out[group_col].map(assign_partition)
        return df_out

    def split_stratified(
        self,
        df: pd.DataFrame,
        stratify_col: str,
        target_col: str = "split_partition",
    ) -> pd.DataFrame:
        """
        Stratified split across class labels for non-temporal stationary tables.
        """
        df_out = df.copy()
        df_out[target_col] = "train"

        np.random.seed(self.random_state)
        for label, group in df_out.groupby(stratify_col):
            indices = np.random.permutation(group.index)
            n_tot = len(indices)
            n_train = int(np.round(n_tot * self.split_ratios.get("train", 0.70)))
            n_val = int(np.round(n_tot * self.split_ratios.get("val", 0.15)))

            train_idx = indices[:n_train]
            val_idx = indices[n_train:n_train + n_val]
            test_idx = indices[n_train + n_val:]

            df_out.loc[train_idx, target_col] = "train"
            df_out.loc[val_idx, target_col] = "val"
            df_out.loc[test_idx, target_col] = "test"

        return df_out

    def split_temporally(
        self,
        df: pd.DataFrame,
        time_col: Optional[str] = None,
        target_col: str = "split_partition",
    ) -> pd.DataFrame:
        """
        Chronological split without future lookahead:
        Train: first 70%, Val: next 15%, Test: final 15%.
        """
        df_out = df.copy()
        if time_col and time_col in df_out.columns:
            df_out = df_out.sort_values(by=time_col).reset_index(drop=True)

        n_tot = len(df_out)
        n_train = int(np.round(n_tot * self.split_ratios.get("train", 0.70)))
        n_val = int(np.round(n_tot * self.split_ratios.get("val", 0.15)))

        df_out[target_col] = "test"
        df_out.iloc[:n_train, df_out.columns.get_loc(target_col)] = "train"
        df_out.iloc[n_train:n_train + n_val, df_out.columns.get_loc(target_col)] = "val"
        return df_out

    def verify_split_integrity(
        self,
        df: pd.DataFrame,
        group_col: Optional[str] = None,
        partition_col: str = "split_partition",
    ) -> Dict[str, Any]:
        """
        Verifies zero overlap between partitions.
        """
        counts = df[partition_col].value_counts().to_dict()
        total_rows = len(df)
        proportions = {k: v / total_rows for k, v in counts.items()}

        overlap_detected = False
        group_stats = {}

        if group_col and group_col in df.columns:
            train_g = set(df[df[partition_col] == "train"][group_col].dropna().unique())
            val_g = set(df[df[partition_col] == "val"][group_col].dropna().unique())
            test_g = set(df[df[partition_col] == "test"][group_col].dropna().unique())

            train_val_overlap = train_g.intersection(val_g)
            train_test_overlap = train_g.intersection(test_g)
            val_test_overlap = val_g.intersection(test_g)

            if train_val_overlap or train_test_overlap or val_test_overlap:
                overlap_detected = True

            group_stats = {
                "train_groups": len(train_g),
                "val_groups": len(val_g),
                "test_groups": len(test_g),
                "train_val_overlap": len(train_val_overlap),
                "train_test_overlap": len(train_test_overlap),
                "val_test_overlap": len(val_test_overlap),
            }

        return {
            "total_records": total_rows,
            "partition_counts": counts,
            "partition_proportions": proportions,
            "leakage_free": not overlap_detected,
            "group_stats": group_stats,
        }
