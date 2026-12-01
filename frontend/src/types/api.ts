/**
 * Project SPECTAR - TypeScript API & Telemetry Contracts
 * Enforces strict typing for REST payloads, streaming telemetry,
 * digital-twin states, diagnostics, and mission-reliability assessments.
 */

// ============================================================================
// 1. SYSTEM & DATABASE CONTRACTS
// ============================================================================

export interface DatabaseHealthStatus {
  status: 'connected' | 'disconnected';
  engine: string;
  latency_ms: number;
  tables_count?: number;
  is_healthy: boolean;
  error?: string | null;
}

export interface TwinEngineStatus {
  target_model: string;
  certified_tcds: string;
  state: 'INITIALIZED' | 'SYNCHRONIZED' | 'DEGRADED' | 'UNINITIALIZED';
  sync_quality_pct: number;
}

export interface SystemHealthResponse {
  status: 'healthy' | 'degraded' | 'unhealthy';
  service: string;
  version: string;
  environment: string;
  timestamp: string;
  database: DatabaseHealthStatus;
  twin_engine: TwinEngineStatus;
  subsystems: Record<string, string>;
}

export interface SystemInfoResponse {
  project_name: string;
  version: string;
  environment: string;
  target_engine: string;
  certification_basis: string;
  api_prefix: string;
  tick_rate_hz: number;
  stale_timeout_sec: number;
  ring_buffer_capacity: number;
  python_version: string;
  database_path: string;
  active_features: Record<string, boolean>;
}

export interface RegisteredDataset {
  dataset_id: string;
  name: string;
  domain_tier: string;
  engine_type: string;
  format: string;
  file_path: string;
  records_count: number;
  sampling_rate_hz: number;
  is_synthetic: boolean;
  registered_at: string;
}

export interface DatasetListResponse {
  total_count: number;
  datasets: RegisteredDataset[];
}

export interface ApiErrorDetail {
  category: string;
  message: string;
  request_id?: string;
  timestamp: string;
  is_recoverable: boolean;
  details?: Record<string, unknown>;
}

export interface ApiErrorResponse {
  error: ApiErrorDetail;
}

// ============================================================================
// 2. TELEMETRY & REPLAY CONTRACTS
// ============================================================================

export type SourceMode = 'RECORDED_REPLAY' | 'SYNTHETIC_SIMULATION' | 'LIVE_HARDWARE' | 'OFFLINE';

export interface TelemetrySnapshot {
  status: string;
  message?: string;
  health_index: number;
  state_version: number;
  timestamp: number;
  source_mode: string;
  engine_id?: string;
  state_vector: Record<string, number>;
  residuals: Record<string, number>;
  z_scores: Record<string, number>;
  diagnostic_advisory: string;
  is_valid: boolean;
}

export interface SensorChannelDef {
  name: string;
  unit: string;
  description: string;
  min_val: number;
  max_val: number;
  nominal_min?: number;
  nominal_max?: number;
  caution_high?: number;
  warning_high?: number;
}

export interface TelemetryStatusResponse {
  processor: {
    queue_size: number;
    queue_capacity: number;
    messages_processed: number;
    processing_latency_ms: number;
    backpressure_active: boolean;
  };
  gateway: {
    is_connected: boolean;
    hardware_verified: boolean;
    transport_protocol: string;
    status_narrative: string;
    packets_received: number;
  };
  twin_state_version: number;
}

export interface TelemetryEventItem {
  event_id: string;
  timestamp: number;
  severity: 'INFO' | 'WARNING' | 'CRITICAL' | 'ADVISORY';
  category: string;
  source: string;
  message: string;
  details?: Record<string, unknown>;
}

export interface TelemetryEventsResponse {
  count: number;
  events: TelemetryEventItem[];
}

export interface ReplayProgressInfo {
  status: 'idle' | 'playing' | 'paused' | 'stopped' | 'completed';
  current_index: number;
  total_records: number;
  progress_pct: number;
  speed_multiplier: number;
  source_path?: string;
  engine_id: string;
}

export interface ReplayStepResponse {
  status: string;
  message_id?: string;
  timestamp?: number;
  twin_updated: boolean;
  health_index: number;
  progress: ReplayProgressInfo;
}

// ============================================================================
// 3. DIAGNOSTICS & ENGINE HEALTH CONTRACTS
// ============================================================================

export interface SubsystemHealthScore {
  subsystem_name: string;
  score: number; // 0.0 - 1.0
  status: 'NOMINAL' | 'DEGRADED' | 'CRITICAL' | 'UNKNOWN';
  key_contributors: string[];
}

export interface EngineHealthAssessment {
  engine_id: string;
  timestamp: number;
  composite_ehi: number; // 0 - 100
  ehi_velocity: number; // d(EHI)/dt
  health_category: 'OPTIMAL' | 'ACCEPTABLE' | 'DEGRADED' | 'CRITICAL';
  evidence_quality: 'HIGH' | 'MODERATE' | 'LOW' | 'DEGRADED';
  subsystems: Record<string, SubsystemHealthScore>;
  narrative_summary: string;
}

export interface DiagnosticEvidenceItem {
  evidence_id: string;
  source_channel: string;
  metric_type: 'RESIDUAL' | 'CLASSIFICATION' | 'THRESHOLD' | 'RATE_OF_CHANGE';
  observed_value: number;
  expected_value?: number;
  unit: string;
  weight: number;
  polarity: 'SUPPORTS' | 'CONTRADICTS' | 'NEUTRAL';
  description: string;
}

export interface FaultHypothesisItem {
  hypothesis_id: string;
  fault_code: string;
  fault_name: string;
  subsystem: string;
  confidence: number; // 0.0 - 1.0
  lifecycle_state: 'DETECTED' | 'SUSPECTED' | 'CONFIRMED' | 'RECOVERING' | 'CLEARED';
  first_detected_timestamp: number;
  last_updated_timestamp: number;
  supporting_evidence: DiagnosticEvidenceItem[];
  conflicting_evidence: DiagnosticEvidenceItem[];
  mitigation_guidance?: string;
}

export interface DiagnosticAlertItem {
  alert_id: string;
  severity: 'CAUTION' | 'WARNING' | 'EMERGENCY';
  title: string;
  description: string;
  timestamp: number;
  is_acknowledged: boolean;
  subsystem: string;
}

export interface DiagnosticsLatestResponse {
  status: string;
  engine_id: string;
  assessment?: EngineHealthAssessment;
  active_hypotheses: FaultHypothesisItem[];
  active_alerts: DiagnosticAlertItem[];
}

export interface FaultTaxonomyItem {
  code: string;
  name: string;
  subsystem: string;
  category: string;
  description: string;
  typical_symptoms: string[];
}

// ============================================================================
// 4. MISSION RELIABILITY & OPERATIONAL RISK CONTRACTS
// ============================================================================

export interface MissionSegmentDef {
  segment_id: string;
  name: string;
  segment_type: string;
  duration_s: number;
  required_power_kw: number;
  altitude_m: number;
  criticality: 'LOW' | 'MEDIUM' | 'HIGH' | 'VITAL';
}

export interface MissionProfileDef {
  mission_id: string;
  title: string;
  description: string;
  target_engine: string;
  total_duration_s: number;
  fuel_capacity_l: number;
  reserve_fuel_l: number;
  segments: MissionSegmentDef[];
}

export interface MissionRiskContributorItem {
  name: string;
  category: 'PROPULSION' | 'FUEL' | 'THERMAL' | 'SENSOR_QUALITY' | 'ENVIRONMENT';
  severity_score: number; // 0.0 - 1.0
  traceable_source: string;
  description: string;
  mitigation?: string;
}

export interface PowerMarginResult {
  required_power_kw: number;
  available_power_kw: number;
  margin_kw: number;
  margin_fraction: number;
  status: 'ADEQUATE' | 'DEFICIT' | 'MARGINAL';
}

export interface FuelEnduranceResult {
  current_fuel_l: number;
  fuel_burn_rate_lph: number;
  endurance_hours: number;
  endurance_seconds: number;
  reserve_margin_l: number;
  is_reserve_breached: boolean;
}

export interface MissionAssessmentResult {
  mission_id: string;
  engine_id: string;
  timestamp: number;
  overall_status: 'GO' | 'ADVISORY' | 'ABORT_RECOMMENDED' | 'RTB_MANDATORY';
  feasibility_score: number; // 0 - 100
  power_margin: PowerMarginResult;
  endurance: FuelEnduranceResult;
  risk_category: 'LOW' | 'MODERATE' | 'HIGH' | 'CRITICAL';
  composite_risk_score: number;
  contributors: MissionRiskContributorItem[];
  operational_constraints: string[];
}

export interface ScenarioComparisonItem {
  scenario_id: string;
  scenario_name: string;
  description: string;
  feasibility_score: number;
  risk_category: string;
  power_margin_kw: number;
  rtb_recommended: boolean;
}


// ============================================================================
// 5. UNIFIED FLIGHT-DRIVEN TELEMETRY & INTELLIGENCE CONTRACTS
// ============================================================================

export interface FlightMetadataItem {
  flight_id: string;
  title: string;
  category: 'A_ACTUAL_FLIGHT' | 'D_SIMULATED_REPLAY' | string;
  category_label: string;
  engine_or_aircraft: string;
  engine_profile: 'GA_PISTON' | 'AE330' | 'PISTON_SCENARIO' | string;
  dataset_source: string;
  maintenance_label: string;
  maintenance_timing: string;
  maintenance_notes: string;
  file_path: string;
  file_format: string;
  record_count: number;
  duration_sec: number;
  sampling_rate_hz: number;
  flight_date: string;
  completeness_pct: number;
  available_channels: string[];
  unavailable_channels: string[];
  operating_conditions: string;
  validation_status: string;
  limitations: string;
  validation?: {
    missing_value_pct: number;
    invalid_sensor_pct: number;
    duplicate_timestamps_removed: number;
    irregular_intervals_count: number;
    timestamp_consistency: string;
    unit_consistency: string;
    sampling_median_dt_sec: number;
    sampling_jitter_std_sec: number;
  };
}

export interface FlightListResponse {
  total_count: number;
  active_flight_id: string | null;
  dataset_classification: Record<string, string[]>;
  flights: FlightMetadataItem[];
}

export interface LiveChannelTelemetry {
  canonical_name: string;
  display_name: string;
  original_column: string | null;
  value: number | null;
  unit: string;
  raw_unit: string;
  conversion_rule: string;
  data_origin: 'MEASURED' | 'CALCULATED' | 'ESTIMATED' | 'UNAVAILABLE';
  validity: 'VALID' | 'MISSING_SAMPLE' | 'UNAVAILABLE' | 'INVALID';
  min: number | null;
  max: number | null;
  avg: number | null;
  trend: 'RISING' | 'FALLING' | 'STABLE' | 'UNAVAILABLE';
  threshold_status: 'NOMINAL' | 'WARNING' | 'CRITICAL' | 'NOT_CONFIGURED' | 'UNAVAILABLE' | 'NO_SAMPLE';
  bounds?: {
    min?: number;
    warn_low?: number;
    crit_low?: number;
    warn_high?: number;
    crit_high?: number;
    source?: string;
  };
}

export interface DigitalTwinComparisonRow {
  channel: string;
  label: string;
  unit: string;
  measured: number | null;
  modelled: number | null;
  residual: number | null;
  pct_deviation: number | null;
  z_score: number | null;
  status: string;
  mae: number | null;
  rmse: number | null;
  bias: number | null;
}

export interface DigitalTwinStatePayload {
  model_validity: string;
  validity_reason: string;
  operating_state: string;
  throttle_source?: string;
  estimated_throttle_pct?: number | null;
  volumetric_efficiency?: number | null;
  air_mass_flow_kg_s?: number | null;
  model_confidence: number;
  comparisons: DigitalTwinComparisonRow[];
  residuals_by_channel: Record<string, number>;
  z_scores_by_channel: Record<string, number>;
  validation_metrics: {
    normalized_z_mae: number | null;
    normalized_z_rmse: number | null;
    sample_count?: number;
  };
}

export interface FaultEventItem {
  fault_code: string;
  fault_name: string;
  subsystem: string;
  severity: 'WARNING' | 'CRITICAL';
  lifecycle_state: 'SUSPECTED' | 'CONFIRMED' | 'RECOVERED';
  alert_status: string;
  first_detected_t: number;
  last_seen_t: number;
  recovered_t?: number;
  persistence_steps: number;
  confidence: number;
  supporting_evidence: string[];
  detection_methodology: string;
  explanation: string;
  recommended_action: string;
}

export interface EngineHealthFactorItem {
  factor: string;
  penalty_points: number;
  weight_description: string;
}

export interface UnifiedEngineHealthPayload {
  ehi: number | null;
  classification: string;
  trend: string;
  delta_ehi: number;
  confidence: number;
  uncertainty_margin: number;
  factor_contributions: EngineHealthFactorItem[];
  contributing_parameters: { parameter: string; residual: number | null; z_score: number | null }[];
  note?: string;
}

export interface PredictiveAnalysisPayload {
  prediction_timestamp_sec: number;
  horizon_minutes: number;
  slope_ehi_per_min: number;
  forecast_trajectory: {
    offset_min: number;
    projected_ehi: number;
    lower_1sigma: number;
    upper_1sigma: number;
  }[];
  historical_ehi_trace: { timestamp_sec: number; ehi: number; classification: string }[];
  anomaly_probability_pct: number;
  estimated_time_to_advisory_min: number | null;
  rul_status: string;
  rul_scientific_note: string;
  ml_inference?: {
    timestamp_sec?: number;
    anomaly_model?: any;
    fault_classifier?: any;
  };
}

export interface MissionReliabilityPayload {
  estimate_basis: string;
  risk_classification: string;
  composite_risk_score: number | null;
  provisional_failure_probability_pct: number | null;
  mission_decision: string;
  remaining_fuel_l: number | null;
  total_fuel_consumed_l: number;
  fuel_basis: string;
  estimated_endurance_hours: number | null;
  power_margin_kw: number | null;
  required_power_kw?: number | null;
  relative_margin_percent?: number | null;
  available_power_kw: number | null;
  contributors: { name: string; source: string; severity: string; contribution_pct: number }[];
  recommendation: string;
}

export interface UnifiedFlightState {
  flight_id: string | null;
  flight_meta: FlightMetadataItem | null;
  source_banner: string;
  hardware_connected: boolean;
  stream_status: 'IDLE' | 'READY' | 'PLAYING' | 'PAUSED' | 'STOPPED' | 'COMPLETED';
  current_index: number;
  total_records: number;
  progress_pct: number;
  current_timestamp_sec: number;
  total_duration_sec: number;
  speed_multiplier: number;
  validation?: FlightMetadataItem['validation'];
  live_channels: Record<string, LiveChannelTelemetry>;
  rolling_history: Record<string, any>[];
  rolling_history_delta?: Record<string, any>[];
  digital_twin?: DigitalTwinStatePayload;
  engine_health?: UnifiedEngineHealthPayload;
  fault_diagnosis?: {
    overall_alert_state: string;
    active_fault_count: number;
    active_faults: FaultEventItem[];
    recovered_faults: FaultEventItem[];
    dataset_maintenance_context?: string | null;
  };
  predictive_analysis?: PredictiveAnalysisPayload;
  mission_reliability?: MissionReliabilityPayload;
}

export interface FlightAuditEventItem {
  event_id: string;
  flight_id: string;
  timestamp_sec: number;
  wall_time: number;
  module: string;
  event_type: string;
  severity: string;
  message: string;
  source: string;
  details?: Record<string, unknown>;
}

export interface FlightAuditHistoryResponse {
  count: number;
  events: FlightAuditEventItem[];
  archived_flights: {
    flight_id: string;
    title: string;
    ehi: number | null;
    fault_count: number;
    risk: string | null;
  }[];
}

export interface RuntimeConfigurationResponse {
  configuration: {
    active_engine_profile: string;
    sampling: {
      default_replay_speed: number;
      ml_inference_stride_steps: number;
      predictive_horizon_minutes: number;
      persistence_window_steps: number;
    };
    models: {
      anomaly_model_id: string;
      fault_classifier_id: string;
      enable_ml_inference: boolean;
    };
    mvem_parameters: Record<string, any>;
    thresholds: Record<string, Record<string, any>>;
    manufacturer_specs: {
      parameter: string;
      limit: string;
      classification: string;
      source: string;
    }[];
  };
  history: {
    id: number;
    timestamp: number;
    actor: string;
    section: string;
    summary: string;
  }[];
}
