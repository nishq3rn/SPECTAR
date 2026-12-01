/**
 * Module 10 — System Technical Configuration & TCDS Controls
 * Separates Manufacturer Certified Limits (EASA TCDS E.200) vs Experimental / Reference bounds.
 * Updates propagate directly to backend StreamOrchestrator, ResidualEngine & Fault Diagnosis,
 * with every change recorded in persistent SQLite configuration history.
 */

import React, { useCallback, useEffect, useState } from 'react';
import { apiService } from '../services/api';
import { useFlightContext } from '../context/FlightContext';
import { RuntimeConfigurationResponse } from '../types/api';

export const SettingsPage: React.FC = () => {
  const { refreshState } = useFlightContext();
  const [cfgRes, setCfgRes] = useState<RuntimeConfigurationResponse | null>(null);
  const [mlEnabled, setMlEnabled] = useState(true);
  const [anomalyModelId, setAnomalyModelId] = useState('SPECTAR_ANOMALY_ISOLATION_FOREST_V1.0');
  const [strideSteps, setStrideSteps] = useState(3);
  const [persistSteps, setPersistSteps] = useState(3);
  const [chtWarnAE330, setChtWarnAE330] = useState(180);
  const [chtWarnGA, setChtWarnGA] = useState(215);
  const [saving, setSaving] = useState(false);
  const [saveBanner, setSaveBanner] = useState<string | null>(null);

  const loadConfig = useCallback(async () => {
    const res = await apiService.getRuntimeConfiguration();
    setCfgRes(res);
    const c = res.configuration;
    setMlEnabled(Boolean(c.models?.enable_ml_inference));
    setAnomalyModelId(c.models?.anomaly_model_id || 'SPECTAR_ANOMALY_ISOLATION_FOREST_V1.0');
    setStrideSteps(c.sampling?.ml_inference_stride_steps ?? 3);
    setPersistSteps(c.sampling?.persistence_window_steps ?? 3);
    setChtWarnAE330(c.thresholds?.cylinder_head_temperature_c?.AE330?.warn_high ?? 180);
    setChtWarnGA(c.thresholds?.cylinder_head_temperature_c?.GA_PISTON?.warn_high ?? 215);
  }, []);

  useEffect(() => {
    loadConfig();
  }, [loadConfig]);

  const handleSave = async () => {
    try {
      setSaving(true);
      const updated = await apiService.updateRuntimeConfiguration(
        {
          sampling: {
            ml_inference_stride_steps: strideSteps,
            persistence_window_steps: persistSteps,
          },
          models: {
            enable_ml_inference: mlEnabled,
            anomaly_model_id: anomalyModelId,
          },
          thresholds: {
            cylinder_head_temperature_c: {
              AE330: { warn_high: chtWarnAE330 },
              GA_PISTON: { warn_high: chtWarnGA },
            },
          },
        },
        `Updated ML=${mlEnabled}, Stride=${strideSteps}, AE330 CHT warn=${chtWarnAE330}°C, GA CHT warn=${chtWarnGA}°C`
      );
      setCfgRes(updated);
      await refreshState();
      setSaveBanner('✓ Saved to configuration store & propagated to live telemetry evaluator');
      setTimeout(() => setSaveBanner(null), 3500);
    } finally {
      setSaving(false);
    }
  };

  const specs = cfgRes?.configuration.manufacturer_specs || [];
  const history = cfgRes?.history || [];

  return (
    <div className="flex flex-col gap-5 select-none font-mono">
      <div className="flex flex-wrap items-center justify-between gap-4 bg-space-surface/90 border border-border-hairline p-4 rounded-xl">
        <div>
          <h1 className="text-lg sm:text-xl font-bold text-ice-primary tracking-wide">
            SYSTEM SETTINGS, TCDS SPECIFICATIONS & THRESHOLD CONTROLS
          </h1>
          <p className="text-xs text-ice-muted mt-0.5">
            Manufacturer-certified specs strictly separated from project-defined experimental thresholds
          </p>
        </div>
        {saveBanner && (
          <span className="px-3 py-1 rounded-lg bg-emerald-950/60 text-emerald-300 border border-emerald-500/40 text-xs font-bold">
            {saveBanner}
          </span>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Certified Specs Table */}
        <div className="lg:col-span-2 bg-space-surface border border-border-hairline rounded-xl p-5 flex flex-col gap-3">
          <div className="text-xs font-bold text-ice-primary uppercase border-b border-border-hairline/60 pb-2">
            Engine Reference Limits & Provenance Sources
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-border-hairline text-ice-muted text-[10px] uppercase">
                  <th className="py-2 px-2">Parameter</th>
                  <th className="py-2 px-2">Specification / Limit</th>
                  <th className="py-2 px-2">Classification</th>
                  <th className="py-2 px-2">Source Reference</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-hairline/40">
                {specs.map((sp) => (
                  <tr key={sp.parameter} className="hover:bg-space-elevated/40">
                    <td className="py-2.5 px-2 font-semibold text-ice-primary">{sp.parameter}</td>
                    <td className="py-2.5 px-2 text-accent-cyan font-bold">{sp.limit}</td>
                    <td className="py-2.5 px-2">
                      <span
                        className={`px-2 py-0.5 rounded text-[9px] font-bold border ${
                          sp.classification === 'MANUFACTURER_TCDS'
                            ? 'bg-emerald-950/50 text-emerald-300 border-emerald-500/40'
                            : sp.classification === 'PROJECT_EXPERIMENTAL_DERIVED'
                            ? 'bg-amber-950/50 text-amber-300 border-amber-500/40'
                            : 'bg-cyan-950/50 text-accent-cyan border-cyan-500/40'
                        }`}
                      >
                        {sp.classification}
                      </span>
                    </td>
                    <td className="py-2.5 px-2 text-ice-muted text-[11px]">{sp.source}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Dynamic Configuration Propagator Controls */}
        <div className="bg-space-surface border border-border-hairline rounded-xl p-5 flex flex-col justify-between gap-4 text-xs">
          <div className="flex flex-col gap-3.5">
            <div className="text-xs font-bold text-ice-primary uppercase border-b border-border-hairline/60 pb-2">
              Live Pipeline & Threshold Controls
            </div>

            <label className="flex items-center justify-between p-2.5 bg-space-dark rounded-lg border border-border-hairline cursor-pointer">
              <span>Enable Live ML Model Inference</span>
              <input type="checkbox" checked={mlEnabled} onChange={(e) => setMlEnabled(e.target.checked)} />
            </label>

            <div>
              <label className="text-[10px] text-ice-muted block mb-1">Anomaly Detection Model Selection</label>
              <select
                value={anomalyModelId}
                onChange={(e) => setAnomalyModelId(e.target.value)}
                className="w-full bg-space-dark border border-border-hairline rounded-lg p-2 text-ice-primary"
              >
                <option value="SPECTAR_ANOMALY_ISOLATION_FOREST_V1.0">Isolation Forest v1.0</option>
                <option value="SPECTAR_ANOMALY_AUTOENCODER_V1.0">Deep Autoencoder v1.0</option>
                <option value="SPECTAR_ANOMALY_STAT_BASELINE_V1.0">Statistical Z-Score Baseline</option>
              </select>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="text-[10px] text-ice-muted block mb-1">ML Stride (frames)</label>
                <input
                  type="number"
                  min={1}
                  max={25}
                  value={strideSteps}
                  onChange={(e) => setStrideSteps(Number(e.target.value))}
                  className="w-full bg-space-dark border border-border-hairline rounded-lg p-2 text-ice-primary"
                />
              </div>
              <div>
                <label className="text-[10px] text-ice-muted block mb-1">Fault Persistence (frames)</label>
                <input
                  type="number"
                  min={1}
                  max={10}
                  value={persistSteps}
                  onChange={(e) => setPersistSteps(Number(e.target.value))}
                  className="w-full bg-space-dark border border-border-hairline rounded-lg p-2 text-ice-primary"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="text-[10px] text-ice-muted block mb-1">AE330 CHT Warn (°C)</label>
                <input
                  type="number"
                  value={chtWarnAE330}
                  onChange={(e) => setChtWarnAE330(Number(e.target.value))}
                  className="w-full bg-space-dark border border-border-hairline rounded-lg p-2 text-ice-primary"
                />
              </div>
              <div>
                <label className="text-[10px] text-ice-muted block mb-1">GA Piston CHT Warn (°C)</label>
                <input
                  type="number"
                  value={chtWarnGA}
                  onChange={(e) => setChtWarnGA(Number(e.target.value))}
                  className="w-full bg-space-dark border border-border-hairline rounded-lg p-2 text-ice-primary"
                />
              </div>
            </div>
          </div>

          <button
            onClick={handleSave}
            disabled={saving}
            className="w-full py-2 rounded-lg bg-accent-electric hover:bg-accent-electric/80 text-white font-bold transition-all"
          >
            {saving ? 'Applying...' : 'Apply & Propagate Configuration'}
          </button>
        </div>
      </div>

      {/* Configuration Audit History */}
      <div className="bg-space-surface border border-border-hairline rounded-xl p-4">
        <div className="text-xs font-bold text-ice-primary uppercase border-b border-border-hairline/60 pb-2 mb-2">
          Configuration Change Audit Log ({history.length})
        </div>
        {history.length === 0 ? (
          <div className="text-xs text-ice-muted py-3">Default TCDS configuration active; zero manual overrides logged yet.</div>
        ) : (
          <div className="flex flex-col gap-1.5 text-[11px]">
            {history.slice(0, 8).map((h) => (
              <div key={h.id} className="p-2 bg-space-dark rounded border border-border-hairline flex justify-between">
                <span className="text-ice-primary">[{h.section}] {h.summary}</span>
                <span className="text-ice-muted">{new Date(h.timestamp * 1000).toLocaleString()}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
