/**
 * Module 4 — Predictive Engine Health Index (Phase 9 EHI)
 * Computes and displays scientifically justified factor decomposition, confidence intervals,
 * parameter deviations, and live flight health progression strictly from active FlightContext.
 */

import React from 'react';
import { useFlightContext } from '../context/FlightContext';
import { StatusBadge } from '../components/common/StatusBadge';

export const EngineHealthPage: React.FC = () => {
  const { flightState } = useFlightContext();

  if (!flightState) {
    return <div className="p-8 font-mono text-xs text-ice-muted">Select a flight to inspect Engine Health Index.</div>;
  }

  const health = flightState.engine_health;
  const ehiHistory = flightState.predictive_analysis?.historical_ehi_trace || [];
  const ehiScore = health?.ehi;
  const classification = health?.classification || 'UNKNOWN';
  const factors = health?.factor_contributions || [];
  const contributors = health?.contributing_parameters || [];

  // Build EHI trajectory SVG line
  const ehiPoints = ehiHistory
    .map((pt, i) => {
      if (pt.ehi === null || pt.ehi === undefined) return null;
      const x = (i / Math.max(1, ehiHistory.length - 1)) * 680;
      const y = 120 - (Math.min(100, Math.max(0, pt.ehi)) / 100) * 105;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .filter(Boolean)
    .join(' ');

  return (
    <div className="flex flex-col gap-5 select-none font-mono">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 bg-space-surface/90 border border-border-hairline p-4 rounded-xl">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-lg sm:text-xl font-bold text-ice-primary tracking-wide">
              ENGINE HEALTH INDEX & MATHEMATICAL FACTOR DECOMPOSITION
            </h1>
            <span className="px-2 py-0.5 rounded text-[11px] bg-accent-electric/20 text-accent-cyan border border-accent-electric/40">
              {flightState.flight_id}
            </span>
          </div>
          <p className="text-xs text-ice-muted mt-0.5">
            Derived purely from real telemetry deviations, rotational stability, active faults, and sensor availability
          </p>
        </div>
        <div className="text-xs text-ice-muted">
          Samples Recorded: <strong className="text-accent-cyan">{ehiHistory.length}</strong>
        </div>
      </div>

      {/* Primary KPI & Factor Breakdown */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Composite EHI Card */}
        <div className="bg-space-surface border border-border-hairline rounded-xl p-5 flex flex-col justify-between">
          <div className="flex items-center justify-between border-b border-border-hairline/60 pb-3">
            <span className="text-xs text-ice-muted uppercase">Composite EHI</span>
            <StatusBadge
              status={
                classification === 'OPTIMAL' || classification === 'ACCEPTABLE'
                  ? 'healthy'
                  : classification === 'DEGRADED'
                  ? 'caution'
                  : classification === 'CRITICAL'
                  ? 'critical'
                  : 'offline'
              }
              label={classification}
            />
          </div>

          <div className="my-6 text-center">
            <div className="text-5xl font-black text-accent-cyan">
              {ehiScore !== null && ehiScore !== undefined ? ehiScore.toFixed(1) : 'UNAVAIL'}
            </div>
            <div className="text-xs text-ice-muted mt-2">
              Trend: <strong className="text-ice-primary">{health?.trend}</strong> ({(health?.delta_ehi || 0) >= 0 ? '+' : ''}
              {health?.delta_ehi?.toFixed(2) || '0.00'})
            </div>
          </div>

          <div className="flex flex-col gap-1.5 pt-3 border-t border-border-hairline/60 text-xs">
            <div className="flex justify-between">
              <span className="text-ice-muted">Sensor Confidence:</span>
              <span className="text-accent-cyan font-bold">{((health?.confidence || 0) * 100).toFixed(0)}%</span>
            </div>
            <div className="flex justify-between">
              <span className="text-ice-muted">Uncertainty Margin:</span>
              <span className="text-ice-primary">±{health?.uncertainty_margin?.toFixed(1) || '0.0'} EHI</span>
            </div>
          </div>
          {health?.note && (
            <div className="mt-3 p-2.5 bg-amber-950/30 border border-amber-500/40 rounded text-[11px] text-amber-200">
              {health.note}
            </div>
          )}
        </div>

        {/* Mathematical Factor Penalty Contributions */}
        <div className="lg:col-span-2 bg-space-surface border border-border-hairline rounded-xl p-5 flex flex-col justify-between gap-4">
          <div className="flex items-center justify-between border-b border-border-hairline/60 pb-2">
            <span className="text-xs font-bold text-ice-primary uppercase">
              Mathematical EHI Factor Breakdown (EHI = 100 − Σ Penalties)
            </span>
            <span className="text-[11px] text-ice-muted">Evidence-Weighted Formula</span>
          </div>

          {factors.length === 0 ? (
            <div className="py-8 text-center text-xs text-ice-muted">
              Insufficient propulsion inputs on this flight to compute physical EHI breakdown.
            </div>
          ) : (
            <div className="flex flex-col gap-3">
              {factors.map((f) => (
                <div key={f.factor} className="p-3 bg-space-dark/70 rounded-lg border border-border-hairline flex flex-col gap-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-bold text-ice-primary">{f.factor}</span>
                    <span className={f.penalty_points > 0 ? 'text-amber-300 font-bold' : 'text-emerald-400 font-bold'}>
                      −{f.penalty_points.toFixed(2)} pts
                    </span>
                  </div>
                  <div className="w-full bg-space-elevated h-1.5 rounded-full overflow-hidden">
                    <div
                      className={`h-full ${f.penalty_points > 15 ? 'bg-status-critical' : f.penalty_points > 0 ? 'bg-status-caution' : 'bg-status-nominal'}`}
                      style={{ width: `${Math.min(100, Math.max(2, f.penalty_points * 2))}%` }}
                    />
                  </div>
                  <div className="text-[10px] text-ice-muted">{f.weight_description}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Live Health History Chart & Parameter Deviations */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-space-surface border border-border-hairline rounded-xl p-4 flex flex-col gap-3">
          <div className="text-xs font-bold text-ice-primary uppercase border-b border-border-hairline/60 pb-2">
            Flight Health Event Progression (0–100 EHI)
          </div>
          <div className="h-40 bg-space-dark/80 rounded-lg border border-border-hairline p-2 flex items-center justify-center">
            {ehiHistory.length < 2 ? (
              <span className="text-xs text-ice-muted">Stream flight frames to plot health progression curve.</span>
            ) : (
              <svg viewBox="0 0 680 130" className="w-full h-full">
                <line x1="0" y1="35" x2="680" y2="35" stroke="#1E3050" strokeDasharray="3 3" />
                <line x1="0" y1="75" x2="680" y2="75" stroke="#F59E0B" strokeDasharray="4 4" strokeOpacity="0.4" />
                <polyline fill="none" stroke="#00D2FF" strokeWidth="2.5" points={ehiPoints} />
              </svg>
            )}
          </div>
        </div>

        <div className="bg-space-surface border border-border-hairline rounded-xl p-4 flex flex-col gap-3">
          <div className="text-xs font-bold text-ice-primary uppercase border-b border-border-hairline/60 pb-2">
            Parameter-Level Normalized Deviations (Digital Twin Z-Scores)
          </div>
          <div className="flex flex-col gap-2 max-h-44 overflow-y-auto">
            {contributors.length === 0 ? (
              <div className="text-xs text-ice-muted py-4 text-center">No parameter deviations calculated.</div>
            ) : (
              contributors.map((cp) => (
                <div key={cp.parameter} className="p-2 bg-space-dark rounded border border-border-hairline flex items-center justify-between text-xs">
                  <span className="text-ice-primary">{cp.parameter}</span>
                  <div className="flex gap-3">
                    <span className="text-ice-muted">Δ {cp.residual?.toFixed(2) ?? '—'}</span>
                    <span className={`font-bold ${Math.abs(cp.z_score ?? 0) >= 2.5 ? 'text-amber-300' : 'text-emerald-400'}`}>
                      {cp.z_score !== null && cp.z_score !== undefined ? `${cp.z_score.toFixed(2)}σ` : '—'}
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
