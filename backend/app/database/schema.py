"""
Project SPECTAR - Database Schema Definitions
==============================================
Foundational SQLite schema for operational state, dataset catalog,
model registry, and audit logging.
"""

SCHEMA_VERSION = 4

INIT_STATEMENTS = [
    # 1. System Metadata & Schema Tracking
    """
    CREATE TABLE IF NOT EXISTS system_metadata (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,

    # 2. Registered Datasets Catalog
    """
    CREATE TABLE IF NOT EXISTS datasets (
        dataset_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        domain_tier TEXT NOT NULL,
        engine_type TEXT NOT NULL,
        format TEXT NOT NULL,
        file_path TEXT NOT NULL,
        records_count INTEGER DEFAULT 0,
        sampling_rate_hz REAL DEFAULT 1.0,
        is_synthetic BOOLEAN DEFAULT 0,
        registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,

    # 3. Engine Configurations (Baseline Austro AE330 Specs)
    """
    CREATE TABLE IF NOT EXISTS engine_configs (
        config_id TEXT PRIMARY KEY,
        engine_model TEXT NOT NULL,
        regulatory_tcds TEXT NOT NULL,
        displacement_cm3 INTEGER NOT NULL,
        rated_power_hp REAL NOT NULL,
        max_takeoff_rpm INTEGER NOT NULL,
        max_continuous_rpm INTEGER NOT NULL,
        min_oil_pressure_bar REAL NOT NULL,
        max_oil_pressure_bar REAL NOT NULL,
        max_oil_temp_c REAL NOT NULL,
        max_coolant_temp_c REAL NOT NULL,
        is_active BOOLEAN DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,

    # 4. Telemetry Replay & Live Streaming Sessions
    """
    CREATE TABLE IF NOT EXISTS telemetry_sessions (
        session_id TEXT PRIMARY KEY,
        scenario_name TEXT NOT NULL,
        engine_model TEXT NOT NULL,
        status TEXT NOT NULL,
        start_tick INTEGER DEFAULT 0,
        current_tick INTEGER DEFAULT 0,
        speed_multiplier REAL DEFAULT 1.0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,

    # 5. Machine Learning Model Registry
    """
    CREATE TABLE IF NOT EXISTS model_registry (
        model_id TEXT PRIMARY KEY,
        subsystem TEXT NOT NULL,
        algorithm TEXT NOT NULL,
        version TEXT NOT NULL,
        file_path TEXT NOT NULL,
        accuracy_metric TEXT,
        metric_value REAL,
        parameters_json TEXT,
        is_active BOOLEAN DEFAULT 1,
        registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,

    # 6. Audit & Diagnostic Event Logs
    """
    CREATE TABLE IF NOT EXISTS audit_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        event_type TEXT NOT NULL,
        severity TEXT NOT NULL,
        subsystem TEXT NOT NULL,
        session_id TEXT,
        details_json TEXT
    );
    """,

    # 7. Telemetry Observations (Phase 8 Ingestion Storage)
    """
    CREATE TABLE IF NOT EXISTS telemetry_observations (
        message_id TEXT PRIMARY KEY,
        source_id TEXT NOT NULL,
        source_mode TEXT NOT NULL,
        engine_id TEXT NOT NULL,
        recording_id TEXT,
        sequence_number INTEGER,
        timestamp REAL NOT NULL,
        ingestion_timestamp REAL NOT NULL,
        canonical_payload_json TEXT NOT NULL,
        raw_payload_json TEXT NOT NULL,
        units_json TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,

    # 8. Digital Twin State Snapshots (Phase 8 State History)
    """
    CREATE TABLE IF NOT EXISTS twin_state_snapshots (
        snapshot_id TEXT PRIMARY KEY,
        engine_id TEXT NOT NULL,
        state_version INTEGER NOT NULL,
        timestamp REAL NOT NULL,
        source_mode TEXT NOT NULL,
        state_vector_json TEXT NOT NULL,
        residuals_json TEXT NOT NULL,
        z_scores_json TEXT NOT NULL,
        health_index REAL NOT NULL,
        diagnostic_advisory TEXT,
        validity_status TEXT NOT NULL,
        is_valid BOOLEAN NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,

    # 9. Operational & Diagnostic Events
    """
    CREATE TABLE IF NOT EXISTS telemetry_events (
        event_id TEXT PRIMARY KEY,
        event_type TEXT NOT NULL,
        severity TEXT NOT NULL,
        timestamp REAL NOT NULL,
        source_mode TEXT NOT NULL,
        subsystem TEXT NOT NULL,
        message TEXT NOT NULL,
        engine_id TEXT NOT NULL,
        channel TEXT,
        details_json TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,

    # 10. Engine Health Assessments (Phase 9)
    """
    CREATE TABLE IF NOT EXISTS health_assessments (
        assessment_id TEXT PRIMARY KEY,
        engine_id TEXT NOT NULL,
        timestamp REAL NOT NULL,
        health_index REAL NOT NULL,
        overall_state TEXT NOT NULL,
        degradation_velocity REAL NOT NULL,
        uncertainty_bounds_json TEXT NOT NULL,
        subsystem_scores_json TEXT NOT NULL,
        diagnostic_summary TEXT NOT NULL,
        recommended_action TEXT NOT NULL,
        provenance_reference_json TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,

    # 11. Diagnostic Fault Hypotheses (Phase 9)
    """
    CREATE TABLE IF NOT EXISTS diagnostic_hypotheses (
        hypothesis_id TEXT PRIMARY KEY,
        engine_id TEXT NOT NULL,
        fault_code TEXT NOT NULL,
        fault_name TEXT NOT NULL,
        subsystem TEXT NOT NULL,
        severity TEXT NOT NULL,
        state TEXT NOT NULL,
        confidence REAL NOT NULL,
        peak_confidence REAL NOT NULL,
        first_detected_timestamp REAL NOT NULL,
        last_updated_timestamp REAL NOT NULL,
        consecutive_frames INTEGER NOT NULL,
        supporting_evidence_json TEXT,
        conflicting_evidence_json TEXT,
        recommended_action TEXT,
        notes_json TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,

    # 12. Mission Profiles Catalog (Phase 10)
    """
    CREATE TABLE IF NOT EXISTS mission_profiles (
        mission_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        platform_id TEXT NOT NULL,
        engine_config_id TEXT NOT NULL,
        version TEXT NOT NULL,
        fuel_capacity_l REAL,
        cruise_speed_kmh REAL,
        total_duration_s REAL NOT NULL,
        profile_json TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,

    # 13. Mission Reliability Assessments (Phase 10)
    """
    CREATE TABLE IF NOT EXISTS mission_assessments (
        assessment_id TEXT PRIMARY KEY,
        mission_id TEXT NOT NULL,
        engine_id TEXT NOT NULL,
        timestamp REAL NOT NULL,
        state TEXT NOT NULL,
        state_rationale TEXT NOT NULL,
        risk_category TEXT NOT NULL,
        power_margin_kw REAL,
        assessment_json TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """
]
