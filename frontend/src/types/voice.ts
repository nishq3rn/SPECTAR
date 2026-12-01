/**
 * Project SPECTAR - TypeScript Agentic Co-Pilot & Voice Contracts
 * Strict typing for capability registry, agent provenance/evidence, lifecycle states,
 * reversible confirmations, undo receipts, and client actions.
 */

export type VoiceLifecycleState =
  | 'DISABLED'
  | 'PERMISSION_PENDING'
  | 'WAKE_LISTENING'
  | 'ACTIVATED'
  | 'CAPTURING'
  | 'TRANSCRIBING'
  | 'REASONING'
  | 'EXECUTING'
  | 'SPEAKING'
  | 'INTERRUPTED'
  | 'MUTED'
  | 'ERROR';

export interface ClientAppContext {
  current_page: string;
  flight_id?: string | null;
  selected_chart_channels?: string[] | null;
}

export interface VoiceActionPayload {
  type: 'navigate' | 'replay_control' | 'select_flight' | 'request_confirmation';
  target_page?: string;
  action?: string;
  flight_id?: string;
  result?: unknown;
}

export interface VoiceClientAction {
  type: 'navigate' | 'select_flight' | 'select_chart_channels' | 'sync_flight_state' | 'export_report';
  target_page?: string;
  flight_id?: string;
  channels?: string[];
  format?: 'pdf' | 'csv' | 'markdown' | 'json';
}

export interface VoiceEvidenceItem {
  label: string;
  value: string | number;
  unit?: string;
  origin: string;
  validity: string;
  source: string;
  timestamp: string;
}

export interface VoiceProvenance {
  flight_id: string;
  operating_mode: string;
  stream_status: string;
  timestamp_sec: number;
  sample_index: number;
  total_records: number;
  speed_multiplier: number;
  hardware_connected: boolean;
  engine_profile: string;
  engine_or_aircraft: string;
  source_banner: string;
  current_page: string;
  context_shifted: boolean;
  shift_reasons: string[];
}

export interface VoiceVerification {
  verified: boolean;
  checked_at: string;
  check_summary: string;
}

export interface VoiceUndoAction {
  label: string;
  action_type: string;
  details: Record<string, unknown>;
}

export interface VoiceQueryResult {
  turn_id: string;
  interaction_id?: string;
  session_id?: string;
  intent: string;
  confidence: number;
  entities: Record<string, unknown>;
  capability_id?: string;
  permission_class?: 'CLASS_1_READ_DISPLAY' | 'CLASS_2_REVERSIBLE_CHANGE' | 'CLASS_3_PROHIBITED';
  response_text: string;
  requires_confirmation: boolean;
  confirmation_prompt?: string | null;
  action?: VoiceActionPayload | null;
  data?: unknown;
  provenance?: VoiceProvenance;
  evidence?: VoiceEvidenceItem[];
  citations?: string[];
  verification?: VoiceVerification;
  undo_action?: VoiceUndoAction | null;
  client_actions?: VoiceClientAction[];
  deduplicated?: boolean;
}

export interface VoiceQueryResponse {
  status: string;
  result: VoiceQueryResult;
}

export interface CapabilitySpecItem {
  capability_id: string;
  title: string;
  description: string;
  permission_class: 'CLASS_1_READ_DISPLAY' | 'CLASS_2_REVERSIBLE_CHANGE' | 'CLASS_3_PROHIBITED';
  availability: string;
  owning_service: string;
  data_source: string;
  read_only: boolean;
  reversible: boolean;
  requires_confirmation: boolean;
  confirmation_policy: string;
  failure_modes: string[];
  verification_rule: string;
}

export interface VoiceCapabilitiesResponse {
  status: string;
  total_count: number;
  grouped: Record<string, CapabilitySpecItem[]>;
  capabilities: CapabilitySpecItem[];
}

export interface VoiceStatusResponse {
  status: 'ONLINE' | 'OFFLINE';
  assistant_name: string;
  wake_phrase: string;
  wake_phrases?: string[];
  turns_count: number;
  active_engine_id: string;
  operating_mode?: string;
  stream_status?: string;
  hardware_connected?: boolean;
  has_pending_confirmation: boolean;
  has_undo_available?: boolean;
  current_page: string;
  capabilities_count?: number;
}

export interface VoiceTurn {
  turn_id: string;
  user_utterance: string;
  detected_intent: string;
  extracted_entities: Record<string, unknown>;
  assistant_response: string;
  timestamp: number;
}
