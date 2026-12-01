"""
Project SPECTAR - Schema Validator.
Validates input dataset schemas, column presence, data types, and structural integrity
against dataset-specific configuration profiles.
"""

from typing import Dict, List, Any, Tuple, Optional
import pandas as pd


class SchemaValidator:
    """Validates dataframe schema against dataset-specific configuration."""

    def __init__(
        self,
        required_columns: Optional[List[str]] = None,
        config: Optional[Dict[str, Any]] = None,
    ):
        self.required_columns = required_columns or []
        self.config = config or {}

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validates dataframe against configured required columns or full config."""
        if self.config:
            return self.validate_schema(df, self.config)

        actual_columns = set(df.columns)
        missing = [c for c in self.required_columns if c not in actual_columns]
        return {
            "is_valid": len(missing) == 0,
            "missing_columns": missing,
            "present_columns": [c for c in self.required_columns if c in actual_columns],
        }

    @staticmethod
    def validate_schema(df: pd.DataFrame, config: Dict[str, Any]) -> Dict[str, Any]:
        """Validates dataframe columns, types, and required channels."""
        actual_columns = set(df.columns)
        expected_channels = config.get("monitored_channels", {})
        expected_columns = set(expected_channels.keys())

        # If timestamp is specified
        ts_col = config.get("timestamp_column")
        if ts_col and ts_col not in expected_columns:
            expected_columns.add(ts_col)

        # Check required columns
        missing_columns = list(expected_columns - actual_columns)
        unexpected_columns = list(actual_columns - expected_columns)
        present_columns = list(expected_columns.intersection(actual_columns))

        # Check data types for present columns
        type_checks = {}
        for col in present_columns:
            actual_dtype = str(df[col].dtype)
            is_numeric = pd.api.types.is_numeric_dtype(df[col])
            type_checks[col] = {
                "dtype": actual_dtype,
                "is_numeric": is_numeric,
                "valid": is_numeric,
            }

        is_valid = len(missing_columns) == 0

        return {
            "dataset_id": config.get("dataset_id"),
            "is_valid": is_valid,
            "total_actual_columns": len(actual_columns),
            "expected_columns_count": len(expected_columns),
            "present_columns_count": len(present_columns),
            "missing_columns": missing_columns,
            "unexpected_columns": unexpected_columns[:10],
            "type_checks": type_checks,
        }
