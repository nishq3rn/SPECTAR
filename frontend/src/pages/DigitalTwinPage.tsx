/**
 * Module 3 — Physics-Informed Digital Twin Synchronizer (Phase 7 MVEM)
 * Connects the EngineSchematic SVG and Measured-vs-Modelled residual tables strictly
 * to the centralized FlightStreamOrchestrator digital twin outputs.
 * Explicitly displays Model Validity, Confidence, Residual MAE/RMSE/Bias, and Unavailable channels.
 */

import React, { useState } from 'react';
import { useFlightContext } from '../context/FlightContext';
import { EngineSchematic } from '../components/digital_twin/EngineSchematic';

export const DigitalTwinPage: React.FC = () => {
  const { flightState } = useFlightContext();
  const [selectedSubsystem, setSelectedSubsystem] = useState<string | null>(null);

  if (!flightState) {
    return <div className="p-8 font-mono text-xs text-ice-muted">Load a flight to initialize Digital Twin synchronization.</div>;
  }

  const ch = flightState.live_channels || {};
  const twin = flightState.digital_twin;
  const diag = flightState.fault_diagnosis;
  const health = flightState.engine_health;

  const cylTemps = [
    ch.cht_1_c?.value ?? ch.cylinder_head_temperature_c?.value ?? null,
    ch.cht_2_c?.value ?? ch.cylinder_head_temperature_c?.value ?? null,
    ch.cht_3_c?.value ?? ch.cylinder_head_temperature_c?.value ?? null,
    ch.cht_4_c?.value ?? ch.cylinder_head_temperature_c?.value ?? null,
  ];

  const chtBounds = ch.cylinder_head_temperature_c?.bounds;

  return (
    <div className="flex flex-col gap-5 select-none font-mono">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 bg-space-surface/90 border border-border-hairline p-4 rounded-xl">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-lg sm:text-xl font-bold text-ice-primary tracking-wide">
              PHYSICS DIGITAL TWIN SYNCHRONIZER (MVEM)
            </h1>
            <span className="px-2.5 py-0.5 rounded text-[11px] bg-accent-electric/20 text-accent-cyan border border-accent-electric/40">
              {twin?.model_validity || 'UNINITIALIZED'}
            </span>
          </div>
          <p className="text-xs text-ice-muted mt-1">{twin?.validity_reason}</p>
        </div>

        <div className="flex items-center gap-4 text-xs">
          <div className="text-right">
            <div className="text-ice-muted text-[10px]">MODEL CONFIDENCE</div>
            <div className="text-accent-cyan font-bold">{((twin?.model_confidence || 0) * 100).toFixed(0)}%</div>
          </div>
          <div className="text-right">
            <div className="text-ice-muted text-[10px]">NORM MAE / RMSE</div>
            <div className="text-ice-primary font-bold">
              {twin?.validation_metrics?.normalized_z_mae !== null && twin?.validation_metrics?.normalized_z_mae !== undefined
                ? `${twin.validation_metrics.normalized_z_mae}σ / ${twin.validation_metrics.normalized_z_rmse}σ`
                : 'N/A'}
            </div>
          </div>
        </div>
      </div>

      {/* Physical Observables & MVEM Thermodynamic KPIs */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 text-xs">
        <div className="bg-space-surface border border-border-hairline p-3 rounded-lg">
          <span className="text-[10px] text-ice-muted block">OPERATING STATE</span>
          <span className="text-sm font-bold text-accent-cyan">{twin?.operating_state || 'UNKNOWN'}</span>
        </div>
        <div className="bg-space-surface border border-border-hairline p-3 rounded-lg">
          <span className="text-[10px] text-ice-muted block">THROTTLE INPUT</span>
          <span className="text-sm font-bold text-ice-primary">
            {twin?.estimated_throttle_pct !== null && twin?.estimated_throttle_pct !== undefined
              ? `${twin.estimated_throttle_pct}%`
              : 'UNAVAIL'}
          </span>
          <span className="text-[9px] text-ice-muted block">{twin?.throttle_source}</span>
        </div>
        <div className="bg-space-surface border border-border-hairline p-3 rounded-lg">
          <span className="text-[10px] text-ice-muted block">VOLUMETRIC EFF (η_v)</span>
          <span className="text-sm font-bold text-ice-primary">
            {twin?.volumetric_efficiency !== null && twin?.volumetric_efficiency !== undefined
              ? `${(twin.volumetric_efficiency * 100).toFixed(1)}%`
              : 'UNAVAILABLE'}
          </span>
        </div>
        <div className="bg-space-surface border border-border-hairline p-3 rounded-lg">
          <span className="text-[10px] text-ice-muted block">AIR MASS FLOW (ṁ_air)</span>
          <span className="text-sm font-bold text-ice-primary">
            {twin?.air_mass_flow_kg_s !== null && twin?.air_mass_flow_kg_s !== undefined
              ? `${twin.air_mass_flow_kg_s.toFixed(4)} kg/s`
              : 'UNAVAILABLE'}
          </span>
        </div>
        <div className="bg-space-surface border border-border-hairline p-3 rounded-lg">
          <span className="text-[10px] text-ice-muted block">DERIVED EHI</span>
          <span className="text-sm font-bold text-emerald-400">
            {health?.ehi !== null && health?.ehi !== undefined ? `${health.ehi.toFixed(1)} / 100` : 'INSUFFICIENT'}
          </span>
        </div>
      </div>

      {/* Connected Interactive Engine Topology Schematic */}
      <EngineSchematic
        engineLabel={`${flightState.flight_meta?.engine_or_aircraft || 'Piston Powerplant'} — Live Synchronized Topology`}
        cylinderTemperatures={cylTemps}
        manifoldPressureBar={ch.manifold_pressure_bar?.value ?? null}
        oilPressureBar={ch.oil_pressure_bar?.value ?? null}
        coolantTempC={ch.coolant_temperature_c?.value ?? null}
        fuelFlowLph={ch.fuel_flow_lph?.value ?? null}
        warnChtC={chtBounds?.warn_high ?? 180}
        critChtC={chtBounds?.crit_high ?? 215}
        activeFaultCodes={(diag?.active_faults || []).map((f) => f.fault_code)}
        pistonPhase={flightState.current_index}
        selectedSubsystem={selectedSubsystem}
        onSelectSubsystem={setSelectedSubsystem}
      />

      {/* Measured vs Modelled Comparisons & Validation Table */}
      <div className="bg-space-surface border border-border-hairline rounded-xl p-5 flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between border-b border-border-hairline/60 pb-2">
          <div>
            <h2 className="text-sm font-bold text-ice-primary uppercase">
              Measured vs Physics Modelled State Vectors (Residual = Measured - Modelled)
            </h2>
            <p className="text-[11px] text-ice-muted mt-0.5">
              Never substitutes missing sensors: unmeasured physical channels remain explicitly UNAVAILABLE.
            </p>
          </div>
          <span className="text-xs text-ice-muted">Samples Validated: {twin?.validation_metrics?.sample_count ?? 0}</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-border-hairline text-ice-muted text-[10px] uppercase">
                <th className="py-2.5 px-2">Channel</th>
                <th className="py-2.5 px-2">Measured</th>
                <th className="py-2.5 px-2">Modelled</th>
                <th className="py-2.5 px-2">Residual</th>
                <th className="py-2.5 px-2">% Dev</th>
                <th className="py-2.5 px-2">Z-Score</th>
                <th className="py-2.5 px-2">Running MAE / RMSE / Bias</th>
                <th className="py-2.5 px-2">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-hairline/40">
              {(twin?.comparisons || []).map((row) => {
                const absZ = Math.abs(row.z_score ?? 0);
                const badge =
                  row.status === 'SIGNIFICANT_DEVIATION'
                    ? 'bg-rose-950/60 text-rose-300 border-rose-500/40'
                    : row.status === 'ADVISORY_DRIFT'
                    ? 'bg-amber-950/60 text-amber-300 border-amber-500/40'
                    : row.status === 'NOMINAL'
                    ? 'bg-emerald-950/40 text-emerald-400 border-emerald-500/30'
                    : 'bg-slate-900 text-slate-400 border-slate-700';

                return (
                  <tr key={row.channel} className="hover:bg-space-elevated/40">
                    <td className="py-2.5 px-2 font-semibold text-ice-primary">{row.label}</td>
                    <td className="py-2.5 px-2 font-bold text-accent-cyan">
                      {row.measured !== null ? `${row.measured.toFixed(2)} ${row.unit}` : 'UNAVAILABLE'}
                    </td>
                    <td className="py-2.5 px-2 text-ice-secondary">
                      {row.modelled !== null ? `${row.modelled.toFixed(2)} ${row.unit}` : '—'}
                    </td>
                    <td className="py-2.5 px-2 font-bold text-amber-300">
                      {row.residual !== null ? `${row.residual > 0 ? '+' : ''}${row.residual.toFixed(2)}` : '—'}
                    </td>
                    <td className="py-2.5 px-2 text-ice-muted">
                      {row.pct_deviation !== null ? `${row.pct_deviation > 0 ? '+' : ''}${row.pct_deviation.toFixed(1)}%` : '—'}
                    </td>
                    <td className={`py-2.5 px-2 font-bold ${absZ >= 3 ? 'text-rose-400' : 'text-ice-primary'}`}>
                      {row.z_score !== null ? `${row.z_score.toFixed(2)}σ` : '—'}
                    </td>
                    <td className="py-2.5 px-2 text-[10px] text-ice-muted">
                      {row.mae !== null ? `${row.mae.toFixed(2)} / ${row.rmse?.toFixed(2)} / ${row.bias?.toFixed(2)}` : '—'}
                    </td>
                    <td className="py-2.5 px-2">
                      <span className={`px-2 py-0.5 rounded text-[10px] border ${badge}`}>{row.status}</span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
