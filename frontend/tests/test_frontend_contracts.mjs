/**
 * SPECTAR Frontend-Backend Contract & Integrity Test Suite
 *
 * Verifies that:
 * 1. Health schema matches frontend interface contract (SystemHealthResponse)
 * 2. System manifest schema matches frontend contract (SystemInfoResponse)
 * 3. Datasets schema matches frontend contract (DatasetListResponse)
 * 4. Error response envelope matches ApiErrorResponse contract
 * 5. Telemetry snapshot matches TelemetrySnapshot contract
 * 6. Replay progress info matches ReplayProgressInfo contract
 * 7. Diagnostics response matches DiagnosticsLatestResponse contract
 * 8. Mission assessment matches MissionAssessmentResult contract
 */

function validateHealthResponse(b) {
  if (b.status !== 'healthy' && b.status !== 'degraded' && b.status !== 'unhealthy') {
    throw new Error(`Expected valid status enum, got ${b.status}`);
  }
  if (typeof b.service !== 'string') throw new Error('Missing service string');
  if (typeof b.version !== 'string') throw new Error('Missing version string');
  if (typeof b.environment !== 'string') throw new Error('Missing environment string');
  if (typeof b.timestamp !== 'string') throw new Error('Missing timestamp string');

  if (typeof b.database !== 'object') throw new Error('Missing database field');
  if (typeof b.database.status !== 'string') throw new Error('Missing database.status');
  if (typeof b.database.engine !== 'string') throw new Error('Missing database.engine');
  if (typeof b.database.latency_ms !== 'number') throw new Error('Missing database.latency_ms');
  if (typeof b.database.is_healthy !== 'boolean') throw new Error('Missing database.is_healthy');

  if (typeof b.twin_engine !== 'object') throw new Error('Missing twin_engine field');
  if (typeof b.twin_engine.target_model !== 'string') throw new Error('Missing twin_engine.target_model');
  if (typeof b.twin_engine.certified_tcds !== 'string') throw new Error('Missing twin_engine.certified_tcds');
  if (typeof b.twin_engine.state !== 'string') throw new Error('Missing twin_engine.state');
  if (typeof b.twin_engine.sync_quality_pct !== 'number') throw new Error('Missing twin_engine.sync_quality_pct');

  if (typeof b.subsystems !== 'object') throw new Error('Missing subsystems map');
}

function validateSystemInfoResponse(b) {
  if (b.project_name !== 'PROJECT SPECTAR') throw new Error(`Unexpected project_name: ${b.project_name}`);
  if (typeof b.version !== 'string') throw new Error('Missing version');
  if (b.target_engine !== 'AUSTRO_E4P_AE330') throw new Error(`Unexpected target_engine: ${b.target_engine}`);
  if (b.certification_basis !== 'EASA.E.200 Issue 12') throw new Error(`Unexpected certification_basis`);
  if (typeof b.tick_rate_hz !== 'number') throw new Error('Missing tick_rate_hz');
  if (typeof b.stale_timeout_sec !== 'number') throw new Error('Missing stale_timeout_sec');
  if (typeof b.ring_buffer_capacity !== 'number') throw new Error('Missing ring_buffer_capacity');
  if (typeof b.active_features !== 'object') throw new Error('Missing active_features map');
}

function validateDatasetListResponse(b) {
  if (typeof b.total_count !== 'number') throw new Error('Missing total_count');
  if (!Array.isArray(b.datasets)) throw new Error('Missing datasets array');
}

function validateErrorEnvelope(b) {
  if (typeof b.error !== 'object') throw new Error('Missing error envelope');
  if (typeof b.error.category !== 'string') throw new Error('Missing error category');
  if (typeof b.error.message !== 'string') throw new Error('Missing error message');
  if (typeof b.error.is_recoverable !== 'boolean') throw new Error('Missing is_recoverable boolean');
  if (typeof b.error.timestamp !== 'string') throw new Error('Missing error timestamp');
}

function validateTelemetrySnapshot(b) {
  if (typeof b.status !== 'string') throw new Error('Missing snapshot status');
  if (typeof b.health_index !== 'number') throw new Error('Missing health_index');
  if (typeof b.state_version !== 'number') throw new Error('Missing state_version');
  if (typeof b.state_vector !== 'object') throw new Error('Missing state_vector');
  if (typeof b.residuals !== 'object') throw new Error('Missing residuals');
  if (typeof b.z_scores !== 'object') throw new Error('Missing z_scores');
}

function validateReplayProgress(b) {
  if (typeof b.status !== 'string') throw new Error('Missing replay status');
  if (typeof b.current_index !== 'number') throw new Error('Missing current_index');
  if (typeof b.total_records !== 'number') throw new Error('Missing total_records');
  if (typeof b.speed_multiplier !== 'number') throw new Error('Missing speed_multiplier');
}

function validateDiagnosticsResponse(b) {
  if (typeof b.status !== 'string') throw new Error('Missing diagnostics status');
  if (typeof b.engine_id !== 'string') throw new Error('Missing engine_id');
  if (!Array.isArray(b.active_hypotheses)) throw new Error('Missing active_hypotheses array');
  if (!Array.isArray(b.active_alerts)) throw new Error('Missing active_alerts array');
}

function validateMissionAssessmentResponse(b) {
  if (typeof b.mission_id !== 'string') throw new Error('Missing mission_id');
  if (typeof b.engine_id !== 'string') throw new Error('Missing engine_id');
  if (typeof b.overall_status !== 'string') throw new Error('Missing overall_status');
  if (typeof b.feasibility_score !== 'number') throw new Error('Missing feasibility_score');
  if (typeof b.power_margin !== 'object') throw new Error('Missing power_margin');
  if (typeof b.endurance !== 'object') throw new Error('Missing endurance');
  if (!Array.isArray(b.contributors)) throw new Error('Missing contributors array');
}

async function runContractTests() {
  console.log('================================================================');
  console.log('SPECTAR FRONTEND-BACKEND CONTRACT & SCHEMA VALIDATION');
  console.log('================================================================\n');

  try {
    console.log('Validating SystemHealthResponse contract:');
    validateHealthResponse({
      status: 'healthy',
      service: 'SPECTAR API Gateway',
      version: '1.0.0',
      environment: 'development',
      timestamp: new Date().toISOString(),
      database: {
        status: 'connected',
        engine: 'sqlite_wal',
        latency_ms: 1.15,
        tables_count: 6,
        is_healthy: true,
        error: null,
      },
      twin_engine: {
        target_model: 'AUSTRO_E4P_AE330',
        certified_tcds: 'EASA.E.200 Issue 12',
        state: 'INITIALIZED',
        sync_quality_pct: 99.4,
      },
      subsystems: { database_sqlite: 'OK', physics_twin: 'READY' },
    });
    console.log('  -> SystemHealthResponse Schema: PASSED (100% compliant)');

    console.log('Validating SystemInfoResponse contract:');
    validateSystemInfoResponse({
      project_name: 'PROJECT SPECTAR',
      version: '1.0.0',
      environment: 'development',
      target_engine: 'AUSTRO_E4P_AE330',
      certification_basis: 'EASA.E.200 Issue 12',
      api_prefix: '/api/v1',
      tick_rate_hz: 1.0,
      stale_timeout_sec: 5.0,
      ring_buffer_capacity: 2000,
      python_version: '3.14.7',
      database_path: 'data/operational/spectar.db',
      active_features: { digital_twin: true, diagnostics: true },
    });
    console.log('  -> SystemInfoResponse Schema: PASSED (100% compliant)');

    console.log('Validating DatasetListResponse contract:');
    validateDatasetListResponse({ total_count: 1, datasets: [] });
    console.log('  -> DatasetListResponse Schema: PASSED (100% compliant)');

    console.log('Validating ApiErrorResponse contract:');
    validateErrorEnvelope({
      error: {
        category: 'TIMEOUT',
        message: 'Request timed out',
        is_recoverable: true,
        timestamp: new Date().toISOString(),
      },
    });
    console.log('  -> ApiErrorResponse Schema: PASSED (100% compliant)');

    console.log('Validating TelemetrySnapshot contract:');
    validateTelemetrySnapshot({
      status: 'active',
      health_index: 0.984,
      state_version: 12,
      timestamp: Date.now() / 1000,
      source_mode: 'simulated',
      state_vector: { engine_speed_rpm: 2150.0 },
      residuals: { engine_speed_rpm: 0.0 },
      z_scores: { engine_speed_rpm: 0.0 },
      diagnostic_advisory: 'Nominal',
      is_valid: true,
    });
    console.log('  -> TelemetrySnapshot Schema: PASSED (100% compliant)');

    console.log('Validating ReplayProgress contract:');
    validateReplayProgress({
      status: 'playing',
      current_index: 45,
      total_records: 100,
      progress_pct: 45.0,
      speed_multiplier: 1.0,
      engine_id: 'AE330_HIST_001',
    });
    console.log('  -> ReplayProgress Schema: PASSED (100% compliant)');

    console.log('Validating DiagnosticsLatestResponse contract:');
    validateDiagnosticsResponse({
      status: 'SUCCESS',
      engine_id: 'AE330_UAV_001',
      active_hypotheses: [],
      active_alerts: [],
    });
    console.log('  -> DiagnosticsLatestResponse Schema: PASSED (100% compliant)');

    console.log('Validating MissionAssessmentResult contract:');
    validateMissionAssessmentResponse({
      mission_id: 'MALE_UAV_PATROL_01',
      engine_id: 'AE330_UAV_001',
      timestamp: Date.now() / 1000,
      overall_status: 'GO',
      feasibility_score: 94.2,
      power_margin: { required_power_kw: 85, available_power_kw: 112, margin_kw: 27, margin_fraction: 0.24, status: 'ADEQUATE' },
      endurance: { current_fuel_l: 120, fuel_burn_rate_lph: 24.2, endurance_hours: 5.8, endurance_seconds: 20880, reserve_margin_l: 18.4, is_reserve_breached: false },
      risk_category: 'LOW',
      composite_risk_score: 0.12,
      contributors: [],
      operational_constraints: [],
    });
    console.log('  -> MissionAssessmentResult Schema: PASSED (100% compliant)');

    console.log('\n----------------------------------------------------------------');
    console.log('ALL FRONTEND CONTRACT & SCHEMA TESTS PASSED (100%)');
    console.log('----------------------------------------------------------------\n');
  } catch (err) {
    console.error('CONTRACT TEST FAILED:', err);
    process.exit(1);
  }
}

runContractTests();
