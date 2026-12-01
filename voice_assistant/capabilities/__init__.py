"""SPECTAR Live Capability Surface & Authorization Policy Registry."""

from .registry import (
    PermissionClass,
    CapabilitySpec,
    CapabilityRegistry,
    default_capability_registry,
)

__all__ = [
    "PermissionClass",
    "CapabilitySpec",
    "CapabilityRegistry",
    "default_capability_registry",
]
