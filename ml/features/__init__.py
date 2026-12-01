"""
PROJECT SPECTAR - Feature Engineering Subsystem
Engineering feature extraction, semantic mapping, temporal dynamics,
operating-condition conditioning, signal processing, and model-ready dataset building.
"""

from ml.features.feature_config import FeatureDefinition, WindowConfig, FeatureCategory
from ml.features.semantic_mapping import SensorSemanticMapper
from ml.features.feature_registry import FeatureRegistry
from ml.features.statistical_features import StatisticalFeatureExtractor
from ml.features.temporal_features import TemporalFeatureExtractor
from ml.features.thermal_features import ThermalFeatureExtractor
from ml.features.mechanical_features import MechanicalFeatureExtractor
from ml.features.pressure_features import PressureFeatureExtractor
from ml.features.fuel_features import FuelFeatureExtractor
from ml.features.operating_condition_features import OperatingConditionFeatureExtractor
from ml.features.cross_sensor_features import CrossSensorFeatureExtractor
from ml.features.signal_features import SignalDomainFeatureExtractor
from ml.features.reference_model_features import ReferenceModelFeatureExtractor
from ml.features.feature_validation import FeatureValidator
from ml.features.feature_selection import FeatureSelector
from ml.features.leakage_audit import FeatureLeakageAuditor
from ml.features.realtime_features import RealTimeFeatureBuffer
from ml.features.model_dataset_builder import ModelReadyDatasetBuilder
from ml.features.feature_pipeline import FeaturePipeline

__all__ = [
    "FeatureDefinition",
    "WindowConfig",
    "FeatureCategory",
    "SensorSemanticMapper",
    "FeatureRegistry",
    "StatisticalFeatureExtractor",
    "TemporalFeatureExtractor",
    "ThermalFeatureExtractor",
    "MechanicalFeatureExtractor",
    "PressureFeatureExtractor",
    "FuelFeatureExtractor",
    "OperatingConditionFeatureExtractor",
    "CrossSensorFeatureExtractor",
    "SignalDomainFeatureExtractor",
    "ReferenceModelFeatureExtractor",
    "FeatureValidator",
    "FeatureSelector",
    "FeatureLeakageAuditor",
    "RealTimeFeatureBuffer",
    "ModelReadyDatasetBuilder",
    "FeaturePipeline",
]
