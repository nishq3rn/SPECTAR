/**
 * Module 6 — Predictive Analysis & Prognostics (Phase 9)
 * Uses genuine backend ML anomaly/fault inference and empirical flight health trajectory regression.
 * Explicitly separates turbofan C-MAPSS limitations from aero-piston UAV trajectories.
 */

import React, { useState } from 'react';
import { useFlightContext } from '../context/FlightContext';
import { apiService } from '../services/api';

export const PredictiveAnalysisPage: React.FC = () => {
  const { flightState, refreshState } = useFlightContext();
  const [updatingHorizon, setUpdatingHorizon] = useState(false);

  if (!flightState) {
    return <div className="p-8 font-mono text-xs text-ice-muted">Load a flight to view predictive degradation analysis.</div>;
  }

  const pred = flightState.predictive_analysis;
  const health = flightState.engine_health;
  const hist = pred?.historical_ehi_trace || [];
  const forecast = pred?.forecast_trajectory || [];
  const horizon = pred?.horizon_minutes || 30;
  const mlInf = pred?.ml_inference;

  const handleSetHorizon = async (mins: number) => {
    try {
      setUpdatingHorizon(true);
      await apiService.updateRuntimeConfiguration(
        { sampling: { predictive_horizon_minutes: mins } },
        `Updated predictive horizon to ${mins} minutes`
      );
      await refreshState();
    } finally {
      setUpdatingHorizon(false);
    }
  };

  // Build SVG coordinates: Past on x=[30..330], Forecast on x=[330..690]
  const mapY = (ehi: number) => 195 - (Math.min(100, Math.max(0, ehi)) / 100) * 165;

  const histPoints = hist
    .map((pt, idx) => {
      if (pt.ehi === null || pt.ehi === undefined) return null;
      const x = 30 + (idx / Math.max(1, hist.length - 1)) * 300;
      return `${x.toFixed(1)},${mapY(pt.ehi).toFixed(1)}`;
    })
    .filter(Boolean)
    .join(' ');

  const forecastPoints = forecast
    .map((pt, idx) => {
      const x = 330 + (idx / Math.max(1, forecast.length - 1)) * 360;
      return `${x.toFixed(1)},${mapY(pt.projected_ehi).toFixed(1)}`;
    })
    .join(' ');

  const upperPts = forecast
    .map((pt, idx) => `${(330 + (idx / Math.max(1, forecast.length - 1)) * 360).toFixed(1)},${mapY(pt.upper_1sigma).toFixed(1)}`)
    .join(' ');

  const lowerPtsReversed = [...forecast]
    .reverse()
    .map((pt, rIdx) => {
      const idx = forecast.length - 1 - rIdx;
      return `${(330 + (idx / Math.max(1, forecast.length - 1)) * 360).toFixed(1)},${mapY(pt.lower_1sigma).toFixed(1)}`;
    })
    .join(' ');

  const anomModel = mlInf?.anomaly_model;
  const faultCls = mlInf?.fault_classifier;

  return (
    <div className="flex flex-col gap-5 select-none font-mono">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 bg-space-surface/90 border border-border-hairline p-4 rounded-xl">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-lg sm:text-xl font-bold text-ice-primary tracking-wide">
              PREDICTIVE DEGRADATION & PROGNOSTIC INFERENCE
            </h1>
            <span className="px-2 py-0.5 rounded text-[11px] bg-accent-electric/20 text-accent-cyan border border-accent-electric/40">
              {flightState.flight_id}
            </span>
          </div>
          <p className="text-xs text-ice-muted mt-0.5">
            Prediction @ T+{pred?.prediction_timestamp_sec?.toFixed(1) ?? 0}s • Validated Anomaly Inference + Empirical EHI Regression
          </p>
        </div>

        <div className="flex items-center gap-2 text-xs">
          <span className="text-ice-muted">Horizon:</span>
          {[15, 30, 60, 120].map((m) => (
            <button
              key={m}
              disabled={updatingHorizon}
              onClick={() => handleSetHorizon(m)}
              className={`px-2.5 py-1 rounded-lg border transition-all ${
                horizon === m
                  ? 'bg-accent-electric text-white border-accent-cyan font-bold'
                  : 'bg-space-dark text-ice-muted border-border-hairline hover:text-ice-primary'
              }`}
            >
              {m}m
            </button>
          ))}
        </div>
      </div>

      {/* Main Empirical Trajectory + Uncertainty Cone */}
      <div className="bg-space-surface border border-border-hairline rounded-xl p-5 flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between border-b border-border-hairline/60 pb-2 text-xs">
          <div className="flex flex-wrap items-center gap-4">
            <span className="flex items-center gap-1.5">
              <span className="w-3 h-1 bg-sky-400 rounded" /> Recorded EHI History ({hist.length} samples)
            </span>
            <span className="flex items-center gap-1.5">
              <span className="w-3 h-1 bg-accent-cyan rounded" /> Empirical Projection (+{horizon}m)
            </span>
            <span className="flex items-center gap-1.5">
              <span className="w-3 h-3 bg-accent-cyan/20 border border-accent-cyan/40 rounded" /> ±1σ Cone
            </span>
          </div>
          <span className="text-amber-300">Advisory Threshold: EHI &lt; 70.0</span>
        </div>

        <div className="h-64 bg-space-dark/90 rounded-xl border border-border-hairline p-3 flex items-center justify-center">
          {hist.length < 2 || forecast.length === 0 ? (
            <div className="text-xs text-ice-muted text-center">
              {health?.ehi === null
                ? 'Predictive trajectory omitted: airframe lacks piston engine health history.'
                : 'Stream additional flight frames to compute empirical degradation slope and uncertainty bounds.'}
            </div>
          ) : (
            <svg viewBox="0 0 720 220" className="w-full h-full">
              {/* EHI 70 Advisory Line */}
              <line x1="20" y1={mapY(70)} x2="700" y2={mapY(70)} stroke="#F59E0B" strokeDasharray="5 4" strokeOpacity="0.6" />
              <text x="25" y={mapY(70) - 4} fill="#F59E0B" fontSize="9">EHI 70.0 ADVISORY</text>

              {/* EHI 55 Critical Line */}
              <line x1="20" y1={mapY(55)} x2="700" y2={mapY(55)} stroke="#EF4444" strokeDasharray="3 4" strokeOpacity="0.5" />

              {/* T=0 Divider */}
              <line x1="330" y1="15" x2="330" y2="205" stroke="#00D2FF" strokeWidth="1.5" strokeDasharray="4 2" />
              <text x="336" y="25" fill="#00D2FF" fontSize="10">T+{flightState.current_timestamp_sec.toFixed(0)}s (NOW)</text>

              {/* Uncertainty Cone */}
              <polygon fill="rgba(0, 210, 255, 0.14)" points={`${upperPts} ${lowerPtsReversed}`} />

              {/* Historical Solid Line */}
              <polyline fill="none" stroke="#38BDF8" strokeWidth="2.5" points={histPoints} />

              {/* Forecast Dashed Line */}
              <polyline fill="none" stroke="#00D2FF" strokeWidth="2.5" strokeDasharray="6 3" points={forecastPoints} />

              <circle cx="330" cy={mapY(health?.ehi ?? 90)} r="4.5" fill="#00D2FF" className="animate-pulse" />
            </svg>
          )}
        </div>

        {/* Metrics Summary */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          <div className="p-3 bg-space-dark rounded-lg border border-border-hairline">
            <span className="text-[10px] text-ice-muted block">DEGRADATION SLOPE</span>
            <span className={`text-xl font-bold ${(pred?.slope_ehi_per_min ?? 0) < -0.1 ? 'text-amber-300' : 'text-emerald-400'}`}>
              {(pred?.slope_ehi_per_min ?? 0).toFixed(3)} EHI / min
            </span>
            <span className="text-[10px] text-ice-muted block mt-1">
              End-of-Horizon (+{horizon}m): {forecast.length ? `${forecast[forecast.length - 1].projected_ehi} EHI` : 'N/A'}
            </span>
          </div>

          <div className="p-3 bg-space-dark rounded-lg border border-border-hairline">
            <span className="text-[10px] text-ice-muted block">ANOMALY PROBABILITY (ML)</span>
            <span className={`text-xl font-bold ${(pred?.anomaly_probability_pct ?? 0) > 65 ? 'text-rose-400' : 'text-accent-cyan'}`}>
              {pred?.anomaly_probability_pct?.toFixed(1) ?? '0.0'}%
            </span>
            <span className="text-[10px] text-ice-muted block mt-1">
              Model: {anomModel?.model_id || 'Residual Statistical Fallback'}
            </span>
          </div>

          <div className="p-3 bg-space-dark rounded-lg border border-border-hairline">
            <span className="text-[10px] text-ice-muted block">MAINTENANCE / ADVISORY WINDOW</span>
            <span className="text-xl font-bold text-ice-primary">
              {pred?.estimated_time_to_advisory_min ? `~${pred.estimated_time_to_advisory_min} min` : 'STABLE (No Breach)'}
            </span>
            <span className="text-[10px] text-ice-muted block mt-1">{pred?.rul_status}</span>
          </div>
        </div>
      </div>

      {/* ML Inference Metadata & Scientific Limitation Card */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 text-xs">
        <div className="bg-space-surface border border-border-hairline rounded-xl p-4 flex flex-col gap-2.5">
          <div className="font-bold text-ice-primary uppercase border-b border-border-hairline/60 pb-2">
            Active Model Validation & Feature Metadata
          </div>
          {anomModel ? (
            <div className="flex flex-col gap-2 text-[11px]">
              <div className="flex justify-between">
                <span className="text-ice-muted">Anomaly Model:</span>
                <span className="text-accent-cyan font-bold">{anomModel.model_id} (v{anomModel.model_version})</span>
              </div>
              <div className="flex justify-between">
                <span className="text-ice-muted">Input Quality / Domain:</span>
                <span className="text-emerald-400">{anomModel.input_quality_status} ({anomModel.dataset_domain})</span>
              </div>
              <div className="flex justify-between">
                <span className="text-ice-muted">Confidence Calibration:</span>
                <span className="text-ice-primary">{anomModel.confidence_status}</span>
              </div>
              <div className="p-2 bg-space-dark rounded border border-border-hairline text-ice-secondary">
                {anomModel.explanation}
              </div>
            </div>
          ) : (
            <div className="text-ice-muted py-4">
              {faultCls ? `Classifier: ${faultCls.model_id}` : 'Model inference awaiting valid piston feature frame or step trigger.'}
            </div>
          )}
        </div>

        <div className="bg-amber-950/15 border border-amber-500/35 rounded-xl p-4 flex flex-col justify-between gap-2 text-[11px]">
          <div>
            <div className="font-bold text-amber-300 uppercase mb-1">
              ⚠️ Scientific Domain Transferability Boundary (C-MAPSS RUL Notice)
            </div>
            <p className="text-ice-secondary leading-relaxed">{pred?.rul_scientific_note}</p>
          </div>
          <div className="text-ice-muted border-t border-amber-500/20 pt-2">
            Every displayed prediction includes model provenance, horizon, empirical ±1σ bounds, and explicit limitations.
          </div>
        </div>
      </div>
    </div>
  );
};
