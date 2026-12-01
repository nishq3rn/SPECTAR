"""
Project SPECTAR - Dataset Discovery & File Inventory.
Recursively scans target directories, identifies scientific data formats,
computes cryptographic checksums, and catalogues file metadata.
"""

import os
import hashlib
from pathlib import Path
from typing import Dict, List, Any, Optional


SUPPORTED_EXTENSIONS = {
    ".csv": "CSV",
    ".parquet": "PARQUET",
    ".txt": "TXT_DELIMITED",
    ".mat": "MATLAB_BINARY",
    ".json": "JSON",
    ".zip": "ARCHIVE_ZIP",
    ".gz": "ARCHIVE_GZ",
    ".tar": "ARCHIVE_TAR",
}


class DatasetDiscovery:
    """Discovers, inventories, and verifies files across the workspace."""

    def __init__(self, workspace_root: Path):
        self.workspace_root = Path(workspace_root).resolve()

    def compute_sha256(self, file_path: Path, max_bytes: int = 10_000_000) -> str:
        """Computes SHA256 checksum in chunks. If file > max_bytes, computes over first chunk for speed."""
        hasher = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                bytes_read = 0
                while chunk := f.read(65536):
                    hasher.update(chunk)
                    bytes_read += len(chunk)
                    if bytes_read >= max_bytes:
                        break
            return hasher.hexdigest()
        except Exception as e:
            return f"ERROR_HASHING: {str(e)}"

    def identify_format(self, path: Path) -> str:
        """Identifies file format based on extension and naming conventions."""
        suffix = path.suffix.lower()
        if suffix in SUPPORTED_EXTENSIONS:
            return SUPPORTED_EXTENSIONS[suffix]
        if path.name.endswith(".tar.gz"):
            return "ARCHIVE_TAR_GZ"
        return "UNKNOWN"

    def scan_directory(
        self,
        directory: Path,
        dataset_id: str,
        recursive: bool = True,
        compute_hashes: bool = True,
        max_files: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Scans a specific dataset directory and inventories all discovered files."""
        dir_path = Path(directory)
        if not dir_path.is_absolute():
            dir_path = self.workspace_root / dir_path

        inventory = []
        if not dir_path.exists():
            return inventory

        walker = os.walk(dir_path) if recursive else [(str(dir_path), [], os.listdir(dir_path))]

        file_count = 0
        for root, _, files in walker:
            for file_name in sorted(files):
                if file_name.startswith(".") or file_name.endswith(".DS_Store"):
                    continue

                full_path = Path(root) / file_name
                rel_path = full_path.relative_to(self.workspace_root)
                file_format = self.identify_format(full_path)

                size_bytes = full_path.stat().st_size
                sha256 = self.compute_sha256(full_path) if compute_hashes else "SKIPPED"

                inventory.append({
                    "dataset_id": dataset_id,
                    "file_name": file_name,
                    "relative_path": str(rel_path),
                    "file_format": file_format,
                    "size_bytes": size_bytes,
                    "size_mb": round(size_bytes / (1024 * 1024), 3),
                    "sha256_checksum": sha256,
                })

                file_count += 1
                if max_files and file_count >= max_files:
                    return inventory

        return inventory

    def discover_all_sources(self, source_map: Dict[str, str]) -> Dict[str, List[Dict[str, Any]]]:
        """Scans all registered dataset directories and returns unified inventory."""
        results = {}
        for dataset_id, rel_dir in source_map.items():
            results[dataset_id] = self.scan_directory(Path(rel_dir), dataset_id)
        return results
