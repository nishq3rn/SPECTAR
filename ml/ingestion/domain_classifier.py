"""
Project SPECTAR - Domain Compatibility & Propulsion Classifier.
Maps engine architectures, thermodynamic cycles, aspiration systems,
fuel types, and test environments across candidate datasets.
"""

from typing import Dict, Any


DOMAIN_PROFILES = {
    "ngafid_fleet": {
        "dataset_name": "NGAFID General Aviation Maintenance Archive",
        "evidentiary_tier": "TIER_1_REAL_FLIGHT_EVIDENCE",
        "propulsion_type": "Aero-Piston (Lycoming / Continental 4-6 cyl)",
        "combustion_cycle": "4-Stroke Otto (Spark Ignition)",
        "fuel_type": "100LL Aviation Gasoline (Avgas)",
        "aspiration": "Naturally Aspirated & Turbocharged",
        "test_environment": "Real General Aviation Flight Operations",
        "cooling_type": "Air-Cooled Cylinders",
        "aerospace_relevance": "HIGH - Genuine in-flight thermal, electrical, and maintenance records",
        "domain_gap_notes": "Air-cooled Avgas vs Austro AE330 liquid-cooled Jet-A1 common rail diesel. Provides multi-cylinder dispersion and real maintenance ground truth.",
    },
    "liu_ice": {
        "dataset_name": "Linköping University IC Engine Benchmark",
        "evidentiary_tier": "TIER_2_GROUND_TEST_BENCH",
        "propulsion_type": "Automotive IC Engine Dynamometer Bench",
        "combustion_cycle": "4-Stroke Turbocharged SI",
        "fuel_type": "Gasoline",
        "aspiration": "Turbocharged with Intercooler & Wastegate",
        "test_environment": "Laboratory Dynamometer (FTP-75 & WLTP Drive Cycles)",
        "cooling_type": "Liquid-Cooled",
        "aerospace_relevance": "MODERATE - Calibrated manifold leaks, intercooler pressure, and sensor scaling faults",
        "domain_gap_notes": "Automotive drive cycle vs steady UAV loiter. Matches turbocharger boost and intake manifold physics of Austro AE330.",
    },
    "engine_fault_db": {
        "dataset_name": "EngineFaultDB Laboratory Spark-Ignition Benchmark",
        "evidentiary_tier": "TIER_2_GROUND_TEST_BENCH",
        "propulsion_type": "Automotive C14NE 1.4L 4-Cylinder SI",
        "combustion_cycle": "4-Stroke Otto",
        "fuel_type": "Gasoline",
        "aspiration": "Naturally Aspirated",
        "test_environment": "Laboratory Stationary Engine Bench",
        "cooling_type": "Liquid-Cooled",
        "aerospace_relevance": "MODERATE - Misfire, lambda emissions, air-fuel ratio imbalances",
        "domain_gap_notes": "Automotive stationary engine. Provides ground truth for spark misfire and lambda air-fuel ratio deviations.",
    },
    "marine_engine": {
        "dataset_name": "Marine Diesel Engine Fault Dataset",
        "evidentiary_tier": "TIER_2_GROUND_TEST_BENCH",
        "propulsion_type": "Matsui MU323DGSC Marine Diesel",
        "combustion_cycle": "4-Stroke Diesel (Compression Ignition)",
        "fuel_type": "Heavy Fuel Oil (Marine Diesel)",
        "aspiration": "Turbocharged with Charge Air Cooler",
        "test_environment": "Marine Engine Test Bed",
        "cooling_type": "Seawater/Freshwater Liquid Cooling",
        "aerospace_relevance": "MODERATE - In-cylinder pressure, injector coking, pump cavitation",
        "domain_gap_notes": "Large low-speed marine diesel vs high-speed aero-diesel. Crucial for heavy-fuel compression-ignition dynamics and in-cylinder pressure signatures.",
    },
    "alfa_uav": {
        "dataset_name": "ALFA Autonomous UAV Failure Dataset",
        "evidentiary_tier": "TIER_1_REAL_FLIGHT_EVIDENCE",
        "propulsion_type": "Electric Brushless Motor (Fixed-Wing CarbonZ UAV)",
        "combustion_cycle": "Electric Propulsion (Non-Combustion)",
        "fuel_type": "Lithium Polymer Battery",
        "aspiration": "N/A (Electric)",
        "test_environment": "Real Fixed-Wing Autonomous UAV Flights",
        "cooling_type": "Air-Cooled",
        "aerospace_relevance": "HIGH - Aircraft dynamics during propulsion power loss and RTB glide reachability",
        "domain_gap_notes": "Electric motor cannot validate piston thermodynamics. Strictly used for aircraft-level flight dynamics and Return-To-Base contingency.",
    },
    "3500_default": {
        "dataset_name": "3500-DEFault Diesel Vibration & Acoustic Dataset",
        "evidentiary_tier": "TIER_2_GROUND_TEST_BENCH",
        "propulsion_type": "Multicylinder Diesel Engine",
        "combustion_cycle": "4-Stroke Diesel",
        "fuel_type": "Diesel",
        "aspiration": "Naturally Aspirated / Turbocharged",
        "test_environment": "Acoustic Noise Bench (0 dB to 60 dB SNR)",
        "cooling_type": "Liquid-Cooled",
        "aerospace_relevance": "LOW-MODERATE - Vibration and acoustic feature robustness under extreme noise",
        "domain_gap_notes": "Vibration spectral features only. Tests noise-robust feature extraction for gearbox and piston slap.",
    },
    "nasa_cmapss": {
        "dataset_name": "NASA C-MAPSS Turbofan Degradation Simulation",
        "evidentiary_tier": "TIER_3_SIMULATION_EVIDENCE",
        "propulsion_type": "Commercial Turbofan Jet Engine (C-MAPSS Simulator)",
        "combustion_cycle": "Continuous Brayton Cycle (Jet Engine)",
        "fuel_type": "Aviation Jet Fuel (Jet-A)",
        "aspiration": "High-Bypass Turbofan Compressor",
        "test_environment": "Physics-Based Numerical Simulation (Simulink)",
        "cooling_type": "Air-Cooled Bypass Flow",
        "aerospace_relevance": "METHODOLOGICAL ONLY - Run-to-failure RUL prognostic benchmark",
        "domain_gap_notes": "Turbofan jet engine physics differs fundamentally from reciprocating piston engines. Cannot validate aero-piston thermodynamics; used solely for prognostic RUL algorithm verification.",
    },
    "root_engine_dataset": {
        "dataset_name": "SPECTAR Calibrated Aero-Piston Flight Scenarios",
        "evidentiary_tier": "TIER_3_SIMULATION_EVIDENCE",
        "propulsion_type": "Austro Engine AE330 Aero-Diesel",
        "combustion_cycle": "4-Stroke Diesel (Compression Ignition)",
        "fuel_type": "JET A-1 / JP-8 Heavy Fuel",
        "aspiration": "Turbocharged with Intercooler",
        "test_environment": "1 Hz Calibrated Telemetry Replay Scenarios",
        "cooling_type": "Liquid-Cooled",
        "aerospace_relevance": "VERY HIGH - Direct Austro AE330 flight profile scenarios with injected fault seeds",
        "domain_gap_notes": "Pre-generated baseline scenarios for end-to-end telemetry playback.",
    },
    "open_engine_data": {
        "dataset_name": "OpenEngineData General Aviation Telemetry Portal",
        "evidentiary_tier": "EXTERNAL_REPOSITORY_CANDIDATE",
        "propulsion_type": "General Aviation Piston (Various)",
        "combustion_cycle": "4-Stroke Otto",
        "fuel_type": "100LL Avgas",
        "aspiration": "Various",
        "test_environment": "Private GA Engine Monitor Uploads",
        "cooling_type": "Air-Cooled",
        "aerospace_relevance": "UNAVAILABLE - Requires individual pilot account; no bulk programmatic API",
        "domain_gap_notes": "Proprietary/community portal. Verified as unavailable for automated bulk scientific download.",
    },
}


class DomainClassifier:
    """Classifies datasets by engine architecture and operational domain."""

    @staticmethod
    def get_profile(dataset_id: str) -> Dict[str, Any]:
        """Returns physical domain profile for a dataset identifier."""
        return DOMAIN_PROFILES.get(dataset_id, {
            "dataset_name": dataset_id,
            "evidentiary_tier": "UNKNOWN",
            "propulsion_type": "UNKNOWN",
            "combustion_cycle": "UNKNOWN",
            "fuel_type": "UNKNOWN",
            "aspiration": "UNKNOWN",
            "test_environment": "UNKNOWN",
            "cooling_type": "UNKNOWN",
            "aerospace_relevance": "UNVERIFIED",
            "domain_gap_notes": "Unclassified data source",
        })
