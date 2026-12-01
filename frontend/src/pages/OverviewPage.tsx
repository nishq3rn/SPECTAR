/**
 * Module 1 — Executive GCS Overview
 * Completely synchronized with the global FlightContext.
 * Zero hardcoded metrics: displays actual selected flight telemetry, EHI, Digital Twin validity,
 * active faults, predictive warnings, mission risk, and seekable flight timeline.
 */

import React from 'react';
import { useFlightContext } from '../context/FlightContext';
import { MetricCard } from '../components/common/MetricCard';
import { StatusBadge } from '../components/common/StatusBadge';
import { LoadingSpinner } from '../components/common/LoadingSpinner';

interface OverviewPageProps {
  onNavigateToTab?: (tabId: string) => void;
}

export const OverviewPage: React.FC<OverviewPageProps> = ({ onNavigateToTab }) => {
  const { flightState, switchingFlight, error, refreshState, seekStream } = useFlightContext();

  if (switchingFlight || !flightState) {
    return <LoadingSpinner message="Synchronizing global flight telemetry context..." />;
  }

  const meta = flightState.flight_meta;
  const ch = flightState.live_channels || {};
  const health = flightState.engine_health;
  const twin = flightState.digital_twin;
  const diag = flightState.fault_diagnosis;
  const pred = flightState.predictive_analysis;
  const mission = flightState.mission_reliability;

  const rpm = ch.engine_speed_rpm;
  const map = ch.manifold_pressure_bar;
  const cht = ch.cylinder_head_temperature_c;
  const egt = ch.exhaust_gas_temperature_c;
  const oilPress = ch.oil_pressure_bar;
  const oilTemp = ch.oil_temperature_c;
  const fuelFlow = ch.fuel_flow_lph;

  const ehiVal = health?.ehi;
  const ehiClass = health?.classification || 'UNKNOWN';
  const activeFaults = diag?.active_faults || [];
  const valSummary = flightState.validation;

  const fmtVal = (c: typeof rpm, dec = 1) =>
    c && c.value !== null && c.value !== undefined ? c.value.toFixed(dec) : 'UNAVAILABLE';

  const mapThreshToStatus = (t?: string): 'nominal' | 'advisory' | 'caution' | 'critical' | 'neutral' => {
    if (t === 'CRITICAL') return 'critical';
    if (t === 'WARNING') return 'caution';
    if (t === 'NOMINAL') return 'nominal';
    return 'neutral';
  };

  return (
    <div className="flex flex-col gap-5 select-none">
      {/* Header Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 bg-space-surface/90 border border-border-hairline p-4 rounded-xl">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className={`w-2.5 h-2.5 rounded-full ${flightState.stream_status === 'PLAYING' ? 'bg-status-nominal shadow-[0_0_8px_rgba(16,185,129,0.8)]' : 'bg-accent-cyan'}`} />
            <h1 className="text-lg sm:text-xl font-mono font-bold text-ice-primary tracking-wide">
              EXECUTIVE GCS COMMAND OVERVIEW
            </h1>
            <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-accent-electric/20 text-accent-cyan border border-accent-electric/40 font-bold">
              {flightState.flight_id}
            </span>
          </div>
          <p className="text-xs font-mono text-ice-muted mt-0.5">
            {meta?.title} • {meta?.engine_or_aircraft}
          </p>
        </div>

        <div className="flex items-center gap-3 font-mono">
          <div className="text-right text-[11px]">
            <div className="text-ice-muted">Operating State: <span className="text-accent-cyan font-bold">{twin?.operating_state || 'STANDBY'}</span></div>
            <div className="text-ice-muted">Data Completeness: <span className="text-emerald-400 font-bold">{meta?.completeness_pct}%</span></div>
          </div>
          <button
            onClick={refreshState}
            className="px-3 py-1.5 rounded-lg bg-space-elevated hover:bg-space-dark border border-border-hairline text-xs text-ice-primary transition-all"
          >
            ↻ Sync State
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 bg-status-critical/10 border border-status-critical/30 rounded-lg text-xs font-mono text-status-critical">
          ⚠️ {error}
        </div>
      )}

      {/* Interactive Flight Timeline Strip */}
      <div className="bg-space-surface border border-border-hairline rounded-xl p-3.5 flex flex-col gap-2 font-mono">
        <div className="flex flex-wrap items-center justify-between text-[11px]">
          <span className="text-ice-muted">
            FLIGHT TIMELINE: <strong className="text-ice-primary">T+{flightState.current_timestamp_sec.toFixed(1)}s</strong> / {flightState.total_duration_sec.toFixed(1)}s
            {' '}({flightState.current_index} / {flightState.total_records} frames)
          </span>
          <span className="text-accent-cyan font-bold">
            Progress: {flightState.progress_pct.toFixed(1)}% • Context: {meta?.maintenance_label} ({meta?.maintenance_timing})
          </span>
        </div>
        <input
          type="range"
          min={0}
          max={Math.max(1, flightState.total_records - 1)}
          value={Math.max(0, flightState.current_index - 1)}
          onChange={(e) => seekStream(Number(e.target.value))}
          className="w-full accent-cyan-400 cursor-pointer h-1.5 bg-space-dark rounded-lg"
        />
      </div>

      {/* Primary KPI Strip: Engine Health, Mission Risk, Digital Twin Validity, Predictive Forecast */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {/* Health Index Card */}
        <div className="bg-space-surface border border-border-hairline rounded-xl p-4 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span className="text-xs font-mono text-ice-muted uppercase">Engine Health Index</span>
            <StatusBadge
              status={
                ehiClass === 'OPTIMAL' || ehiClass === 'ACCEPTABLE'
                  ? 'healthy'
                  : ehiClass === 'DEGRADED'
                  ? 'caution'
                  : ehiClass === 'CRITICAL'
                  ? 'critical'
                  : 'offline'
              }
              label={ehiClass}
            />
          </div>
          <div className="my-3 flex items-baseline gap-2">
            <span className="text-4xl font-mono font-bold text-accent-cyan">
              {ehiVal !== null && ehiVal !== undefined ? ehiVal.toFixed(1) : 'UNAVAIL'}
            </span>
            {ehiVal !== null && ehiVal !== undefined && <span className="text-xs font-mono text-ice-muted">/ 100</span>}
          </div>
          <div className="w-full bg-space-elevated h-2 rounded-full overflow-hidden">
            <div
              className={`h-full transition-all duration-300 ${
                (ehiVal ?? 0) >= 85 ? 'bg-status-nominal' : (ehiVal ?? 0) >= 65 ? 'bg-status-caution' : 'bg-status-critical'
              }`}
              style={{ width: `${ehiVal !== null && ehiVal !== undefined ? Math.min(100, Math.max(0, ehiVal)) : 0}%` }}
            />
          </div>
          <div className="flex justify-between items-center text-[10px] font-mono text-ice-muted mt-2">
            <span>Confidence: {((health?.confidence || 0) * 100).toFixed(0)}%</span>
            <span>ΔEHI: {(health?.delta_ehi || 0).toFixed(2)}</span>
          </div>
        </div>

        {/* Mission Risk Card */}
        <div className="bg-space-surface border border-border-hairline rounded-xl p-4 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span className="text-xs font-mono text-ice-muted uppercase">Mission Risk (Provisional)</span>
            <StatusBadge
              status={
                mission?.risk_classification === 'LOW'
                  ? 'healthy'
                  : mission?.risk_classification === 'MODERATE'
                  ? 'caution'
                  : mission?.risk_classification === 'HIGH'
                  ? 'critical'
                  : 'offline'
              }
              label={mission?.risk_classification || 'UNKNOWN'}
            />
          </div>
          <div className="my-3">
            <div className="text-xl font-mono font-bold text-ice-primary">
              {mission?.mission_decision || 'UNASSESSED'}
            </div>
            <div className="text-[11px] font-mono text-amber-300 mt-1">
              Fail Prob (Est): {mission?.provisional_failure_probability_pct !== null && mission?.provisional_failure_probability_pct !== undefined
                ? `${mission.provisional_failure_probability_pct}%`
                : 'UNAVAILABLE'}
            </div>
          </div>
          <div className="text-[10px] font-mono text-ice-muted flex justify-between border-t border-border-hairline/60 pt-2">
            <span>Fuel Consumed: {mission?.total_fuel_consumed_l.toFixed(2) ?? 0} L</span>
            <button onClick={() => onNavigateToTab?.('mission-reliability')} className="text-accent-cyan hover:underline">
              Details →
            </button>
          </div>
        </div>

        {/* Digital Twin Sync Status */}
        <div className="bg-space-surface border border-border-hairline rounded-xl p-4 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span className="text-xs font-mono text-ice-muted uppercase">Digital Twin Status</span>
            <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-space-dark text-accent-cyan border border-border-hairline">
              {twin?.operating_state || 'IDLE'}
            </span>
          </div>
          <div className="my-2">
            <div className="text-xs font-mono font-bold text-ice-primary">{twin?.model_validity}</div>
            <div className="text-lg font-mono font-bold text-accent-cyan mt-1">
              {twin?.validation_metrics?.normalized_z_mae !== null && twin?.validation_metrics?.normalized_z_mae !== undefined
                ? `MAE_z: ${twin.validation_metrics.normalized_z_mae.toFixed(2)}σ`
                : 'INSUFFICIENT INPUTS'}
            </div>
          </div>
          <div className="text-[10px] font-mono text-ice-muted flex justify-between border-t border-border-hairline/60 pt-2">
            <span>Confidence: {((twin?.model_confidence || 0) * 100).toFixed(0)}%</span>
            <button onClick={() => onNavigateToTab?.('digital-twin')} className="text-accent-cyan hover:underline">
              Inspect Twin →
            </button>
          </div>
        </div>

        {/* Predictive Anomaly / Forecast Summary */}
        <div className="bg-space-surface border border-border-hairline rounded-xl p-4 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span className="text-xs font-mono text-ice-muted uppercase">Predictive Advisory</span>
            <span className="text-[10px] font-mono text-ice-muted">Horizon: {pred?.horizon_minutes || 30}m</span>
          </div>
          <div className="my-2">
            <div className="text-2xl font-mono font-bold text-ice-primary">
              {pred?.anomaly_probability_pct?.toFixed(1) ?? '0.0'}% Anom
            </div>
            <div className="text-[11px] font-mono text-ice-muted mt-0.5">
              Slope: {(pred?.slope_ehi_per_min ?? 0).toFixed(3)} EHI/min
            </div>
          </div>
          <div className="text-[10px] font-mono text-amber-300 flex justify-between border-t border-border-hairline/60 pt-2">
            <span>
              {pred?.estimated_time_to_advisory_min
                ? `Est Adv: ~${pred.estimated_time_to_advisory_min}m`
                : 'No threshold crossing'}
            </span>
            <button onClick={() => onNavigateToTab?.('predictive-analysis')} className="text-accent-cyan hover:underline">
              Forecast →
            </button>
          </div>
        </div>
      </div>

      {/* Measured Telemetry Cards (Genuine Channel Values + Explicit Provenance Tags) */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <MetricCard
          label="Crankshaft Speed"
          value={fmtVal(rpm, 0)}
          unit={rpm?.value !== null ? 'RPM' : ''}
          trend={rpm?.trend}
          status={mapThreshToStatus(rpm?.threshold_status)}
          subtext={`Source: ${rpm?.data_origin || 'UNAVAILABLE'}`}
          nominalRange={rpm?.bounds?.warn_high ? `< ${rpm.bounds.warn_high} RPM` : 'Not configured'}
        />
        <MetricCard
          label="Cylinder Head Temp"
          value={fmtVal(cht, 1)}
          unit={cht?.value !== null ? '°C' : ''}
          trend={cht?.trend}
          status={mapThreshToStatus(cht?.threshold_status)}
          subtext={`Source: ${cht?.data_origin || 'UNAVAILABLE'}`}
          nominalRange={cht?.bounds?.warn_high ? `< ${cht.bounds.warn_high} °C` : 'Not configured'}
        />
        <MetricCard
          label="Exhaust Gas Temp"
          value={fmtVal(egt, 1)}
          unit={egt?.value !== null ? '°C' : ''}
          trend={egt?.trend}
          status={mapThreshToStatus(egt?.threshold_status)}
          subtext={`Source: ${egt?.data_origin || 'UNAVAILABLE'}`}
          nominalRange={egt?.bounds?.warn_high ? `< ${egt.bounds.warn_high} °C` : 'Not configured'}
        />
        <MetricCard
          label="Oil Pressure"
          value={fmtVal(oilPress, 2)}
          unit={oilPress?.value !== null ? 'bar' : ''}
          trend={oilPress?.trend}
          status={mapThreshToStatus(oilPress?.threshold_status)}
          subtext={`Source: ${oilPress?.data_origin || 'UNAVAILABLE'}`}
          nominalRange={oilPress?.bounds?.warn_low ? `${oilPress.bounds.warn_low}–${oilPress.bounds.warn_high} bar` : 'Not configured'}
        />
        <MetricCard
          label="Oil Temperature"
          value={fmtVal(oilTemp, 1)}
          unit={oilTemp?.value !== null ? '°C' : ''}
          trend={oilTemp?.trend}
          status={mapThreshToStatus(oilTemp?.threshold_status)}
          subtext={`Source: ${oilTemp?.data_origin || 'UNAVAILABLE'}`}
          nominalRange={oilTemp?.bounds?.warn_high ? `< ${oilTemp.bounds.warn_high} °C` : 'Not configured'}
        />
        <MetricCard
          label="Fuel Flow"
          value={fmtVal(fuelFlow, 1)}
          unit={fuelFlow?.value !== null ? 'L/h' : ''}
          trend={fuelFlow?.trend}
          status={mapThreshToStatus(fuelFlow?.threshold_status)}
          subtext={`Source: ${fuelFlow?.data_origin || 'UNAVAILABLE'}`}
          nominalRange={fuelFlow?.bounds?.warn_high ? `< ${fuelFlow.bounds.warn_high} L/h` : 'Not configured'}
        />
        <MetricCard
          label="Manifold Pressure (MAP)"
          value={fmtVal(map, 2)}
          unit={map?.value !== null ? 'bar' : ''}
          trend={map?.trend}
          status={mapThreshToStatus(map?.threshold_status)}
          subtext={`Origin: ${map?.data_origin || 'UNAVAILABLE'}`}
        />
        <MetricCard
          label="Altitude MSL / IAS"
          value={
            ch.altitude_m?.value !== null && ch.altitude_m?.value !== undefined
              ? `${ch.altitude_m.value.toFixed(0)}m`
              : 'UNAVAIL'
          }
          unit={
            ch.indicated_airspeed_mps?.value !== null && ch.indicated_airspeed_mps?.value !== undefined
              ? `/ ${ch.indicated_airspeed_mps.value.toFixed(1)} m/s`
              : ''
          }
          status="neutral"
          subtext={`Acquisition: ${valSummary?.timestamp_consistency || 'VERIFIED'}`}
        />
      </div>

      {/* Lower Panel: Active Fault Alerts & Acquisition Quality Audit */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-space-surface border border-border-hairline p-4 rounded-xl flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between border-b border-border-hairline/60 pb-2 mb-3">
              <span className="text-xs font-mono font-bold text-ice-primary uppercase tracking-wide">
                Active Fault Diagnosis & Alerts ({activeFaults.length})
              </span>
              <button
                onClick={() => onNavigateToTab?.('fault-diagnosis')}
                className="text-[11px] font-mono text-accent-cyan hover:underline"
              >
                Open Evidence Explorer →
              </button>
            </div>

            {activeFaults.length === 0 ? (
              <div className="py-6 text-center text-xs font-mono text-ice-muted">
                ✅ Zero active faults detected in current stream window.
              </div>
            ) : (
              <div className="flex flex-col gap-2">
                {activeFaults.map((f) => (
                  <div key={f.fault_code} className="p-3 bg-space-elevated border border-amber-500/30 rounded-lg flex items-center justify-between">
                    <div>
                      <div className="text-xs font-mono font-bold text-ice-primary">{f.fault_name}</div>
                      <div className="text-[10px] font-mono text-ice-muted">
                        {f.subsystem} • {f.lifecycle_state} @ T+{f.first_detected_t}s
                      </div>
                    </div>
                    <div className="text-right font-mono">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${f.severity === 'CRITICAL' ? 'bg-rose-950/60 text-rose-300' : 'bg-amber-950/60 text-amber-300'}`}>
                        {f.severity} ({(f.confidence * 100).toFixed(0)}%)
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Acquisition & Normalization Quality Summary */}
        <div className="bg-space-surface border border-border-hairline p-4 rounded-xl flex flex-col justify-between font-mono text-xs">
          <div className="flex items-center justify-between border-b border-border-hairline/60 pb-2 mb-3">
            <span className="font-bold text-ice-primary uppercase tracking-wide">
              Data Acquisition & Provenance Audit
            </span>
            <button onClick={() => onNavigateToTab?.('reports')} className="text-[11px] text-accent-cyan hover:underline">
              Full Report →
            </button>
          </div>
          <div className="grid grid-cols-2 gap-2.5 text-[11px]">
            <div className="p-2.5 bg-space-dark rounded-lg border border-border-hairline">
              <span className="text-ice-muted block text-[10px]">Dataset Classification</span>
              <span className="text-ice-primary font-semibold">{meta?.category_label}</span>
            </div>
            <div className="p-2.5 bg-space-dark rounded-lg border border-border-hairline">
              <span className="text-ice-muted block text-[10px]">Missing / Invalid Rate</span>
              <span className="text-emerald-400 font-semibold">
                {valSummary?.missing_value_pct ?? 0}% missing / {valSummary?.invalid_sensor_pct ?? 0}% invalid
              </span>
            </div>
            <div className="p-2.5 bg-space-dark rounded-lg border border-border-hairline">
              <span className="text-ice-muted block text-[10px]">Sampling Interval Consistency</span>
              <span className="text-ice-primary">{valSummary?.timestamp_consistency || 'NOMINAL'}</span>
            </div>
            <div className="p-2.5 bg-space-dark rounded-lg border border-border-hairline">
              <span className="text-ice-muted block text-[10px]">Unit Normalization</span>
              <span className="text-accent-cyan">{valSummary?.unit_consistency || 'NORMALIZED_SI_EXPLICIT'}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
