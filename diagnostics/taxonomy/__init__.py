"""
PROJECT SPECTAR - Diagnostic Taxonomy Subsystem
"""

from .fault_registry import (
    SubsystemType,
    FaultSeverity,
    FaultDefinition,
    FaultRegistry,
    default_fault_registry,
)
from .diagnostic_capabilities import (
    CapabilityAssessment,
    DiagnosticCapabilityManager,
    default_capability_manager,
)

__all__ = [
    "SubsystemType",
    "FaultSeverity",
    "FaultDefinition",
    "FaultRegistry",
    "default_fault_registry",
    "CapabilityAssessment",
    "DiagnosticCapabilityManager",
    "default_capability_manager",
]
