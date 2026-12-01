"""
Project SPECTAR - Ingestion and Dataset Inspection Subsystem.
Modular scientific tooling for forensic inspection, schema auditing,
column profiling, and dataset-to-capability mapping.
"""

from .dataset_discovery import DatasetDiscovery
from .schema_inspector import SchemaInspector
from .column_profiler import ColumnProfiler
from .timestamp_inspector import TimestampInspector
from .missingness_analyzer import MissingnessAnalyzer
from .domain_classifier import DomainClassifier
from .label_auditor import LabelAuditor
from .dataset_manifest import ManifestGenerator
from .inspection_pipeline import DatasetInspectionPipeline

__all__ = [
    "DatasetDiscovery",
    "SchemaInspector",
    "ColumnProfiler",
    "TimestampInspector",
    "MissingnessAnalyzer",
    "DomainClassifier",
    "LabelAuditor",
    "ManifestGenerator",
    "DatasetInspectionPipeline",
]
