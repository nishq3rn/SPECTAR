"""
PROJECT SPECTAR — Flight Data Infrastructure Package
Central repository and normalization engine for recorded and simulated flight datasets.
"""

from .normalization_engine import FlightNormalizationEngine, NormalizedFlightDataset
from .flight_repository import FlightRepository, default_flight_repository

__all__ = [
    "FlightNormalizationEngine",
    "NormalizedFlightDataset",
    "FlightRepository",
    "default_flight_repository",
]
