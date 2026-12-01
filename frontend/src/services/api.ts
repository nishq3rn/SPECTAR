/**
 * Project SPECTAR - Centralized API Service Client
 * Handles strongly-typed HTTP requests, timeouts, error boundary extraction,
 * and comprehensive coverage across all SPECTAR backend modules.
 */

import {
  SystemHealthResponse,
  SystemInfoResponse,
  DatasetListResponse,
  ApiErrorDetail,
  TelemetrySnapshot,
  TelemetryStatusResponse,
  TelemetryEventsResponse,
  ReplayProgressInfo,
  ReplayStepResponse,
  DiagnosticsLatestResponse,
  FaultHypothesisItem,
  DiagnosticAlertItem,
  FaultTaxonomyItem,
  MissionProfileDef,
  MissionAssessmentResult,
  MissionRiskContributorItem,
  ScenarioComparisonItem,
  FlightListResponse,
  FlightMetadataItem,
  UnifiedFlightState,
  FlightAuditHistoryResponse,
  RuntimeConfigurationResponse,
} from '../types/api';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

export class ApiClientError extends Error {
  public detail: ApiErrorDetail;
  public statusCode: number;

  constructor(statusCode: number, detail: ApiErrorDetail) {
    super(detail.message);
    this.name = 'ApiClientError';
    this.statusCode = statusCode;
    this.detail = detail;
  }
}

async function requestWithTimeout<T>(
  url: string,
  options: RequestInit = {},
  timeoutMs = 4500
): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  const externalSignal = options.signal;
  const onExternalAbort = () => controller.abort();
  if (externalSignal) {
    if (externalSignal.aborted) {
      controller.abort();
    } else {
      externalSignal.addEventListener('abort', onExternalAbort, { once: true });
    }
  }

  try {
    const response = await fetch(url, {
      ...options,
      signal: controller.signal,
      headers: {
        'Accept': 'application/json',
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
    });
    clearTimeout(timer);
    if (externalSignal) externalSignal.removeEventListener('abort', onExternalAbort);

    if (!response.ok) {
      let errorDetail: ApiErrorDetail;
      try {
        const body = await response.json();
        errorDetail = body.error || {
          category: 'HTTP_ERROR',
          message: body.detail || `Server returned status ${response.status}`,
          timestamp: new Date().toISOString(),
          is_recoverable: response.status < 500,
        };
      } catch {
        errorDetail = {
          category: 'NETWORK_ERROR',
          message: `HTTP ${response.status}: ${response.statusText}`,
          timestamp: new Date().toISOString(),
          is_recoverable: true,
        };
      }
      throw new ApiClientError(response.status, errorDetail);
    }

    return (await response.json()) as T;
  } catch (err: unknown) {
    clearTimeout(timer);
    if (err instanceof ApiClientError) {
      throw err;
    }
    const isAbort = (err as Error)?.name === 'AbortError';
    throw new ApiClientError(0, {
      category: isAbort ? 'TIMEOUT' : 'CONNECTION_REFUSED',
      message: isAbort
        ? 'Request to backend timed out after 4.5 seconds'
        : 'Unable to establish connection to SPECTAR backend service',
      timestamp: new Date().toISOString(),
      is_recoverable: true,
    });
  }
}

export const apiService = {
  // ==========================================================================
  // SYSTEM & DATASETS
  // ==========================================================================
  async getHealth(): Promise<SystemHealthResponse> {
    return requestWithTimeout<SystemHealthResponse>(`${API_BASE}/api/v1/health`);
  },

  async getSystemInfo(): Promise<SystemInfoResponse> {
    return requestWithTimeout<SystemInfoResponse>(`${API_BASE}/api/v1/system`);
  },

  async getDatasets(): Promise<DatasetListResponse> {
    return requestWithTimeout<DatasetListResponse>(`${API_BASE}/api/v1/datasets`);
  },

  // ==========================================================================
  // TELEMETRY & REPLAY
  // ==========================================================================
  async getLatestTelemetry(): Promise<TelemetrySnapshot> {
    return requestWithTimeout<TelemetrySnapshot>(`${API_BASE}/api/v1/telemetry/latest`);
  },

  async getTelemetryHistory(limit = 60, engineId?: string): Promise<{ count: number; snapshots: TelemetrySnapshot[] }> {
    const q = new URLSearchParams({ limit: String(limit) });
    if (engineId) q.append('engine_id', engineId);
    return requestWithTimeout<{ count: number; snapshots: TelemetrySnapshot[] }>(
      `${API_BASE}/api/v1/telemetry/history?${q.toString()}`
    );
  },

  async getTelemetryStatus(): Promise<TelemetryStatusResponse> {
    return requestWithTimeout<TelemetryStatusResponse>(`${API_BASE}/api/v1/telemetry/status`);
  },

  async getTelemetryEvents(limit = 40): Promise<TelemetryEventsResponse> {
    return requestWithTimeout<TelemetryEventsResponse>(`${API_BASE}/api/v1/telemetry/events?limit=${limit}`);
  },

  async startReplay(datasetPath?: string, speedMultiplier = 1.0): Promise<{ status: string; progress: ReplayProgressInfo }> {
    return requestWithTimeout<{ status: string; progress: ReplayProgressInfo }>(`${API_BASE}/api/v1/replay/start`, {
      method: 'POST',
      body: JSON.stringify({ dataset_path: datasetPath, speed_multiplier: speedMultiplier }),
    });
  },

  async stepReplay(): Promise<ReplayStepResponse> {
    return requestWithTimeout<ReplayStepResponse>(`${API_BASE}/api/v1/replay/step`, {
      method: 'POST',
    });
  },

  async pauseReplay(): Promise<{ status: string; progress: ReplayProgressInfo }> {
    return requestWithTimeout<{ status: string; progress: ReplayProgressInfo }>(`${API_BASE}/api/v1/replay/pause`, {
      method: 'POST',
    });
  },

  async resumeReplay(): Promise<{ status: string; progress: ReplayProgressInfo }> {
    return requestWithTimeout<{ status: string; progress: ReplayProgressInfo }>(`${API_BASE}/api/v1/replay/resume`, {
      method: 'POST',
    });
  },

  async stopReplay(): Promise<{ status: string; progress: ReplayProgressInfo }> {
    return requestWithTimeout<{ status: string; progress: ReplayProgressInfo }>(`${API_BASE}/api/v1/replay/stop`, {
      method: 'POST',
    });
  },

  async seekReplay(index: number): Promise<{ status: string; progress: ReplayProgressInfo }> {
    return requestWithTimeout<{ status: string; progress: ReplayProgressInfo }>(`${API_BASE}/api/v1/replay/seek`, {
      method: 'POST',
      body: JSON.stringify({ index }),
    });
  },

  async setReplaySpeed(speedMultiplier: number): Promise<{ status: string; progress: ReplayProgressInfo }> {
    return requestWithTimeout<{ status: string; progress: ReplayProgressInfo }>(`${API_BASE}/api/v1/replay/speed`, {
      method: 'POST',
      body: JSON.stringify({ speed_multiplier: speedMultiplier }),
    });
  },

  async getReplayStatus(): Promise<ReplayProgressInfo> {
    return requestWithTimeout<ReplayProgressInfo>(`${API_BASE}/api/v1/replay/status`);
  },

  // ==========================================================================
  // DIAGNOSTICS & ENGINE HEALTH
  // ==========================================================================
  async getLatestDiagnostics(engineId = 'AE330_UAV_001'): Promise<DiagnosticsLatestResponse> {
    return requestWithTimeout<DiagnosticsLatestResponse>(
      `${API_BASE}/api/v1/diagnostics/latest?engine_id=${encodeURIComponent(engineId)}`
    );
  },

  async getDiagnosticHistory(engineId = 'AE330_UAV_001', limit = 60): Promise<{ status: string; history: unknown[] }> {
    return requestWithTimeout<{ status: string; history: unknown[] }>(
      `${API_BASE}/api/v1/diagnostics/history?engine_id=${encodeURIComponent(engineId)}&limit=${limit}`
    );
  },

  async getDiagnosticHypotheses(engineId = 'AE330_UAV_001'): Promise<{ status: string; hypotheses: FaultHypothesisItem[] }> {
    return requestWithTimeout<{ status: string; hypotheses: FaultHypothesisItem[] }>(
      `${API_BASE}/api/v1/diagnostics/hypotheses?engine_id=${encodeURIComponent(engineId)}`
    );
  },

  async getDiagnosticAlerts(): Promise<{ status: string; alerts: DiagnosticAlertItem[] }> {
    return requestWithTimeout<{ status: string; alerts: DiagnosticAlertItem[] }>(`${API_BASE}/api/v1/diagnostics/alerts`);
  },

  async acknowledgeAlert(alertId: string): Promise<{ status: string; alert_id: string }> {
    return requestWithTimeout<{ status: string; alert_id: string }>(
      `${API_BASE}/api/v1/diagnostics/alerts/${encodeURIComponent(alertId)}/acknowledge`,
      { method: 'POST' }
    );
  },

  async getFaultTaxonomy(): Promise<{ status: string; total_fault_modes: number; taxonomy: FaultTaxonomyItem[] }> {
    return requestWithTimeout<{ status: string; total_fault_modes: number; taxonomy: FaultTaxonomyItem[] }>(
      `${API_BASE}/api/v1/diagnostics/taxonomy`
    );
  },

  async explainHealth(engineId = 'AE330_UAV_001'): Promise<{ status: string; explanation: unknown }> {
    return requestWithTimeout<{ status: string; explanation: unknown }>(
      `${API_BASE}/api/v1/diagnostics/explain/${encodeURIComponent(engineId)}`
    );
  },

  // ==========================================================================
  // MISSION RELIABILITY & OPERATIONAL RISK
  // ==========================================================================
  async listMissionProfiles(): Promise<{ status: string; profiles: MissionProfileDef[] }> {
    return requestWithTimeout<{ status: string; profiles: MissionProfileDef[] }>(`${API_BASE}/api/v1/mission/profiles`);
  },

  async getMissionProfile(missionId: string): Promise<{ status: string; profile: MissionProfileDef }> {
    return requestWithTimeout<{ status: string; profile: MissionProfileDef }>(
      `${API_BASE}/api/v1/mission/profiles/${encodeURIComponent(missionId)}`
    );
  },

  async getLatestMissionAssessment(missionId = 'MALE_UAV_PATROL_01', engineId = 'AE330_UAV_001'): Promise<{ status: string; assessment: MissionAssessmentResult }> {
    return requestWithTimeout<{ status: string; assessment: MissionAssessmentResult }>(
      `${API_BASE}/api/v1/mission/latest?mission_id=${encodeURIComponent(missionId)}&engine_id=${encodeURIComponent(engineId)}`
    );
  },

  async getRiskContributors(missionId = 'MALE_UAV_PATROL_01', engineId = 'AE330_UAV_001'): Promise<{
    status: string;
    risk_category: string;
    composite_risk_score: number;
    contributors: MissionRiskContributorItem[];
    operational_constraints: string[];
  }> {
    return requestWithTimeout<{
      status: string;
      risk_category: string;
      composite_risk_score: number;
      contributors: MissionRiskContributorItem[];
      operational_constraints: string[];
    }>(
      `${API_BASE}/api/v1/mission/risk-contributors?mission_id=${encodeURIComponent(missionId)}&engine_id=${encodeURIComponent(engineId)}`
    );
  },

  async compareScenarios(missionId = 'MALE_UAV_PATROL_01', scenarioIds?: string[]): Promise<{ status: string; comparisons: ScenarioComparisonItem[] }> {
    return requestWithTimeout<{ status: string; comparisons: ScenarioComparisonItem[] }>(
      `${API_BASE}/api/v1/mission/scenarios/compare`,
      {
        method: 'POST',
        body: JSON.stringify({ mission_id: missionId, scenario_ids: scenarioIds }),
      }
    );
  },

  async getMissionReport(missionId = 'MALE_UAV_PATROL_01'): Promise<unknown> {
    return requestWithTimeout<unknown>(`${API_BASE}/api/v1/mission/report/${encodeURIComponent(missionId)}`);
  },

  // ==========================================================================
  // VOICE ASSISTANT & AGENTIC CO-PILOT INTERACTION
  // ==========================================================================
  async sendVoiceQuery(
    queryText: string,
    clientContext?: { current_page: string; flight_id?: string | null; selected_chart_channels?: string[] | null },
    requestId?: string,
    sessionId?: string,
    signal?: AbortSignal
  ): Promise<{ status: string; result: any }> {
    return requestWithTimeout<{ status: string; result: any }>(`${API_BASE}/api/v1/voice/query`, {
      method: 'POST',
      signal,
      body: JSON.stringify({
        query_text: queryText,
        request_id: requestId,
        session_id: sessionId,
        client_context: clientContext,
      }),
    });
  },

  async confirmVoiceAction(
    confirmed: boolean,
    clientContext?: { current_page: string; flight_id?: string | null; selected_chart_channels?: string[] | null },
    requestId?: string,
    sessionId?: string,
    signal?: AbortSignal
  ): Promise<{ status: string; result: any }> {
    return requestWithTimeout<{ status: string; result: any }>(`${API_BASE}/api/v1/voice/confirm`, {
      method: 'POST',
      signal,
      body: JSON.stringify({
        confirmed,
        request_id: requestId,
        session_id: sessionId,
        client_context: clientContext,
      }),
    });
  },

  async cancelVoiceAction(): Promise<{ status: string; cleared_pending_action: boolean; message: string }> {
    return requestWithTimeout<{ status: string; cleared_pending_action: boolean; message: string }>(
      `${API_BASE}/api/v1/voice/cancel`,
      { method: 'POST' }
    );
  },

  async getVoiceCapabilities(): Promise<any> {
    return requestWithTimeout<any>(`${API_BASE}/api/v1/voice/capabilities`);
  },

  async getVoiceStatus(): Promise<any> {
    return requestWithTimeout<any>(`${API_BASE}/api/v1/voice/status`);
  },

  async getVoiceHistory(): Promise<{ turns: any[] }> {
    return requestWithTimeout<{ turns: any[] }>(`${API_BASE}/api/v1/voice/history`);
  },

  async resetVoiceSession(): Promise<{ status: string; message: string }> {
    return requestWithTimeout<{ status: string; message: string }>(`${API_BASE}/api/v1/voice/reset`, {
      method: 'POST',
    });
  },

  // ==========================================================================
  // UNIFIED FLIGHT REPOSITORY, STREAM ORCHESTRATOR, AUDIT & SETTINGS
  // ==========================================================================
  async listFlights(search?: string, category?: string): Promise<FlightListResponse> {
    const params = new URLSearchParams();
    if (search) params.set('search', search);
    if (category && category !== 'ALL') params.set('category', category);
    const qs = params.toString() ? `?${params.toString()}` : '';
    return requestWithTimeout<FlightListResponse>(`${API_BASE}/api/v1/flights${qs}`);
  },

  async getFlightMetadata(flightId: string): Promise<FlightMetadataItem> {
    return requestWithTimeout<FlightMetadataItem>(`${API_BASE}/api/v1/flights/${encodeURIComponent(flightId)}/metadata`);
  },

  async selectFlight(flightId: string): Promise<UnifiedFlightState> {
    return requestWithTimeout<UnifiedFlightState>(
      `${API_BASE}/api/v1/flights/${encodeURIComponent(flightId)}/select`,
      { method: 'POST' },
      10000
    );
  },

  async getFlightState(): Promise<UnifiedFlightState> {
    return requestWithTimeout<UnifiedFlightState>(`${API_BASE}/api/v1/flights/state`);
  },

  async startFlightStream(speedMultiplier?: number): Promise<UnifiedFlightState> {
    return requestWithTimeout<UnifiedFlightState>(`${API_BASE}/api/v1/flights/stream/start`, {
      method: 'POST',
      body: JSON.stringify({ speed_multiplier: speedMultiplier ?? null }),
    });
  },

  async pauseFlightStream(): Promise<UnifiedFlightState> {
    return requestWithTimeout<UnifiedFlightState>(`${API_BASE}/api/v1/flights/stream/pause`, { method: 'POST' });
  },

  async resumeFlightStream(): Promise<UnifiedFlightState> {
    return requestWithTimeout<UnifiedFlightState>(`${API_BASE}/api/v1/flights/stream/resume`, { method: 'POST' });
  },

  async stopFlightStream(): Promise<UnifiedFlightState> {
    return requestWithTimeout<UnifiedFlightState>(`${API_BASE}/api/v1/flights/stream/stop`, { method: 'POST' });
  },

  async resetFlightStream(): Promise<UnifiedFlightState> {
    return requestWithTimeout<UnifiedFlightState>(`${API_BASE}/api/v1/flights/stream/reset`, { method: 'POST' }, 8000);
  },

  async stepFlightStream(): Promise<UnifiedFlightState> {
    return requestWithTimeout<UnifiedFlightState>(`${API_BASE}/api/v1/flights/stream/step`, { method: 'POST' });
  },

  async seekFlightStream(index: number): Promise<UnifiedFlightState> {
    return requestWithTimeout<UnifiedFlightState>(
      `${API_BASE}/api/v1/flights/stream/seek`,
      { method: 'POST', body: JSON.stringify({ index }) },
      12000
    );
  },

  async setFlightStreamSpeed(speedMultiplier: number): Promise<UnifiedFlightState> {
    return requestWithTimeout<UnifiedFlightState>(`${API_BASE}/api/v1/flights/stream/speed`, {
      method: 'POST',
      body: JSON.stringify({ speed_multiplier: speedMultiplier }),
    });
  },

  async getFlightAuditHistory(flightId?: string, module?: string, severity?: string): Promise<FlightAuditHistoryResponse> {
    const params = new URLSearchParams();
    if (flightId && flightId !== 'ALL') params.set('flight_id', flightId);
    if (module && module !== 'ALL') params.set('module', module);
    if (severity && severity !== 'ALL') params.set('severity', severity);
    const qs = params.toString() ? `?${params.toString()}` : '';
    return requestWithTimeout<FlightAuditHistoryResponse>(`${API_BASE}/api/v1/flights/history${qs}`);
  },

  async getFlightReport(flightId: string): Promise<any> {
    return requestWithTimeout<any>(`${API_BASE}/api/v1/flights/${encodeURIComponent(flightId)}/report`);
  },

  getFlightReportExportUrl(flightId: string, format: 'pdf' | 'csv' | 'markdown' | 'json'): string {
    return `${API_BASE}/api/v1/flights/${encodeURIComponent(flightId)}/report/export?format=${format}`;
  },

  async getRuntimeConfiguration(): Promise<RuntimeConfigurationResponse> {
    return requestWithTimeout<RuntimeConfigurationResponse>(`${API_BASE}/api/v1/settings/configuration`);
  },

  async updateRuntimeConfiguration(updates: Record<string, any>, summary = 'Operator configuration update'): Promise<RuntimeConfigurationResponse & { status: string }> {
    return requestWithTimeout<RuntimeConfigurationResponse & { status: string }>(
      `${API_BASE}/api/v1/settings/configuration`,
      {
        method: 'PUT',
        body: JSON.stringify({ updates, summary }),
      }
    );
  },
};
