"""
Project SPECTAR - Schema Inspector.
Extracts column names, data types, dimensions, and structural schemas
across CSV, Parquet, TXT, and MATLAB scientific datasets.
"""

from pathlib import Path
from typing import Dict, List, Any, Optional
import pandas as pd
import scipy.io as sio


class SchemaInspector:
    """Extracts column definitions and data structures without loading full datasets into memory."""

    @staticmethod
    def inspect_csv(file_path: Path, max_rows: int = 1000) -> Dict[str, Any]:
        """Inspects CSV header, delimiters, and initial schema."""
        # Detect delimiter by reading first line
        with open(file_path, "r", errors="ignore") as f:
            first_line = f.readline()
            delimiter = ","
            if "\t" in first_line:
                delimiter = "\t"
            elif ";" in first_line:
                delimiter = ";"
            elif " " in first_line and "," not in first_line:
                delimiter = r"\s+"

        df_sample = pd.read_csv(file_path, sep=delimiter, nrows=max_rows, low_memory=False)

        # Count total rows efficiently
        with open(file_path, "rb") as f:
            total_rows = sum(1 for _ in f) - 1  # minus header

        columns_meta = []
        for col in df_sample.columns:
            columns_meta.append({
                "column_name": str(col).strip(),
                "inferred_dtype": str(df_sample[col].dtype),
                "sample_values": [str(x) for x in df_sample[col].dropna().head(3).tolist()],
            })

        return {
            "format": "CSV",
            "delimiter": delimiter,
            "total_records": max(0, total_rows),
            "column_count": len(df_sample.columns),
            "columns": columns_meta,
        }

    @staticmethod
    def inspect_parquet(file_path: Path) -> Dict[str, Any]:
        """Inspects Parquet metadata, columns, and row counts via pyarrow."""
        import pyarrow.parquet as pq

        parquet_file = pq.ParquetFile(file_path)
        schema = parquet_file.schema_arrow
        num_rows = parquet_file.metadata.num_rows

        columns_meta = []
        for i, field in enumerate(schema):
            columns_meta.append({
                "column_name": field.name,
                "inferred_dtype": str(field.type),
                "nullable": field.nullable,
            })

        return {
            "format": "PARQUET",
            "total_records": num_rows,
            "column_count": len(schema),
            "columns": columns_meta,
        }

    @staticmethod
    def inspect_txt(file_path: Path, max_rows: int = 1000) -> Dict[str, Any]:
        """Inspects whitespace/tab delimited text files (e.g. C-MAPSS)."""
        df_sample = pd.read_csv(file_path, sep=r"\s+", header=None, nrows=max_rows)
        with open(file_path, "rb") as f:
            total_rows = sum(1 for _ in f)

        columns_meta = []
        for col in df_sample.columns:
            columns_meta.append({
                "column_name": f"col_{col}",
                "inferred_dtype": str(df_sample[col].dtype),
                "sample_values": [str(x) for x in df_sample[col].head(3).tolist()],
            })

        return {
            "format": "TXT_DELIMITED",
            "total_records": total_rows,
            "column_count": len(df_sample.columns),
            "columns": columns_meta,
        }

    @staticmethod
    def inspect_mat(file_path: Path) -> Dict[str, Any]:
        """Inspects MATLAB binary structure keys and shapes."""
        try:
            mat = sio.loadmat(file_path)
            keys = [k for k in mat.keys() if not k.startswith("__")]
            details = []
            for k in keys:
                val = mat[k]
                details.append({
                    "column_name": k,
                    "inferred_dtype": str(type(val)),
                    "shape": getattr(val, "shape", "N/A"),
                })
            return {
                "format": "MATLAB_BINARY",
                "total_records": 1,
                "column_count": len(keys),
                "columns": details,
            }
        except Exception as e:
            return {
                "format": "MATLAB_BINARY",
                "total_records": 0,
                "column_count": 0,
                "error": str(e),
                "columns": [],
            }

    @classmethod
    def inspect(cls, file_path: Path, max_rows: int = 1000) -> Dict[str, Any]:
        """Dispatches inspection to appropriate format handler."""
        suffix = file_path.suffix.lower()
        if suffix == ".csv":
            return cls.inspect_csv(file_path, max_rows=max_rows)
        elif suffix == ".parquet":
            return cls.inspect_parquet(file_path)
        elif suffix == ".txt":
            return cls.inspect_txt(file_path, max_rows=max_rows)
        elif suffix == ".mat":
            return cls.inspect_mat(file_path)
        else:
            return {
                "format": "UNSUPPORTED",
                "total_records": 0,
                "column_count": 0,
                "columns": [],
            }
