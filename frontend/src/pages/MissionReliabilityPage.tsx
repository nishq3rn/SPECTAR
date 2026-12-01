/**
 * Module 7 — Mission Reliability & Operational Risk (Phase 10)
 * Dynamically integrated with Engine Health, Fault Diagnosis, Fuel Burn Integration,
 * Altitude Power Margins, and Provisional Failure Probability.
 */

import React from 'react';
import { useFlightContext } from '../context/FlightContext';

export const MissionReliabilityPage: React.FC = () => {
  const { flightState } = useFlightContext();

  if (!flightState) {
    return <div className="p-8 font-mono text-xs text-ice-muted">Load a flight to compute mission reliability.</div>;
  }

  const m = flightState.mission_reliability;
  const health = flightState.engine_health;
  const diag = flightState.fault_diagnosis;

  const decisionBadge =
    m?.mission_decision === 'RTB_RECOMMENDED'
      ? 'bg-rose-950/60 text-rose-300 border-rose-500/50 animate-pulse'
      : m?.mission_decision === 'CONTINUE_WITH_MONITORING'
      ? 'bg-amber-950/60 text-amber-300 border-amber-500/40'
      : m?.mission_decision === 'CONTINUE_MISSION'
      ? 'bg-emerald-950/50 text-emerald-300 border-emerald-500/40'
      : 'bg-slate-900 text-slate-400 border-slate-700';

  return (
    <div className="flex flex-col gap-5 select-none font-mono">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 bg-space-surface/90 border border-border-hairline p-4 rounded-xl">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-lg sm:text-xl font-bold text-ice-primary tracking-wide">
              MISSION RELIABILITY & PROVISIONAL RISK ASSESSMENT
            </h1>
            <span className="px-2 py-0.5 rounded text-[11px] bg-accent-electric/20 text-accent-cyan border border-accent-electric/40">
              {flightState.flight_id}
            </span>
          </div>
          <p className="text-xs text-ice-muted mt-0.5">{m?.estimate_basis}</p>
        </div>

        <span className={`px-3 py-1 rounded-lg border text-xs font-bold ${decisionBadge}`}>
          {m?.mission_decision || 'UNASSESSED'}
        </span>
      </div>

      {/* Primary KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-space-surface border border-border-hairline rounded-xl p-4">
          <div className="text-[10px] text-ice-muted uppercase">Mission Risk Classification</div>
          <div className="text-3xl font-bold text-accent-cyan mt-2">{m?.risk_classification || 'UNKNOWN'}</div>
          <div className="text-[11px] text-ice-muted mt-1">
            Risk Score: {m?.composite_risk_score !== null && m?.composite_risk_score !== undefined ? `${m.composite_risk_score}/100` : 'N/A'}
          </div>
        </div>

        <div className="bg-space-surface border border-border-hairline rounded-xl p-4">
          <div className="text-[10px] text-ice-muted uppercase">Provisional Failure Prob</div>
          <div className="text-3xl font-bold text-amber-300 mt-2">
            {m?.provisional_failure_probability_pct !== null && m?.provisional_failure_probability_pct !== undefined
              ? `${m.provisional_failure_probability_pct}%`
              : 'UNAVAIL'}
          </div>
          <div className="text-[10px] text-ice-muted mt-1">
            Separated from EHI ({health?.ehi ?? 'N/A'})
          </div>
        </div>

        <div className="bg-space-surface border border-border-hairline rounded-xl p-4">
          <div className="text-[10px] text-ice-muted uppercase">Altitude-Adjusted Power Margin</div>
          <div className="text-3xl font-bold text-emerald-400 mt-2">
            {m?.power_margin_kw !== null && m?.power_margin_kw !== undefined ? `${m.power_margin_kw > 0 ? '+' : ''}${m.power_margin_kw} kW` : 'UNAVAIL'}
          </div>
          <div className="text-[10px] text-ice-muted mt-1">
            Avail: {m?.available_power_kw ?? '—'} kW / Req: {m?.required_power_kw ?? '—'} kW
          </div>
        </div>

        <div className="bg-space-surface border border-border-hairline rounded-xl p-4">
          <div className="text-[10px] text-ice-muted uppercase">Fuel Reserve & Endurance</div>
          <div className="text-3xl font-bold text-ice-primary mt-2">
            {m?.estimated_endurance_hours !== null && m?.estimated_endurance_hours !== undefined ? `${m.estimated_endurance_hours} h` : 'UNAVAIL'}
          </div>
          <div className="text-[10px] text-ice-muted mt-1">
            Rem: {m?.remaining_fuel_l ?? '—'} L | Burned: {m?.total_fuel_consumed_l?.toFixed(2) ?? 0} L
          </div>
        </div>
      </div>

      {/* Recommendation Banner */}
      <div className={`p-4 rounded-xl border text-xs ${decisionBadge}`}>
        <strong>Operational Recommendation:</strong> {m?.recommendation}
        <div className="text-[10px] opacity-80 mt-1">
          Fuel Basis: {m?.fuel_basis} • Active Faults Linked: {diag?.active_fault_count ?? 0} • Engine Health: {health?.ehi ?? 'N/A'} ({health?.classification})
        </div>
      </div>

      {/* Dominant Risk Contributors Table */}
      <div className="bg-space-surface border border-border-hairline rounded-xl p-5 flex flex-col gap-3">
        <div className="flex items-center justify-between border-b border-border-hairline/60 pb-2">
          <span className="text-xs font-bold text-ice-primary uppercase">
            Dominant Mission Risk Contributors ({m?.contributors?.length || 0})
          </span>
          <span className="text-[11px] text-ice-muted">Synthesized from Health + Fault Diagnosis + Flight Envelope</span>
        </div>

        {(!m?.contributors || m.contributors.length === 0) ? (
          <div className="py-8 text-center text-xs text-ice-muted">
            ✅ Zero elevated propulsion risk contributors active in current flight state.
          </div>
        ) : (
          <div className="flex flex-col gap-2">
            {m.contributors.map((c, idx) => (
              <div key={idx} className="p-3 bg-space-dark rounded-lg border border-border-hairline flex items-center justify-between text-xs">
                <div>
                  <div className="font-bold text-ice-primary">{c.name}</div>
                  <div className="text-[10px] text-ice-muted">Source Module: {c.source}</div>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-amber-300 font-bold">+{c.contribution_pct}% impact</span>
                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${c.severity === 'CRITICAL' ? 'bg-rose-950/60 text-rose-300' : 'bg-amber-950/60 text-amber-300'}`}>
                    {c.severity}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
