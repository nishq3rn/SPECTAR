"""
PROJECT SPECTAR — Central Flight Data Repository
Manages discovery, search, filtering, provenance metadata, and normalized loading of curated flights.
Strictly prevents dataset fabrication and maintains clear separation between Category A real flights
and Category D simulation/demonstration datasets.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from .normalization_engine import FlightNormalizationEngine, NormalizedFlightDataset


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
CATALOG_PATH = ROOT_DIR / "data" / "flights" / "flight_catalog.json"


class FlightRepository:
    """Central catalog and loader for normalized flight datasets."""

    def __init__(self, catalog_path: Optional[Path] = None):
        self.catalog_path = catalog_path or CATALOG_PATH
        self.normalizer = FlightNormalizationEngine()
        self._catalog_payload: Dict[str, Any] = {}
        self._flights_by_id: Dict[str, Dict[str, Any]] = {}
        self._loaded_cache: Dict[str, NormalizedFlightDataset] = {}
        self.reload_catalog()

    def reload_catalog(self) -> None:
        if not self.catalog_path.exists():
            self._catalog_payload = {"dataset_classification": {}, "flights": []}
            self._flights_by_id = {}
            return
        with open(self.catalog_path, "r", encoding="utf-8") as f:
            self._catalog_payload = json.load(f)
        self._flights_by_id = {
            item["flight_id"]: item for item in self._catalog_payload.get("flights", [])
        }

    def get_dataset_classification(self) -> Dict[str, Any]:
        return self._catalog_payload.get("dataset_classification", {})

    def list_flights(
        self,
        search: Optional[str] = None,
        category: Optional[str] = None,
        engine_profile: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        results = list(self._flights_by_id.values())
        if category and category != "ALL":
            results = [f for f in results if f.get("category") == category]
        if engine_profile and engine_profile != "ALL":
            results = [f for f in results if f.get("engine_profile") == engine_profile]
        if search:
            q = search.lower().strip()
            results = [
                f for f in results
                if q in f.get("flight_id", "").lower()
                or q in f.get("title", "").lower()
                or q in f.get("dataset_source", "").lower()
                or q in f.get("maintenance_label", "").lower()
                or q in f.get("engine_or_aircraft", "").lower()
            ]
        return results

    def get_flight_metadata(self, flight_id: str) -> Optional[Dict[str, Any]]:
        meta = self._flights_by_id.get(flight_id)
        if not meta:
            return None
        enriched = dict(meta)
        # Attach normalized channel details if loaded (or inspect channel aliases fast)
        norm = self._loaded_cache.get(flight_id)
        if norm:
            enriched["available_channels"] = norm.available_channels
            enriched["unavailable_channels"] = norm.unavailable_channels
            enriched["validation"] = norm.validation.to_dict()
            enriched["channel_metadata"] = {k: v.to_dict() for k, v in norm.channel_metadata.items()}
        else:
            # Infer canonical channel availability directly from raw columns without loading whole file if large
            raw_cols = set(meta.get("raw_columns", []))
            raw_cols_lower = {c.lower().strip() for c in raw_cols}
            avail = []
            unavail = []
            for cname, cdef in self.normalizer.canonical_defs.items():
                aliases = cdef.get("aliases", [cname])
                if any((a in raw_cols or a.lower().strip() in raw_cols_lower) for a in aliases):
                    avail.append(cname)
                else:
                    unavail.append(cname)
            enriched["available_channels"] = avail
            enriched["unavailable_channels"] = unavail
        return enriched

    def load_flight(self, flight_id: str, force_reload: bool = False) -> NormalizedFlightDataset:
        meta = self._flights_by_id.get(flight_id)
        if not meta:
            raise KeyError(f"Flight ID '{flight_id}' does not exist in SPECTAR FlightRepository.")
        if not force_reload and flight_id in self._loaded_cache:
            return self._loaded_cache[flight_id]
        normalized = self.normalizer.load_and_normalize(meta)
        self._loaded_cache[flight_id] = normalized
        return normalized


default_flight_repository = FlightRepository()
