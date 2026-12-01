import React, { useState, useEffect } from 'react';
import { StatusBadge } from '../common/StatusBadge';
import { SystemHealthResponse } from '../../types/api';
import { useFlightContext } from '../../context/FlightContext';

interface TopBarProps {
  health: SystemHealthResponse | null;
  loading: boolean;
  error: string | null;
  onRefresh: () => void;
}

export const TopBar: React.FC<TopBarProps> = ({ health, loading, error, onRefresh }) => {
  const [utcTime, setUtcTime] = useState<string>('');
  const { flightState } = useFlightContext();

  useEffect(() => {
    const updateTime = () => {
      const now = new Date();
      setUtcTime(now.toUTCString().replace('GMT', 'UTC'));
    };
    updateTime();
    const interval = setInterval(updateTime, 1000);
    return () => clearInterval(interval);
  }, []);

  const getSystemStatus = () => {
    if (loading && !health) return { status: 'offline', label: 'CONNECTING...' };
    if (error || !health) return { status: 'critical', label: 'BACKEND OFFLINE' };
    if (health.status === 'healthy') return { status: 'healthy', label: `ONLINE (${health.database.latency_ms}ms)` };
    return { status: 'degraded', label: 'DEGRADED' };
  };

  const sys = getSystemStatus();
  const activeMeta = flightState?.flight_meta;

  return (
    <header className="h-14 bg-space-surface border-b border-border-hairline px-4 flex items-center justify-between select-none">
      {/* Brand & Callsign */}
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded bg-accent-electric/20 border border-accent-electric flex items-center justify-center font-mono font-bold text-sm text-accent-cyan shadow-[0_0_10px_rgba(30,107,255,0.3)]">
            S
          </div>
          <div>
            <h1 className="font-bold tracking-tight text-sm text-ice-primary leading-tight">SPECTAR</h1>
            <div className="text-[10px] font-mono text-accent-cyan tracking-wider leading-none">AERO DIGITAL TWIN</div>
          </div>
        </div>

        <div className="h-4 w-px bg-border-hairline mx-1" />

        <div className="flex items-center gap-2">
          <span className="text-[11px] font-mono text-ice-muted uppercase">FLIGHT:</span>
          <span className="text-xs font-mono font-semibold text-ice-primary bg-space-dark px-2 py-0.5 rounded border border-border-hairline">
            {flightState?.flight_id || 'NONE'}
          </span>
          <span className="text-[11px] font-mono text-ice-muted uppercase ml-1 hidden sm:inline">PHASE:</span>
          <span className="text-xs font-mono text-accent-cyan bg-cyan-950/40 px-2 py-0.5 rounded border border-cyan-500/30 hidden sm:inline">
            {flightState?.digital_twin?.operating_state || 'STANDBY'}
          </span>
        </div>
      </div>

      {/* Active Aircraft/Engine Profile & Reference */}
      <div className="hidden lg:flex items-center gap-3 text-xs font-mono bg-space-dark/80 px-3 py-1 rounded border border-border-hairline max-w-md truncate">
        <span className="text-ice-muted">ENGINE PROFILE:</span>
        <span className="font-semibold text-ice-primary truncate">
          {activeMeta?.engine_profile || health?.twin_engine.target_model || 'AUSTRO_E4P_AE330'}
        </span>
        <span className="text-border-hairline">|</span>
        <span className="text-ice-muted">REF:</span>
        <span className="text-accent-cyan truncate">
          {activeMeta?.engine_profile === 'GA_PISTON' ? 'NGAFID Piston Ref' : health?.twin_engine.certified_tcds || 'EASA.E.200'}
        </span>
      </div>

      {/* Connection State, UTC Clock, Refresh */}
      <div className="flex items-center gap-3">
        <div className="text-right hidden sm:block">
          <div className="text-xs font-mono font-medium text-ice-primary">{utcTime || 'SYNCHRONIZING...'}</div>
          <div className="text-[10px] font-mono text-ice-muted">GROUND STATION CLOCK</div>
        </div>

        <div className="flex items-center gap-2">
          <StatusBadge status={sys.status} label={sys.label} />
          <button
            onClick={onRefresh}
            title="Refresh Backend Telemetry & Health"
            className="p-1.5 rounded text-ice-muted hover:text-ice-primary hover:bg-space-elevated border border-transparent hover:border-border-hairline transition-all"
          >
            <svg className={`w-4 h-4 ${loading ? 'animate-spin text-accent-cyan' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
          </button>
        </div>
      </div>
    </header>
  );
};
