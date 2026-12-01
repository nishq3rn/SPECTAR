/**
 * Project SPECTAR — Global Flight Selection & Telemetry Stream Control Bar
 * Positioned prominently in the global mission-control bar without disrupting the left sidebar.
 * Provides search/filter catalog, detailed pre-load dataset provenance inspector,
 * explicit RECORDED FLIGHT DATA — LIVE REPLAY MODE badge, and synchronized playback controls.
 */

import React, { useMemo, useState } from 'react';
import { useFlightContext } from '../../context/FlightContext';
import { FlightMetadataItem } from '../../types/api';

function formatTimeSec(sec: number): string {
  const s = Math.max(0, Math.floor(sec));
  const hrs = Math.floor(s / 3600);
  const mins = Math.floor((s % 3600) / 60);
  const rem = s % 60;
  if (hrs > 0) {
    return `${hrs.toString().padStart(2, '0')}:${mins.toString().padStart(2, '0')}:${rem.toString().padStart(2, '0')}`;
  }
  return `${mins.toString().padStart(2, '0')}:${rem.toString().padStart(2, '0')}`;
}

export const FlightSelectorBar: React.FC = () => {
  const {
    flights,
    flightState,
    switchingFlight,
    wsConnected,
    selectFlight,
    startStream,
    pauseStream,
    resumeStream,
    stopStream,
    resetStream,
    setSpeed,
  } = useFlightContext();

  const [drawerOpen, setDrawerOpen] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [categoryFilter, setCategoryFilter] = useState<'ALL' | 'A_ACTUAL_FLIGHT' | 'D_SIMULATED_REPLAY'>('ALL');
  const [previewFlight, setPreviewFlight] = useState<FlightMetadataItem | null>(null);

  const activeMeta = flightState?.flight_meta;
  const activeId = flightState?.flight_id || 'NONE';
  const status = flightState?.stream_status || 'IDLE';
  const isPlaying = status === 'PLAYING';
  const isPaused = status === 'PAUSED';
  const speed = flightState?.speed_multiplier ?? 1.0;

  const filteredFlights = useMemo(() => {
    return flights.filter((f) => {
      if (categoryFilter !== 'ALL' && f.category !== categoryFilter) return false;
      if (searchTerm.trim()) {
        const q = searchTerm.toLowerCase();
        return (
          f.flight_id.toLowerCase().includes(q) ||
          f.title.toLowerCase().includes(q) ||
          f.maintenance_label.toLowerCase().includes(q) ||
          f.dataset_source.toLowerCase().includes(q) ||
          f.engine_or_aircraft.toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [flights, categoryFilter, searchTerm]);

  const openModal = () => {
    const current = flights.find((f) => f.flight_id === activeId) || flights[0] || null;
    setPreviewFlight(current);
    setDrawerOpen(true);
  };

  const handleConfirmLoadFlight = async (flightId: string) => {
    setDrawerOpen(false);
    await selectFlight(flightId);
  };

  const isActualRecorded = activeMeta?.category === 'A_ACTUAL_FLIGHT';

  return (
    <>
      <div className="bg-space-dark/95 border-b border-border-hairline px-4 py-2 flex flex-wrap items-center justify-between gap-3 select-none z-30">
        {/* Left: Active Flight Pill + Mode Banner */}
        <div className="flex flex-wrap items-center gap-2.5">
          <button
            onClick={openModal}
            disabled={switchingFlight}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-space-surface hover:bg-space-elevated border border-accent-electric/50 text-xs font-mono transition-all shadow-[0_0_12px_rgba(30,107,255,0.2)]"
            title="Inspect Dataset Catalog & Switch Active Flight"
          >
            <span className="w-2 h-2 rounded-full bg-accent-cyan animate-pulse" />
            <span className="font-bold text-accent-cyan">{switchingFlight ? 'LOADING...' : activeId}</span>
            <span className="text-ice-primary hidden sm:inline truncate max-w-[260px]">
              {activeMeta ? `— ${activeMeta.title.replace('[SIMULATED REPLAY] ', '')}` : 'Select Flight Dataset'}
            </span>
            <span className="text-ice-muted text-[10px] ml-1">▼ Switch</span>
          </button>

          {/* Mandatory Telemetry Source Mode Indicator (Part 10 Rule 6) */}
          <span
            className={`px-2.5 py-1 rounded text-[10px] font-mono font-bold tracking-wide border ${
              flightState?.hardware_connected
                ? 'bg-emerald-950/60 text-emerald-300 border-emerald-500/40'
                : isActualRecorded
                ? 'bg-cyan-950/50 text-accent-cyan border-cyan-500/40'
                : 'bg-amber-950/50 text-amber-300 border-amber-500/40'
            }`}
          >
            {flightState?.hardware_connected
              ? 'LIVE PHYSICAL HARDWARE CONNECTED'
              : isActualRecorded
              ? 'RECORDED FLIGHT DATA — LIVE REPLAY MODE'
              : 'SIMULATED CALIBRATION REPLAY MODE'}
          </span>

          {/* Active Flight Operating State Badge */}
          <span className="hidden xl:inline-flex items-center gap-1.5 px-2 py-0.5 rounded bg-space-surface border border-border-hairline text-[10px] font-mono text-ice-muted">
            <span>OP:</span>
            <span className="text-ice-primary font-semibold">{flightState?.digital_twin?.operating_state || 'STANDBY'}</span>
          </span>
        </div>

        {/* Center/Right: Synchronized Global Stream Controls & Timeline */}
        <div className="flex flex-wrap items-center gap-2 font-mono text-xs">
          {/* Play / Pause / Stop / Reset */}
          {isPlaying ? (
            <button
              onClick={() => pauseStream()}
              className="px-2.5 py-1 rounded bg-amber-500/20 hover:bg-amber-500/30 text-amber-300 border border-amber-500/50 font-semibold transition-all"
            >
              ⏸ Pause
            </button>
          ) : (
            <button
              onClick={() => (isPaused ? resumeStream() : startStream(speed))}
              disabled={!flightState?.flight_id || switchingFlight}
              className="px-3 py-1 rounded bg-accent-electric hover:bg-accent-electric/80 text-white border border-accent-cyan/40 font-semibold shadow-[0_0_10px_rgba(30,107,255,0.35)] transition-all disabled:opacity-40"
            >
              ▶ {isPaused ? 'Resume' : 'Start Stream'}
            </button>
          )}

          <button
            onClick={() => stopStream()}
            disabled={status === 'IDLE' || status === 'STOPPED'}
            className="px-2 py-1 rounded bg-rose-950/40 hover:bg-rose-900/50 text-rose-300 border border-rose-500/40 transition-all disabled:opacity-35"
            title="Stop Stream"
          >
            ⏹ Stop
          </button>

          <button
            onClick={() => resetStream()}
            disabled={!flightState?.flight_id}
            className="px-2 py-1 rounded bg-space-surface hover:bg-space-elevated text-ice-muted hover:text-ice-primary border border-border-hairline transition-all"
            title="Reset Flight to T+00:00"
          >
            ↻ Reset
          </button>

          {/* Speed Pills */}
          <div className="hidden md:flex items-center gap-1 bg-space-surface p-0.5 rounded border border-border-hairline ml-1">
            {[1, 2, 3, 4, 5, 10, 20].map((spd) => (
              <button
                key={spd}
                onClick={() => setSpeed(spd)}
                className={`px-1.5 py-0.5 rounded text-[10px] transition-colors ${
                  speed === spd
                    ? 'bg-accent-cyan text-space-dark font-bold'
                    : 'text-ice-muted hover:text-ice-primary'
                }`}
              >
                {spd}x
              </button>
            ))}
          </div>

          {/* Synchronized Flight Timestamp & Status Pill */}
          <div className="flex items-center gap-2 bg-space-surface px-2.5 py-1 rounded border border-border-hairline ml-1">
            <span
              className={`w-1.5 h-1.5 rounded-full ${
                isPlaying
                  ? 'bg-status-nominal shadow-[0_0_6px_rgba(16,185,129,0.9)]'
                  : isPaused
                  ? 'bg-status-caution'
                  : status === 'COMPLETED'
                  ? 'bg-accent-cyan'
                  : 'bg-slate-500'
              }`}
            />
            <span className="text-[11px] font-bold text-ice-primary">
              T+{formatTimeSec(flightState?.current_timestamp_sec || 0)}
            </span>
            <span className="text-[10px] text-ice-muted">
              / {formatTimeSec(flightState?.total_duration_sec || 0)}
            </span>
            <span className="text-[10px] text-accent-cyan font-bold">({status})</span>
            <span className={`text-[9px] px-1 rounded ${wsConnected ? 'bg-emerald-950/60 text-emerald-400' : 'bg-slate-800 text-slate-400'}`}>
              {wsConnected ? 'WS' : 'HTTP'}
            </span>
          </div>
        </div>
      </div>

      {/* Flight Selector Modal + Pre-Load Informative Details Panel */}
      {drawerOpen && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-space-surface border border-border-hairline rounded-2xl w-full max-w-5xl max-h-[88vh] flex flex-col shadow-2xl overflow-hidden">
            {/* Modal Header */}
            <div className="p-4 border-b border-border-hairline flex flex-wrap items-center justify-between gap-3 bg-space-dark/60">
              <div>
                <h2 className="text-base font-mono font-bold text-ice-primary tracking-wide">
                  GLOBAL FLIGHT DATASET REPOSITORY & PROVENANCE INSPECTOR
                </h2>
                <p className="text-[11px] font-mono text-ice-muted mt-0.5">
                  Category A (Actual Recorded Flights) strictly separated from Category D (Calibrated Simulation Replays)
                </p>
              </div>
              <button
                onClick={() => setDrawerOpen(false)}
                className="px-3 py-1 rounded-lg bg-space-elevated hover:bg-space-dark text-xs font-mono text-ice-primary border border-border-hairline"
              >
                ✕ Close
              </button>
            </div>

            {/* Search & Category Filter Row */}
            <div className="p-3 border-b border-border-hairline/70 flex flex-wrap items-center gap-3 bg-space-surface">
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Search flight ID, fault label, engine, or archive source..."
                className="flex-1 min-w-[240px] bg-space-dark border border-border-hairline rounded-lg px-3 py-1.5 text-xs font-mono text-ice-primary focus:outline-none focus:border-accent-cyan"
              />
              <div className="flex gap-1.5 font-mono text-[11px]">
                {[
                  { id: 'ALL', label: `All (${flights.length})` },
                  { id: 'A_ACTUAL_FLIGHT', label: 'Cat A: Real Flights' },
                  { id: 'D_SIMULATED_REPLAY', label: 'Cat D: Calibrated Sim' },
                ].map((cat) => (
                  <button
                    key={cat.id}
                    onClick={() => setCategoryFilter(cat.id as any)}
                    className={`px-2.5 py-1.5 rounded-lg border transition-all ${
                      categoryFilter === cat.id
                        ? 'bg-accent-electric text-white border-accent-cyan/60 font-bold'
                        : 'bg-space-dark text-ice-muted border-border-hairline hover:text-ice-primary'
                    }`}
                  >
                    {cat.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Split Body: Left Flight List, Right Pre-Load Details Inspector */}
            <div className="flex-1 overflow-hidden grid grid-cols-1 lg:grid-cols-12">
              {/* Flight List */}
              <div className="lg:col-span-5 overflow-y-auto border-r border-border-hairline p-3 flex flex-col gap-2 bg-space-dark/40">
                {filteredFlights.length === 0 ? (
                  <div className="p-6 text-center text-xs font-mono text-ice-muted">
                    No matching flights found.
                  </div>
                ) : (
                  filteredFlights.map((fl) => {
                    const isPreview = previewFlight?.flight_id === fl.flight_id;
                    const isActive = activeId === fl.flight_id;
                    const isCatA = fl.category === 'A_ACTUAL_FLIGHT';
                    return (
                      <div
                        key={fl.flight_id}
                        onClick={() => setPreviewFlight(fl)}
                        className={`p-3 rounded-xl border cursor-pointer transition-all font-mono ${
                          isPreview
                            ? 'bg-accent-electric/15 border-accent-cyan shadow-[0_0_12px_rgba(0,210,255,0.18)]'
                            : 'bg-space-surface/80 border-border-hairline hover:border-ice-muted/50'
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-bold text-accent-cyan">{fl.flight_id}</span>
                          <span
                            className={`text-[9px] px-1.5 py-0.5 rounded border font-bold ${
                              isCatA
                                ? 'bg-emerald-950/60 text-emerald-300 border-emerald-500/40'
                                : 'bg-amber-950/50 text-amber-300 border-amber-500/40'
                            }`}
                          >
                            {isCatA ? 'ACTUAL FLIGHT' : 'SIMULATED'}
                          </span>
                        </div>
                        <div className="text-xs font-semibold text-ice-primary mt-1 leading-snug">
                          {fl.title}
                        </div>
                        <div className="flex items-center justify-between text-[10px] text-ice-muted mt-1.5">
                          <span>{fl.record_count} obs • {formatTimeSec(fl.duration_sec)}</span>
                          <span className="text-ice-primary/80">{fl.completeness_pct}% complete</span>
                        </div>
                        {isActive && (
                          <div className="text-[10px] text-emerald-400 font-bold mt-1">
                            ● CURRENTLY ACTIVE IN STREAM
                          </div>
                        )}
                      </div>
                    );
                  })
                )}
              </div>

              {/* Pre-Load Details Panel */}
              <div className="lg:col-span-7 overflow-y-auto p-5 flex flex-col justify-between gap-4 font-mono">
                {!previewFlight ? (
                  <div className="m-auto text-xs text-ice-muted">Select a flight record to inspect provenance and telemetry schema.</div>
                ) : (
                  <>
                    <div className="flex flex-col gap-4">
                      <div className="flex items-start justify-between gap-3 border-b border-border-hairline pb-3">
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="text-sm font-bold text-accent-cyan">{previewFlight.flight_id}</span>
                            <span className="text-[10px] px-2 py-0.5 rounded bg-space-dark border border-border-hairline text-ice-primary">
                              {previewFlight.validation_status}
                            </span>
                          </div>
                          <h3 className="text-sm font-bold text-ice-primary mt-1">{previewFlight.title}</h3>
                          <div className="text-[11px] text-ice-muted mt-0.5">{previewFlight.category_label}</div>
                        </div>
                      </div>

                      {/* Structured 12-Field Metadata Grid */}
                      <div className="grid grid-cols-2 gap-2.5 text-[11px]">
                        <div className="p-2.5 bg-space-dark rounded-lg border border-border-hairline">
                          <span className="text-[10px] text-ice-muted block">Aircraft / Engine ID</span>
                          <span className="text-ice-primary font-semibold">{previewFlight.engine_or_aircraft}</span>
                        </div>
                        <div className="p-2.5 bg-space-dark rounded-lg border border-border-hairline">
                          <span className="text-[10px] text-ice-muted block">Dataset Source</span>
                          <span className="text-ice-primary break-words">{previewFlight.dataset_source}</span>
                        </div>
                        <div className="p-2.5 bg-space-dark rounded-lg border border-border-hairline">
                          <span className="text-[10px] text-ice-muted block">Duration & Observations</span>
                          <span className="text-accent-cyan font-bold">
                            {formatTimeSec(previewFlight.duration_sec)} ({previewFlight.record_count} obs @ {previewFlight.sampling_rate_hz} Hz)
                          </span>
                        </div>
                        <div className="p-2.5 bg-space-dark rounded-lg border border-border-hairline">
                          <span className="text-[10px] text-ice-muted block">Flight Date & Completeness</span>
                          <span className="text-ice-primary">
                            {previewFlight.flight_date} • <strong className="text-emerald-400">{previewFlight.completeness_pct}%</strong>
                          </span>
                        </div>
                        <div className="p-2.5 bg-space-dark rounded-lg border border-border-hairline col-span-2">
                          <span className="text-[10px] text-ice-muted block">Operating Conditions & Maintenance Context</span>
                          <span className="text-ice-primary">{previewFlight.operating_conditions}</span>
                          <div className="text-amber-300 mt-1">
                            Label: {previewFlight.maintenance_label} ({previewFlight.maintenance_timing})
                          </div>
                          <div className="text-ice-muted mt-0.5">{previewFlight.maintenance_notes}</div>
                        </div>
                      </div>

                      {/* Available vs Unavailable Telemetry Channels */}
                      <div>
                        <div className="text-[10px] text-ice-muted uppercase mb-1.5">
                          Available Telemetry Channels ({previewFlight.available_channels?.length || 0})
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {(previewFlight.available_channels || []).map((ch) => (
                            <span key={ch} className="px-2 py-0.5 rounded text-[10px] bg-emerald-950/40 text-emerald-300 border border-emerald-500/30">
                              {ch}
                            </span>
                          ))}
                        </div>
                      </div>

                      {previewFlight.unavailable_channels && previewFlight.unavailable_channels.length > 0 && (
                        <div>
                          <div className="text-[10px] text-ice-muted uppercase mb-1.5">
                            Unavailable Channels (Not Present — Never Fabricated: {previewFlight.unavailable_channels.length})
                          </div>
                          <div className="flex flex-wrap gap-1.5">
                            {previewFlight.unavailable_channels.map((ch) => (
                              <span key={ch} className="px-2 py-0.5 rounded text-[10px] bg-slate-900 text-slate-400 border border-slate-700/60">
                                {ch}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}

                      <div className="p-2.5 bg-amber-950/20 border border-amber-500/30 rounded-lg text-[10px] text-amber-200/90">
                        <strong>Engineering Limitations & Validation Notes:</strong> {previewFlight.limitations}
                      </div>
                    </div>

                    {/* Load Action Footer */}
                    <div className="pt-3 border-t border-border-hairline flex items-center justify-end gap-3">
                      <button
                        onClick={() => setDrawerOpen(false)}
                        className="px-4 py-2 rounded-lg bg-space-elevated text-xs text-ice-muted border border-border-hairline hover:text-ice-primary"
                      >
                        Cancel
                      </button>
                      <button
                        onClick={() => handleConfirmLoadFlight(previewFlight.flight_id)}
                        className="px-5 py-2 rounded-lg bg-accent-electric hover:bg-accent-electric/80 text-white text-xs font-bold shadow-[0_0_15px_rgba(30,107,255,0.4)] transition-all"
                      >
                        Load Flight ({previewFlight.flight_id}) Into Global Stream
                      </button>
                    </div>
                  </>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
