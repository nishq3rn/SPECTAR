import React from 'react';
import { MetricCard } from '../components/common/MetricCard';
import { StatusBadge } from '../components/common/StatusBadge';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { SystemHealthResponse, SystemInfoResponse, DatasetListResponse } from '../types/api';

interface MissionControlPageProps {
  health: SystemHealthResponse | null;
  systemInfo: SystemInfoResponse | null;
  datasets: DatasetListResponse | null;
  loading: boolean;
  error: string | null;
  onRefresh: () => void;
}

export const MissionControlPage: React.FC<MissionControlPageProps> = ({
  health,
  systemInfo,
  datasets,
  loading,
  error,
  onRefresh,
}) => {
  if (loading && !health) {
    return <LoadingSpinner message="Querying SPECTAR telemetry & health gateway..." />;
  }

  if (error && !health) {
    return (
      <div className="bg-space-surface border border-status-critical/30 rounded-xl p-8 max-w-xl mx-auto my-12 text-center animate-fade-in shadow-2xl">
        <div className="w-12 h-12 mx-auto rounded-full bg-status-critical/10 border border-status-critical flex items-center justify-center text-status-critical mb-4">
          <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
        </div>
        <h2 className="text-xl font-bold text-ice-primary mb-2">Ground Station Gateway Disconnected</h2>
        <p className="text-sm text-ice-muted font-mono mb-4 leading-relaxed">{error}</p>
        <div className="bg-space-dark p-3 rounded text-xs font-mono text-left text-amber-300 border border-border-hairline mb-6">
          <span>Troubleshooting: Verify that the FastAPI backend server is running on port 8000:</span>
          <pre className="mt-1 text-accent-cyan">python3 -m backend.app.main</pre>
        </div>
        <button
          onClick={onRefresh}
          className="px-5 py-2.5 rounded-lg bg-accent-electric hover:bg-accent-electric/80 text-white font-mono text-xs uppercase tracking-wider transition-all shadow-md active:scale-95"
        >
          Retry Connection
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Top Hero Overview Banner */}
      <div className="bg-space-surface border border-border-hairline rounded-xl p-6 shadow-xl relative overflow-hidden">
        <div className="absolute -right-12 -bottom-12 w-64 h-64 bg-accent-electric/5 rounded-full blur-3xl pointer-events-none" />
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <StatusBadge status={health?.status || 'offline'} label={health ? `SYSTEM ${health.status.toUpperCase()}` : 'OFFLINE'} />
              <span className="text-xs font-mono text-ice-muted">|</span>
              <span className="text-xs font-mono text-accent-cyan tracking-wider">PHASE 1 OPERATIONAL FOUNDATION</span>
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-ice-primary">
              Mission Control & Ground Station Telemetry Gateway
            </h2>
            <p className="text-xs text-ice-muted font-mono mt-1 max-w-2xl">
              Real-time engineering interface for Austro Engine E4P (AE330) aero-diesel digital twin health monitoring,
              residual diagnosis, and MALE UAV mission reliability assurance.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <div className="text-right">
              <div className="text-xs font-mono text-ice-muted">DATABASE ROUNDTRIP</div>
              <div className="text-lg font-mono font-bold text-accent-cyan">
                {health?.database.latency_ms || 0} <span className="text-xs font-normal text-ice-muted">ms</span>
              </div>
            </div>
            <div className="h-8 w-px bg-border-hairline" />
            <div className="text-right">
              <div className="text-xs font-mono text-ice-muted">REGISTERED DATASETS</div>
              <div className="text-lg font-mono font-bold text-ice-primary">
                {datasets?.total_count ?? 7} <span className="text-xs font-normal text-ice-muted">sources</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Primary Telemetry & Physical Baseline Gauges */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          label="Target Propulsion Model"
          value="AE330"
          unit="E4P"
          subtext="Austro Engine 4-Cyl Aero-Diesel"
          status="nominal"
        />
        <MetricCard
          label="Regulatory Certificate"
          value="E.200"
          unit="Issue 12"
          subtext="EASA Certified Aero Standard"
          status="nominal"
        />
        <MetricCard
          label="Takeoff Rated Power"
          value="180.0"
          unit="hp"
          subtext="132 kW @ 3880 Crank RPM"
          status="advisory"
        />
        <MetricCard
          label="Twin Sync Quality"
          value={health?.twin_engine.sync_quality_pct || 100}
          unit="%"
          subtext="Physics expectation convergence"
          status={health && health.twin_engine.sync_quality_pct >= 95 ? 'nominal' : 'caution'}
        />
      </div>

      {/* Subsystem Health Status Matrix */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Subsystem Readiness Matrix */}
        <div className="lg:col-span-2 bg-space-surface border border-border-hairline rounded-xl p-5 shadow-lg">
          <div className="flex items-center justify-between pb-3 mb-4 border-b border-border-hairline">
            <h3 className="text-sm font-bold uppercase tracking-wider text-ice-primary font-mono flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-accent-cyan" />
              Core Subsystem Operational Readiness
            </h3>
            <span className="text-xs font-mono text-ice-muted">v{health?.version}</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 font-mono text-xs">
            <div className="bg-space-dark p-3 rounded-lg border border-border-hairline flex items-center justify-between">
              <div>
                <div className="font-semibold text-ice-primary">FastAPI Gateway Core</div>
                <div className="text-[11px] text-ice-muted">Async ASGI / Uvicorn</div>
              </div>
              <StatusBadge status="healthy" label="ONLINE" />
            </div>

            <div className="bg-space-dark p-3 rounded-lg border border-border-hairline flex items-center justify-between">
              <div>
                <div className="font-semibold text-ice-primary">Operational Database (WAL)</div>
                <div className="text-[11px] text-ice-muted">
                  {health?.database.engine} ({health?.database.tables_count ?? 7} tables)
                </div>
              </div>
              <StatusBadge status={health?.database.is_healthy ? 'healthy' : 'critical'} label={health?.database.status} />
            </div>

            <div className="bg-space-dark p-3 rounded-lg border border-border-hairline flex items-center justify-between">
              <div>
                <div className="font-semibold text-ice-primary">Thermodynamic Physics Twin</div>
                <div className="text-[11px] text-ice-muted">AE330 First-Principles Model</div>
              </div>
              <StatusBadge status="nominal" label="READY" />
            </div>

            <div className="bg-space-dark p-3 rounded-lg border border-border-hairline flex items-center justify-between">
              <div>
                <div className="font-semibold text-ice-primary">AI Residual Diagnostic Suite</div>
                <div className="text-[11px] text-ice-muted">Isolation Forest & LightGBM</div>
              </div>
              <StatusBadge status="advisory" label="STANDBY (PH 6)" />
            </div>

            <div className="bg-space-dark p-3 rounded-lg border border-border-hairline flex items-center justify-between">
              <div>
                <div className="font-semibold text-ice-primary">Real-Time Telemetry Streamer</div>
                <div className="text-[11px] text-ice-muted">WebSocket @ {systemInfo?.tick_rate_hz || 10} Hz</div>
              </div>
              <StatusBadge status="nominal" label="INITIALIZED" />
            </div>

            <div className="bg-space-dark p-3 rounded-lg border border-border-hairline flex items-center justify-between">
              <div>
                <div className="font-semibold text-ice-primary">Mission Reliability & RTB</div>
                <div className="text-[11px] text-ice-muted">Degraded Ceiling & Divert Engine</div>
              </div>
              <StatusBadge status="nominal" label="READY (PH 10)" />
            </div>
          </div>
        </div>

        {/* Runtime Environment Manifest */}
        <div className="bg-space-surface border border-border-hairline rounded-xl p-5 shadow-lg flex flex-col justify-between">
          <div>
            <h3 className="text-sm font-bold uppercase tracking-wider text-ice-primary font-mono mb-3 pb-3 border-b border-border-hairline flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-accent-electric" />
              Runtime Specification
            </h3>
            <div className="space-y-2.5 font-mono text-xs">
              <div className="flex justify-between py-1 border-b border-border-hairline/40">
                <span className="text-ice-muted">PYTHON RUNTIME:</span>
                <span className="text-ice-primary">{systemInfo?.python_version || '3.14.7'}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-border-hairline/40">
                <span className="text-ice-muted">STREAM FREQUENCY:</span>
                <span className="text-accent-cyan">{systemInfo?.tick_rate_hz || 10.0} Hz</span>
              </div>
              <div className="flex justify-between py-1 border-b border-border-hairline/40">
                <span className="text-ice-muted">STALE TIMEOUT:</span>
                <span className="text-ice-primary">{systemInfo?.stale_timeout_sec || 2.0} s</span>
              </div>
              <div className="flex justify-between py-1 border-b border-border-hairline/40">
                <span className="text-ice-muted">RING BUFFER DEPTH:</span>
                <span className="text-ice-primary">{systemInfo?.ring_buffer_capacity || 3600} frames</span>
              </div>
              <div className="flex justify-between py-1 border-b border-border-hairline/40">
                <span className="text-ice-muted">DATABASE PATH:</span>
                <span className="text-accent-cyan truncate max-w-[160px]" title={systemInfo?.database_path}>
                  {systemInfo?.database_path || './data/spectar.db'}
                </span>
              </div>
            </div>
          </div>

          <div className="mt-4 pt-3 border-t border-border-hairline/60 text-center">
            <span className="text-[11px] font-mono text-ice-muted">
              Certified for MALE UAV High-Altitude Envelopes
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};
