"""
PROJECT SPECTAR - Voice Assistant Entity Extractor
Extracts domain-specific aerospace parameters, flight IDs, speed/seek values, export formats,
and page routes from natural language utterances.
"""

import re
from typing import Dict, Any, List, Optional


class EntityExtractor:
    """Extracts sensor channels, subsystems, flight IDs, stream args, and page routes."""

    # Ordered longest/most-specific phrases first so exact matches beat short substrings
    SENSOR_MAPPINGS = {
        "cylinder head temperature": "cylinder_head_temperature_c",
        "cylinder temperature": "cylinder_head_temperature_c",
        "cylinder temp": "cylinder_head_temperature_c",
        "cylinder head": "cylinder_head_temperature_c",
        "exhaust gas temperature": "exhaust_gas_temperature_c",
        "exhaust temperature": "exhaust_gas_temperature_c",
        "exhaust gas": "exhaust_gas_temperature_c",
        "exhaust": "exhaust_gas_temperature_c",
        "manifold pressure": "manifold_pressure_bar",
        "oil temperature": "oil_temperature_c",
        "oil temp": "oil_temperature_c",
        "oil pressure": "oil_pressure_bar",
        "coolant temperature": "coolant_temperature_c",
        "coolant temp": "coolant_temperature_c",
        "coolant": "coolant_temperature_c",
        "crankshaft speed": "engine_speed_rpm",
        "engine speed": "engine_speed_rpm",
        "crankshaft": "engine_speed_rpm",
        "fuel flow": "fuel_flow_lph",
        "fuel burn": "fuel_flow_lph",
        "bus voltage": "bus_voltage_v",
        "voltage": "bus_voltage_v",
        "vibration": "vibration_g",
        "indicated airspeed": "indicated_airspeed_mps",
        "airspeed": "indicated_airspeed_mps",
        "altitude": "altitude_m",
        "ambient temperature": "ambient_temperature_c",
        "oat": "ambient_temperature_c",
        "cht": "cylinder_head_temperature_c",
        "egt": "exhaust_gas_temperature_c",
        "map": "manifold_pressure_bar",
        "boost": "manifold_pressure_bar",
        "rpm": "engine_speed_rpm",
        "speed": "engine_speed_rpm",
    }

    PAGE_MAPPINGS = {
        "live monitoring": "live-telemetry",
        "live telemetry": "live-telemetry",
        "monitoring": "live-telemetry",
        "telemetry": "live-telemetry",
        "digital twin": "digital-twin",
        "schematic": "digital-twin",
        "twin": "digital-twin",
        "engine health": "engine-health",
        "ehi": "engine-health",
        "fault diagnosis": "fault-diagnosis",
        "diagnosis": "fault-diagnosis",
        "faults": "fault-diagnosis",
        "evidence": "fault-diagnosis",
        "predictive analysis": "predictive-analysis",
        "prognostics": "predictive-analysis",
        "predictive": "predictive-analysis",
        "mission reliability": "mission-reliability",
        "reliability": "mission-reliability",
        "mission": "mission-reliability",
        "risk": "mission-reliability",
        "historical data": "historical-data",
        "event log": "historical-data",
        "history": "historical-data",
        "events": "historical-data",
        "reports": "reports",
        "debrief": "reports",
        "report": "reports",
        "settings": "settings",
        "configuration": "settings",
        "config": "settings",
        "overview": "overview",
        "executive": "overview",
        "dashboard": "overview",
        "health": "engine-health",
    }

    SUBSYSTEM_MAPPINGS = {
        "cooling": "cooling",
        "radiator": "cooling",
        "coolant": "cooling",
        "lubrication": "lubrication",
        "oil": "lubrication",
        "common rail": "fuel",
        "injector": "fuel",
        "fuel": "fuel",
        "turbocharger": "turbocharger",
        "wastegate": "turbocharger",
        "induction": "turbocharger",
        "turbo": "turbocharger",
        "mechanical": "mechanical",
        "piston": "mechanical",
        "cylinder": "mechanical",
    }

    FLIGHT_SYNONYMS = {
        "flight 1": "FLIGHT-001",
        "flight one": "FLIGHT-001",
        "flight 2": "FLIGHT-002",
        "flight two": "FLIGHT-002",
        "oil cooler flight": "FLIGHT-002",
        "flight 3": "FLIGHT-003",
        "flight three": "FLIGHT-003",
        "rough engine flight": "FLIGHT-003",
        "flight 4": "FLIGHT-004",
        "flight four": "FLIGHT-004",
        "flight 5": "FLIGHT-005",
        "flight five": "FLIGHT-005",
        "alfa": "FLIGHT-005",
        "carbonz": "FLIGHT-005",
        "electric uav": "FLIGHT-005",
        "normal simulation": "SIM-AE330-001",
        "normal scenario": "SIM-AE330-001",
        "sim 1": "SIM-AE330-001",
        "overheating scenario": "SIM-AE330-002",
        "overheat scenario": "SIM-AE330-002",
        "overheating simulation": "SIM-AE330-002",
        "sim 2": "SIM-AE330-002",
        "low oil pressure scenario": "SIM-AE330-003",
        "oil pressure scenario": "SIM-AE330-003",
        "low oil simulation": "SIM-AE330-003",
        "sim 3": "SIM-AE330-003",
        "misfire scenario": "SIM-AE330-004",
        "misfire simulation": "SIM-AE330-004",
        "vibration scenario": "SIM-AE330-004",
        "sim 4": "SIM-AE330-004",
    }

    def extract(self, text: str) -> Dict[str, Any]:
        normalized = text.lower().strip()
        entities: Dict[str, Any] = {}

        # 1. Explicit Flight / Simulation IDs & Synonyms
        id_match = re.search(r"\b(flight[-\s]?0*\d+|sim[-\s]?ae330[-\s]?0*\d+)\b", normalized)
        if id_match:
            raw_id = id_match.group(1).upper().replace(" ", "-")
            if raw_id.startswith("FLIGHT") and "-" not in raw_id:
                num = re.sub(r"\D", "", raw_id)
                raw_id = f"FLIGHT-{int(num):03d}" if num else raw_id
            elif raw_id.startswith("FLIGHT-"):
                num = re.sub(r"\D", "", raw_id)
                if num:
                    raw_id = f"FLIGHT-{int(num):03d}"
            elif raw_id.startswith("SIM"):
                nums = re.findall(r"\d+", raw_id)
                if len(nums) >= 2:
                    raw_id = f"SIM-AE330-{int(nums[-1]):03d}"
                elif len(nums) == 1:
                    raw_id = f"SIM-AE330-{int(nums[0]):03d}"
            entities["flight_id"] = raw_id
        else:
            for phrase, fid in self.FLIGHT_SYNONYMS.items():
                if re.search(r"\b" + re.escape(phrase) + r"\b", normalized):
                    entities["flight_id"] = fid
                    break

        # 2. Specific cylinder numbering (CHT1..4, EGT1..4)
        cyl_match = re.search(r"\b(cht|egt|cylinder)\s*#?\s*([1-4])\b", normalized)
        if cyl_match:
            prefix = "cht" if cyl_match.group(1) in ("cht", "cylinder") else "egt"
            entities["sensor_channel"] = f"{prefix}_{cyl_match.group(2)}_c"
            entities["matched_sensor_phrase"] = cyl_match.group(0)

        # 3. General multi-sensor extraction (supports multiple channels for charting)
        matched_channels: List[str] = []
        if "sensor_channel" in entities:
            matched_channels.append(entities["sensor_channel"])

        for phrase, canonical_key in self.SENSOR_MAPPINGS.items():
            # Avoid mistaking 'playback speed' or 'speed 5x' for crankshaft speed
            if phrase == "speed" and re.search(r"\b(playback|replay|stream)\s+speed|\bspeed\s+(to\s+)?\d", normalized):
                continue
            pattern = r"\b" + re.escape(phrase) + r"\b"
            if re.search(pattern, normalized):
                if "sensor_channel" not in entities:
                    entities["sensor_channel"] = canonical_key
                    entities["matched_sensor_phrase"] = phrase
                if canonical_key not in matched_channels:
                    matched_channels.append(canonical_key)

        if matched_channels:
            entities["sensor_channels"] = matched_channels

        # Generic temperature phrase hint (used with follow-up context if no specific channel named)
        if "sensor_channel" not in entities and re.search(r"\b(temperature|temp)\b", normalized):
            entities["generic_temperature_query"] = True

        # 4. Navigation Page Extraction
        for phrase, page_id in self.PAGE_MAPPINGS.items():
            pattern = r"\b" + re.escape(phrase) + r"\b"
            if re.search(pattern, normalized):
                entities["target_page"] = page_id
                break

        # 5. Subsystem Extraction
        for phrase, sub_id in self.SUBSYSTEM_MAPPINGS.items():
            pattern = r"\b" + re.escape(phrase) + r"\b"
            if re.search(pattern, normalized):
                entities["subsystem"] = sub_id
                break

        # 6. Stream / Simulation Controls & Parameters
        spd_match = re.search(r"\b(?:speed(?:\s+to)?|at)\s*(\d+(?:\.\d+)?)\s*x?\b|\b(\d+(?:\.\d+)?)\s*x\s*(?:speed|replay|playback)?\b", normalized)
        if spd_match:
            val_str = spd_match.group(1) or spd_match.group(2)
            try:
                entities["speed_multiplier"] = float(val_str)
            except ValueError:
                pass

        seek_match = re.search(r"\b(?:seek|jump|skip|go)\s+(?:to\s+)?(?:frame|index|step|observation|row|t\+)?\s*(\d+)\b", normalized)
        if seek_match:
            try:
                entities["seek_index"] = int(seek_match.group(1))
            except ValueError:
                pass

        if re.search(r"\b(start|begin|run|play)\s+(?:the\s+|a\s+|this\s+)?(replay|simulation|stream|playback)\b", normalized):
            entities["replay_action"] = "start"
        elif re.search(r"\b(stop|halt|end)\s+(?:the\s+|a\s+|this\s+)?(replay|simulation|stream|playback)\b", normalized):
            entities["replay_action"] = "stop"
        elif re.search(r"\b(pause|hold)\s+(?:the\s+|a\s+|this\s+)?(replay|simulation|stream|playback)\b", normalized):
            entities["replay_action"] = "pause"
        elif re.search(r"\b(resume|continue)\s+(?:the\s+|a\s+|this\s+)?(replay|simulation|stream|playback)\b", normalized):
            entities["replay_action"] = "resume"
        elif re.search(r"\b(reset|restart)\s+(?:the\s+|a\s+|this\s+)?(replay|simulation|stream|playback|flight)\b", normalized):
            entities["replay_action"] = "reset"
        elif re.search(r"\b(step|next\s+frame|advance\s+(?:1|one)\s+frame)\b", normalized):
            entities["replay_action"] = "step"
        elif "seek_index" in entities:
            entities["replay_action"] = "seek"
        elif "speed_multiplier" in entities:
            entities["replay_action"] = "speed"

        # 7. Export Format Extraction
        fmt_match = re.search(r"\b(pdf|csv|markdown|md|json)\b", normalized)
        if fmt_match:
            fmt = fmt_match.group(1)
            entities["export_format"] = "markdown" if fmt == "md" else fmt

        return entities


default_entity_extractor = EntityExtractor()
