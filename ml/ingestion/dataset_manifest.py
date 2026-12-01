"""
Project SPECTAR - Manifest Generator.
Generates machine-readable CSV registries, column dictionaries,
and capability mapping tables in data/manifests/.
"""

from pathlib import Path
from typing import List, Dict, Any
import pandas as pd


class ManifestGenerator:
    """Exports structured data manifests adhering to aerospace documentation standards."""

    def __init__(self, output_dir: Path):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export_dataset_registry(self, registry_records: List[Dict[str, Any]]) -> Path:
        """Exports dataset_registry.csv."""
        df = pd.DataFrame(registry_records)
        out_path = self.output_dir / "dataset_registry.csv"
        df.to_csv(out_path, index=False)
        return out_path

    def export_file_inventory(self, inventory_records: List[Dict[str, Any]]) -> Path:
        """Exports dataset_file_inventory.csv."""
        df = pd.DataFrame(inventory_records)
        out_path = self.output_dir / "dataset_file_inventory.csv"
        df.to_csv(out_path, index=False)
        return out_path

    def export_column_dictionary(self, column_records: List[Dict[str, Any]]) -> Path:
        """Exports dataset_columns.csv."""
        df = pd.DataFrame(column_records)
        out_path = self.output_dir / "dataset_columns.csv"
        df.to_csv(out_path, index=False)
        return out_path

    def export_quality_summary(self, quality_records: List[Dict[str, Any]]) -> Path:
        """Exports dataset_quality_summary.csv."""
        df = pd.DataFrame(quality_records)
        out_path = self.output_dir / "dataset_quality_summary.csv"
        df.to_csv(out_path, index=False)
        return out_path

    def export_domain_matrix(self, domain_records: List[Dict[str, Any]]) -> Path:
        """Exports dataset_domain_matrix.csv."""
        df = pd.DataFrame(domain_records)
        out_path = self.output_dir / "dataset_domain_matrix.csv"
        df.to_csv(out_path, index=False)
        return out_path

    def export_label_registry(self, label_records: List[Dict[str, Any]]) -> Path:
        """Exports dataset_label_registry.csv."""
        df = pd.DataFrame(label_records)
        out_path = self.output_dir / "dataset_label_registry.csv"
        df.to_csv(out_path, index=False)
        return out_path

    def export_sensor_coverage_matrix(self, coverage_records: List[Dict[str, Any]]) -> Path:
        """Exports sensor_coverage_matrix.csv."""
        df = pd.DataFrame(coverage_records)
        out_path = self.output_dir / "sensor_coverage_matrix.csv"
        df.to_csv(out_path, index=False)
        return out_path

    def export_capability_mapping(self, mapping_records: List[Dict[str, Any]]) -> Path:
        """Exports dataset_capability_mapping.csv."""
        df = pd.DataFrame(mapping_records)
        out_path = self.output_dir / "dataset_capability_mapping.csv"
        df.to_csv(out_path, index=False)
        return out_path
