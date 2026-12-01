"""
PROJECT SPECTAR - Telemetry Queue Backpressure Policies
"""

from enum import Enum


class BackpressurePolicy(str, Enum):
    DROP_OLDEST = "DROP_OLDEST"  # Real-time priority: evicts oldest packet to maintain freshness
    DROP_LATEST = "DROP_LATEST"  # Sheds newly arriving packets until congestion clears
    BLOCK = "BLOCK"              # Lossless replay priority: blocks producer until space frees up
