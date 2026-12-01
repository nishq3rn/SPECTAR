"""
PROJECT SPECTAR - Diagnostic Evidence Validator
Enforces Sensor Quality Gating, physical consistency rules, and domain firewalls
on all incoming diagnostic evidence items before decision fusion.
"""

from typing import Dict, List, Set, Optional, Any, Tuple
import logging
from .evidence_schema import DiagnosticEvidenceItem, EvidenceSourceType, EvidencePolarity
from telemetry.quality.sensor_quality import ChannelQualityReport, QualityStatus

logger = logging.getLogger("spectar.diagnostics.validator")


class EvidenceValidator:
    """Gates and sanitizes diagnostic evidence using sensor quality reports and physical rules."""

    def __init__(self):
        # Sensor channels linked to specific physical variables
        self.channel_dependency_map: Dict[str, List[str]] = {
            "FAULT_RAD_FOULING": ["coolant_temperature_c", "oil_temperature_c"],
            "FAULT_COOLANT_LEAK": ["coolant_temperature_c", "cylinder_head_temperature_c"],
            "FAULT_OIL_PRESS_LOSS": ["oil_pressure_bar", "engine_speed_rpm"],
            "FAULT_OIL_OVERHEAT": ["oil_temperature_c", "oil_pressure_bar"],
            "FAULT_INTAKE_RESTRICTION": ["manifold_pressure_bar", "engine_speed_rpm"],
            "FAULT_TURBO_WASTEGATE": ["manifold_pressure_bar"],
            "FAULT_INJECTOR_COKING": ["fuel_flow_lph"],
            "FAULT_FUEL_PRESSURE_DROP": ["fuel_flow_lph", "engine_speed_rpm"],
            "FAULT_HIGH_VIBRATION": ["engine_speed_rpm"],
            "FAULT_GOVERNOR_HUNTING": ["engine_speed_rpm"],
            "FAULT_CYLINDER_MISFIRE": ["engine_speed_rpm"],
        }
        self.degraded_statuses = {
            QualityStatus.OUT_OF_BOUNDS,
            QualityStatus.STUCK_VALUE,
            QualityStatus.MISSING,
            QualityStatus.SUSPECT_SPIKE,
            QualityStatus.EXCESSIVE_NOISE,
        }

    def validate_evidence(
        self,
        evidence_items: List[DiagnosticEvidenceItem],
        quality_reports: Optional[Dict[str, ChannelQualityReport]] = None,
        operational_domain: str = "AERO_PISTON",
    ) -> Tuple[List[DiagnosticEvidenceItem], List[DiagnosticEvidenceItem]]:
        """
        Validates evidence against sensor quality gates and operational domain.
        Returns:
            (valid_items, quarantined_items)
        """
        valid_items: List[DiagnosticEvidenceItem] = []
        quarantined_items: List[DiagnosticEvidenceItem] = []

        degraded_channels: Set[str] = set()
        if quality_reports:
            for ch, rep in quality_reports.items():
                if rep.status in self.degraded_statuses:
                    degraded_channels.add(ch)

        for item in evidence_items:
            # Check 1: Sensor Quality Gate
            # If the evidence is a physics residual or AI classification for a mechanical fault,
            # but depends on a degraded sensor, invalidate the evidence!
            if item.source_type in (
                EvidenceSourceType.PHYSICS_RESIDUAL,
                EvidenceSourceType.AI_FAULT_CLASSIFIER,
                EvidenceSourceType.AI_ANOMALY_DETECTOR,
            ):
                dependent_channels = self.channel_dependency_map.get(item.target_fault, [])
                compromised = [c for c in dependent_channels if c in degraded_channels]
                if compromised:
                    item.is_valid = False
                    item.invalidation_reason = (
                        f"Sensor quality gate failure: Dependent channel(s) {', '.join(compromised)} "
                        f"degraded in telemetry stream. Suppressing mechanical alarm."
                    )
                    quarantined_items.append(item)
                    continue

            # Check 2: Domain Firewall Gate
            domain_upper = operational_domain.upper()
            if "AUTOMOTIVE" in domain_upper or "MARINE" in domain_upper or "ELECTRIC" in domain_upper:
                # Restrict cross-domain evidence
                if item.target_fault.startswith("FAULT_") and not item.target_fault.startswith("FAULT_SENSOR"):
                    item.confidence *= 0.35  # Heavily discount uncertified cross-domain evidence
                    item.description += f" [CROSS-DOMAIN DISCOUNT: {operational_domain}]"

            # Check 3: Plausible Confidence Range
            if item.confidence < 0.05:
                item.is_valid = False
                item.invalidation_reason = "Evidence confidence below noise floor (< 0.05)."
                quarantined_items.append(item)
                continue

            valid_items.append(item)

        return valid_items, quarantined_items


default_evidence_validator = EvidenceValidator()
