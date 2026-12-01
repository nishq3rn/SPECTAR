import React from 'react';
import { TopBar } from '../components/app/TopBar';
import { FlightSelectorBar } from '../components/app/FlightSelectorBar';
import { NavRail } from '../components/app/NavRail';
import { SystemHealthResponse } from '../types/api';
import { useFlightContext } from '../context/FlightContext';

interface AppLayoutProps {
  health: SystemHealthResponse | null;
  loading: boolean;
  error: string | null;
  activeNav: string;
  onSelectNav: (id: string) => void;
  onRefresh: () => void;
  children: React.ReactNode;
}

export const AppLayout: React.FC<AppLayoutProps> = ({
  health,
  loading,
  error,
  activeNav,
  onSelectNav,
  onRefresh,
  children,
}) => {
  const { flightState, wsConnected } = useFlightContext();

  return (
    <div className="flex flex-col h-screen w-screen bg-space-dark text-ice-primary overflow-hidden">
      {/* Top Bar */}
      <TopBar health={health} loading={loading} error={error} onRefresh={onRefresh} />

      {/* Global Flight Selector & Replay Control Strip */}
      <FlightSelectorBar />

      {/* Main Container */}
      <div className="flex flex-1 overflow-hidden">
        {/* Navigation Rail */}
        <NavRail activeId={activeNav} onSelect={onSelectNav} />

        {/* Viewport Content */}
        <main className="flex-1 overflow-y-auto p-6 bg-radial-gradient">
          <div className="max-w-7xl mx-auto">{children}</div>
        </main>
      </div>

      {/* Bottom Ground Station Status Rail */}
      <footer className="h-7 bg-space-surface border-t border-border-hairline px-4 flex items-center justify-between text-[11px] font-mono text-ice-muted select-none">
        <div className="flex items-center gap-4 truncate">
          <span className="flex items-center gap-1.5">
            <span className={`w-1.5 h-1.5 rounded-full ${health ? 'bg-status-nominal' : 'bg-status-critical'}`} />
            API: {health ? 'CONNECTED' : 'DISCONNECTED'}
          </span>
          <span>|</span>
          <span>STREAM: {wsConnected ? 'WS DUPLEX' : 'HTTP POLL'} ({flightState?.stream_status || 'IDLE'})</span>
          <span>|</span>
          <span>ACTIVE: {flightState?.flight_id || 'NONE'} ({flightState?.current_index || 0}/{flightState?.total_records || 0})</span>
          <span className="hidden md:inline">|</span>
          <span className="hidden md:inline">DB: {health?.database.engine.toUpperCase() || 'UNAVAILABLE'} ({health?.database.latency_ms || 0}ms)</span>
        </div>
        <div className="flex items-center gap-3 flex-shrink-0">
          <span className="text-accent-cyan">{flightState?.source_banner || 'PROJECT SPECTAR'}</span>
        </div>
      </footer>
    </div>
  );
};
