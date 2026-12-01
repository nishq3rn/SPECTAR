"""
PROJECT SPECTAR - Sensor Channel Mapper & Alias Resolver
Maps disparate source-specific channel names and sensor IDs to canonical names.
"""

from typing import Dict, Any, Optional, List
import os
import yaml

DEFAULT_REGISTRY_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "configs",
    "sensor_registry.yaml",
)


class SensorMapper:
    """Resolves channel aliases and provides sensor configuration metadata."""

    def __init__(self, registry_path: Optional[str] = None):
        self.registry_path = registry_path or DEFAULT_REGISTRY_PATH
        self.sensors_by_name: Dict[str, Dict[str, Any]] = {}
        self.sensors_by_id: Dict[str, Dict[str, Any]] = {}
        self.alias_to_canonical: Dict[str, str] = {}
        self._load_registry()

    def _load_registry(self) -> None:
        if not os.path.exists(self.registry_path):
            return

        with open(self.registry_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        sensor_list = data.get("sensors", [])
        for entry in sensor_list:
            cname = entry.get("canonical_name")
            sid = entry.get("sensor_id")
            if not cname:
                continue

            self.sensors_by_name[cname] = entry
            if sid:
                self.sensors_by_id[sid] = entry
                self.alias_to_canonical[sid.lower()] = cname

            self.alias_to_canonical[cname.lower()] = cname

            # Register all declared aliases
            aliases = entry.get("aliases", [])
            for alias in aliases:
                self.alias_to_canonical[alias.lower().strip()] = cname

    def resolve_channel(self, raw_channel_name: str) -> str:
        """
        Maps raw or aliased channel name to SPECTAR canonical name.
        If unknown, returns raw name unchanged.
        """
        key = raw_channel_name.lower().strip()
        return self.alias_to_canonical.get(key, raw_channel_name)

    def get_sensor_info(self, canonical_or_alias: str) -> Optional[Dict[str, Any]]:
        """Retrieves sensor definition dictionary."""
        cname = self.resolve_channel(canonical_or_alias)
        return self.sensors_by_name.get(cname)

    def get_all_canonical_channels(self) -> List[str]:
        """Returns list of all registered canonical sensor channels."""
        return list(self.sensors_by_name.keys())

    def get_plausibility_bounds(self, channel: str) -> Optional[Dict[str, float]]:
        """Returns physical bounds dictionary for a channel if registered."""
        info = self.get_sensor_info(channel)
        if info and "validity_bounds" in info:
            return info["validity_bounds"]
        return None
