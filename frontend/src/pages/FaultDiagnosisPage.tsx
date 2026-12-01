/**
 * Module 5 — Multi-Layer Fault Diagnosis & Evidence Fusion (Phase 9 Fusion)
 * Displays active and recovered faults across Normal -> Warning -> Critical -> Recovered lifecycle.
 * Distinguishes SUSPECTED anomalies from CONFIRMED faults with full evidence, methodology, and action.
 */

import React, { useMemo, useState } from 'react';
import { useFlightContext } from '../context/FlightContext';
import { FaultEventItem } from '../types/api';

export const FaultDiagnosisPage: React.FC = () => {
  const { flightState } = useFlightContext();
  const [lifecycleFilter, setLifecycleFilter] = useState<'ALL' | 'CONFIRMED' | 'SUSPECTED' | 'RECOVERED'>('ALL');
  const [selectedFault, setSelectedFault] = useState<FaultEventItem | null>(null);

  const diag = flightState?.fault_diagnosis;
  const activeFaults = diag?.active_faults || [];
  const recoveredFaults = diag?.recovered_faults || [];

  const allFaults = useMemo(() => [...activeFaults, ...recoveredFaults], [activeFaults, recoveredFaults]);

  const filteredFaults = useMemo(() => {
    if (lifecycleFilter === 'ALL') return allFaults;
    return allFaults.filter((f) => f.lifecycle_state === lifecycleFilter);
  }, [allFaults, lifecycleFilter]);

  const activeFocus = selectedFault && allFaults.some((f) => f.fault_code === selectedFault.fault_code)
    ? allFaults.find((f) => f.fault_code === selectedFault.fault_code) || null
    : filteredFaults[0] || null;

  if (!flightState) {
    return <div className="p-8 font-mono text-xs text-ice-muted">Load a flight to inspect multi-layer fault diagnosis.</div>;
  }

  return (
    <div className="flex flex-col gap-5 select-none font-mono">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 bg-space-surface/90 border border-border-hairline p-4 rounded-xl">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-lg sm:text-xl font-bold text-ice-primary tracking-wide">
              MULTI-LAYER FAULT DIAGNOSIS & EVIDENCE FUSION
            </h1>
            <span
              className={`px-2.5 py-0.5 rounded text-[11px] font-bold border ${
                diag?.overall_alert_state === 'CRITICAL'
                  ? 'bg-rose-950/60 text-rose-300 border-rose-500/50 animate-pulse'
                  : diag?.overall_alert_state === 'WARNING'
                  ? 'bg-amber-950/60 text-amber-300 border-amber-500/40'
                  : diag?.overall_alert_state === 'RECOVERED'
                  ? 'bg-cyan-950/50 text-accent-cyan border-cyan-500/40'
                  : 'bg-emerald-950/50 text-emerald-400 border-emerald-500/40'
              }`}
            >
              LIFECYCLE: {diag?.overall_alert_state || 'NORMAL'}
            </span>
          </div>
          <p className="text-xs text-ice-muted mt-1">
            Combines Physics Residuals, Threshold Rules, Statistical Dispersion, Temporal Persistence & ML Evidence
            {diag?.dataset_maintenance_context && (
              <span className="text-amber-300 ml-2">| Ground Truth Label: {diag.dataset_maintenance_context}</span>
            )}
          </p>
        </div>

        {/* Lifecycle Filter Pills */}
        <div className="flex gap-1.5 text-[11px]">
          {(['ALL', 'CONFIRMED', 'SUSPECTED', 'RECOVERED'] as const).map((lf) => (
            <button
              key={lf}
              onClick={() => setLifecycleFilter(lf)}
              className={`px-2.5 py-1 rounded-lg border ${
                lifecycleFilter === lf
                  ? 'bg-accent-electric text-white border-accent-cyan font-bold'
                  : 'bg-space-dark text-ice-muted border-border-hairline hover:text-ice-primary'
              }`}
            >
              {lf}
            </button>
          ))}
        </div>
      </div>

      {/* Main Split Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Detected / Recovered Fault List */}
        <div className="bg-space-surface border border-border-hairline rounded-xl p-4 flex flex-col gap-3">
          <div className="flex items-center justify-between border-b border-border-hairline/60 pb-2 text-xs">
            <span className="font-bold text-ice-primary uppercase">Detected Anomalies & Faults ({filteredFaults.length})</span>
          </div>

          {filteredFaults.length === 0 ? (
            <div className="py-10 text-center text-xs text-ice-muted">
              ✅ Zero faults in "{lifecycleFilter}" state for {flightState.flight_id} at T+{flightState.current_timestamp_sec.toFixed(1)}s.
            </div>
          ) : (
            <div className="flex flex-col gap-2.5">
              {filteredFaults.map((f) => {
                const isSel = activeFocus?.fault_code === f.fault_code;
                return (
                  <div
                    key={f.fault_code}
                    onClick={() => setSelectedFault(f)}
                    className={`p-3.5 rounded-xl border cursor-pointer transition-all ${
                      isSel ? 'bg-accent-electric/15 border-accent-cyan' : 'bg-space-dark/80 border-border-hairline hover:border-ice-muted/40'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-bold text-ice-primary">{f.fault_name}</span>
                      <span
                        className={`px-1.5 py-0.5 rounded text-[9px] font-bold border ${
                          f.lifecycle_state === 'CONFIRMED'
                            ? 'bg-rose-950/60 text-rose-300 border-rose-500/40'
                            : f.lifecycle_state === 'SUSPECTED'
                            ? 'bg-amber-950/60 text-amber-300 border-amber-500/40'
                            : 'bg-cyan-950/50 text-accent-cyan border-cyan-500/40'
                        }`}
                      >
                        {f.lifecycle_state}
                      </span>
                    </div>
                    <div className="flex items-center justify-between text-[10px] text-ice-muted mt-2">
                      <span>{f.severity} • {f.subsystem}</span>
                      <span className="text-accent-cyan font-bold">{(f.confidence * 100).toFixed(0)}% Conf</span>
                    </div>
                    <div className="text-[10px] text-ice-muted mt-1">
                      First Detected: T+{f.first_detected_t}s • Persistence: {f.persistence_steps} frames
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Detailed Evidence, Methodology & Recommended Inspection Explorer */}
        <div className="lg:col-span-2 bg-space-surface border border-border-hairline rounded-xl p-5 flex flex-col gap-4">
          <div className="flex items-center justify-between border-b border-border-hairline/60 pb-2">
            <span className="text-sm font-bold text-ice-primary uppercase">
              Diagnostic Evidence & Explainability Record
            </span>
            {activeFocus && (
              <span className="text-xs px-2 py-0.5 rounded bg-space-dark border border-border-hairline text-accent-cyan">
                {activeFocus.fault_code}
              </span>
            )}
          </div>

          {!activeFocus ? (
            <div className="py-16 text-center text-xs text-ice-muted">
              No active fault hypothesis is open at this timestamp. Fault confirmation requires sustained multi-frame evidence.
            </div>
          ) : (
            <div className="flex flex-col gap-4 text-xs">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="p-2.5 bg-space-dark rounded-lg border border-border-hairline">
                  <span className="text-[10px] text-ice-muted block">Severity</span>
                  <span className={activeFocus.severity === 'CRITICAL' ? 'text-rose-400 font-bold' : 'text-amber-300 font-bold'}>
                    {activeFocus.severity}
                  </span>
                </div>
                <div className="p-2.5 bg-space-dark rounded-lg border border-border-hairline">
                  <span className="text-[10px] text-ice-muted block">Lifecycle State</span>
                  <span className="text-accent-cyan font-bold">{activeFocus.lifecycle_state}</span>
                </div>
                <div className="p-2.5 bg-space-dark rounded-lg border border-border-hairline">
                  <span className="text-[10px] text-ice-muted block">Detection Timestamp</span>
                  <span className="text-ice-primary font-bold">T+{activeFocus.first_detected_t}s</span>
                </div>
                <div className="p-2.5 bg-space-dark rounded-lg border border-border-hairline">
                  <span className="text-[10px] text-ice-muted block">Confidence Score</span>
                  <span className="text-emerald-400 font-bold">{(activeFocus.confidence * 100).toFixed(1)}%</span>
                </div>
              </div>

              <div className="p-3.5 bg-space-dark rounded-lg border border-border-hairline">
                <div className="text-[10px] text-accent-cyan font-bold uppercase mb-1">Detection Methodology</div>
                <div className="text-ice-primary">{activeFocus.detection_methodology}</div>
              </div>

              <div className="p-3.5 bg-space-dark rounded-lg border border-border-hairline">
                <div className="text-[10px] text-emerald-400 font-bold uppercase mb-1.5">Supporting Sensor & Residual Evidence</div>
                <ul className="list-disc list-inside space-y-1 text-ice-primary">
                  {activeFocus.supporting_evidence.map((ev, i) => (
                    <li key={i}>{ev}</li>
                  ))}
                </ul>
              </div>

              <div className="p-3.5 bg-space-dark rounded-lg border border-border-hairline">
                <div className="text-[10px] text-ice-muted font-bold uppercase mb-1">Engineering Explanation</div>
                <div className="text-ice-secondary leading-relaxed">{activeFocus.explanation}</div>
              </div>

              <div className="p-3.5 bg-amber-950/20 rounded-lg border border-amber-500/40">
                <div className="text-[10px] text-amber-300 font-bold uppercase mb-1">Recommended Inspection / Action</div>
                <div className="text-ice-primary">{activeFocus.recommended_action}</div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
