/**
 * Module 9 — Reproducible 15-Section Engineering Reports & Debrief
 * Strictly generated from actual selected flight processed data, Twin MAE/RMSE,
 * EHI progression, fault diagnosis history, predictions, and mission risk.
 * Supports server-side PDF, CSV, Markdown, and JSON export + print styling.
 */

import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useFlightContext } from '../context/FlightContext';
import { apiService } from '../services/api';

export const ReportsPage: React.FC = () => {
  const { flightState } = useFlightContext();
  const [report, setReport] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const fetchSeqRef = useRef(0);

  const activeFlightId = flightState?.flight_id;
  const streamStatus = flightState?.stream_status;

  const fetchReport = useCallback(async () => {
    if (!activeFlightId) return;
    const seq = ++fetchSeqRef.current;
    try {
      setLoading(true);
      const data = await apiService.getFlightReport(activeFlightId);
      if (seq === fetchSeqRef.current) {
        setReport(data);
      }
    } catch {
      if (seq === fetchSeqRef.current) {
        setReport(null);
      }
    } finally {
      if (seq === fetchSeqRef.current) {
        setLoading(false);
      }
    }
  }, [activeFlightId]);

  useEffect(() => {
    fetchReport();
  }, [fetchReport]);

  useEffect(() => {
    if (streamStatus === 'PAUSED' || streamStatus === 'STOPPED' || streamStatus === 'COMPLETED') {
      fetchReport();
    }
  }, [fetchReport, streamStatus]);

  if (!activeFlightId || !report || report.error) {
    return (
      <div className="p-8 font-mono text-xs text-ice-muted">
        {loading ? 'Compiling reproducible flight engineering report...' : 'Select and step a flight to generate its reproducible engineering debrief.'}
      </div>
    );
  }

  const s1 = report['1_flight_identification'] || {};
  const s2 = report['2_dataset_provenance'] || {};
  const s3 = report['3_flight_duration'] || {};
  const s4 = report['4_engine_telemetry_summary'] || {};
  const s5 = report['5_sensor_statistics'] || {};
  const s6 = report['6_engine_health_index'] || {};
  const s7 = report['7_health_progression'] || {};
  const s8 = report['8_digital_twin_comparisons'] || {};
  const s9 = report['9_fault_diagnosis_events'] || [];
  const s10 = report['10_predictive_analysis'] || {};
  const s11 = report['11_mission_reliability_assessment'] || {};
  const s12 = report['12_critical_timestamps'] || [];
  const s13 = report['13_engineering_observations'] || [];
  const s14 = report['14_data_quality_limitations'] || {};
  const s15 = report['15_recommendations'] || [];

  return (
    <div className="flex flex-col gap-5 select-none font-mono print:text-black print:bg-white">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-4 bg-space-surface/90 border border-border-hairline p-4 rounded-xl print:hidden">
        <div>
          <h1 className="text-lg sm:text-xl font-bold text-ice-primary tracking-wide">
            FLIGHT ENGINEERING DEBRIEF & REPRODUCIBLE REPORT
          </h1>
          <p className="text-xs text-ice-muted mt-0.5">
            Compiled live from actual processed records for <strong className="text-accent-cyan">{activeFlightId}</strong> ({s3.frames_processed})
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <button
            onClick={() => fetchReport()}
            disabled={loading}
            className="px-3 py-1.5 rounded-lg bg-space-elevated hover:bg-space-dark border border-border-hairline text-accent-cyan"
          >
            ↻ {loading ? 'Refreshing...' : 'Refresh'}
          </button>
          <a
            href={apiService.getFlightReportExportUrl(activeFlightId, 'pdf')}
            className="px-3 py-1.5 rounded-lg bg-accent-electric hover:bg-accent-electric/80 text-white font-bold"
          >
            ↓ Export PDF
          </a>
          <a
            href={apiService.getFlightReportExportUrl(activeFlightId, 'csv')}
            className="px-3 py-1.5 rounded-lg bg-space-elevated hover:bg-space-dark border border-border-hairline text-ice-primary"
          >
            ↓ Export CSV
          </a>
          <a
            href={apiService.getFlightReportExportUrl(activeFlightId, 'markdown')}
            className="px-3 py-1.5 rounded-lg bg-space-elevated hover:bg-space-dark border border-border-hairline text-ice-primary"
          >
            ↓ Markdown
          </a>
          <a
            href={apiService.getFlightReportExportUrl(activeFlightId, 'json')}
            className="px-3 py-1.5 rounded-lg bg-space-elevated hover:bg-space-dark border border-border-hairline text-ice-primary"
          >
            ↓ JSON
          </a>
          <button
            onClick={() => window.print()}
            className="px-3 py-1.5 rounded-lg bg-space-dark border border-border-hairline text-accent-cyan"
          >
            ⎙ Print
          </button>
        </div>
      </div>

      {/* Reproducible 15-Section Report Body */}
      <div className="bg-space-surface border border-border-hairline rounded-2xl p-6 flex flex-col gap-5 text-xs print:border-none print:p-0">
        <div className="border-b border-border-hairline pb-3 flex flex-wrap justify-between gap-2">
          <div>
            <div className="text-[10px] text-accent-cyan uppercase font-bold">{s2.replay_mode_notice}</div>
            <div className="text-xl font-bold text-ice-primary mt-1">{s1.title}</div>
          </div>
          <div className="text-right text-[10px] text-ice-muted">
            <div>Generated UTC: {report.generated_at_utc}</div>
            <div>Status: {s2.validation_status}</div>
          </div>
        </div>

        {/* 1-4 Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
          <div className="p-3 bg-space-dark rounded-lg border border-border-hairline">
            <div className="text-[10px] text-accent-cyan font-bold">1. FLIGHT IDENTIFICATION</div>
            <div className="mt-1 text-ice-primary">{s1.flight_id} • {s1.aircraft_or_engine}</div>
            <div className="text-[10px] text-ice-muted">Date: {s1.flight_date}</div>
          </div>
          <div className="p-3 bg-space-dark rounded-lg border border-border-hairline">
            <div className="text-[10px] text-accent-cyan font-bold">2. DATASET PROVENANCE</div>
            <div className="mt-1 text-ice-primary">{s2.category}</div>
            <div className="text-[10px] text-ice-muted">Source: {s2.dataset_source}</div>
          </div>
          <div className="p-3 bg-space-dark rounded-lg border border-border-hairline">
            <div className="text-[10px] text-accent-cyan font-bold">3. FLIGHT DURATION</div>
            <div className="mt-1 text-ice-primary">{s3.processed_duration_sec}s / {s3.total_dataset_duration_sec}s</div>
            <div className="text-[10px] text-ice-muted">Frames: {s3.frames_processed}</div>
          </div>
          <div className="p-3 bg-space-dark rounded-lg border border-border-hairline">
            <div className="text-[10px] text-accent-cyan font-bold">4. TELEMETRY SUMMARY</div>
            <div className="mt-1 text-ice-primary">State: {s4.operating_state}</div>
            <div className="text-[10px] text-ice-muted">Channels: {s4.available_channel_count} Avail / {s4.unavailable_channel_count} Unavail</div>
          </div>
        </div>

        {/* 5. Sensor Statistics */}
        <div>
          <h2 className="text-xs font-bold text-accent-cyan uppercase mb-2">5. Recorded Sensor Statistics</h2>
          <div className="overflow-x-auto max-h-60 overflow-y-auto">
            <table className="w-full text-left text-[11px]">
              <thead>
                <tr className="border-b border-border-hairline text-ice-muted">
                  <th className="py-1.5 px-2">Channel</th>
                  <th className="py-1.5 px-2">Min</th>
                  <th className="py-1.5 px-2">Max</th>
                  <th className="py-1.5 px-2">Avg</th>
                  <th className="py-1.5 px-2">Origin / Validity</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-hairline/40">
                {Object.entries(s5).map(([k, st]: [string, any]) => (
                  <tr key={k}>
                    <td className="py-1.5 px-2 text-ice-primary">{st.display_name} ({st.unit})</td>
                    <td className="py-1.5 px-2">{st.min ?? '—'}</td>
                    <td className="py-1.5 px-2">{st.max ?? '—'}</td>
                    <td className="py-1.5 px-2">{st.avg ?? '—'}</td>
                    <td className="py-1.5 px-2 text-ice-muted">{st.origin} / {st.validity}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* 6 & 7 & 8 */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-3 bg-space-dark rounded-lg border border-border-hairline">
            <div className="text-[10px] text-accent-cyan font-bold">6. ENGINE HEALTH INDEX</div>
            <div className="text-2xl font-bold text-ice-primary mt-1">{s6.ehi ?? 'UNAVAIL'} ({s6.classification})</div>
            <div className="text-[10px] text-ice-muted mt-1">Confidence: {((s6.confidence || 0) * 100).toFixed(0)}% (±{s6.uncertainty_margin})</div>
          </div>
          <div className="p-3 bg-space-dark rounded-lg border border-border-hairline">
            <div className="text-[10px] text-accent-cyan font-bold">7. HEALTH PROGRESSION</div>
            <div className="text-ice-primary mt-1">Min: {s7.min_ehi ?? 'N/A'} | Max: {s7.max_ehi ?? 'N/A'} | Latest: {s7.latest_ehi ?? 'N/A'}</div>
            <div className="text-[10px] text-ice-muted mt-1">Evaluated points: {s7.samples_recorded}</div>
          </div>
          <div className="p-3 bg-space-dark rounded-lg border border-border-hairline">
            <div className="text-[10px] text-accent-cyan font-bold">8. DIGITAL TWIN VALIDATION</div>
            <div className="text-ice-primary mt-1">{s8.model_validity}</div>
            <div className="text-[10px] text-ice-muted mt-1">
              Norm Z MAE: {s8.validation_metrics?.normalized_z_mae ?? 'N/A'} | RMSE: {s8.validation_metrics?.normalized_z_rmse ?? 'N/A'}
            </div>
          </div>
        </div>

        {/* 9 & 10 & 11 */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="p-3 bg-space-dark rounded-lg border border-border-hairline">
            <div className="text-[10px] text-accent-cyan font-bold mb-1">9. FAULT DIAGNOSIS EVENTS ({s9.length}) & 12. CRITICAL TIMESTAMPS</div>
            {s9.length === 0 ? (
              <div className="text-ice-muted">Zero fault events occurred during this processed session.</div>
            ) : (
              <ul className="space-y-1">
                {s9.map((f: any, idx: number) => (
                  <li key={idx} className="text-amber-300">
                    [T+{f.first_detected_t}s] {f.fault_name} ({f.severity} / {f.lifecycle_state}, conf={(f.confidence * 100).toFixed(0)}%)
                  </li>
                ))}
              </ul>
            )}
            {s12.length > 0 && (
              <div className="text-[10px] text-ice-muted mt-2">
                Critical Timestamps: {s12.map((c: any) => `T+${c.timestamp_sec}s`).join(', ')}
              </div>
            )}
          </div>

          <div className="p-3 bg-space-dark rounded-lg border border-border-hairline">
            <div className="text-[10px] text-accent-cyan font-bold mb-1">10. PREDICTIVE & 11. MISSION RELIABILITY</div>
            <div className="text-ice-primary">
              Slope: {s10.slope_ehi_per_min} EHI/min • Anomaly Prob: {s10.anomaly_probability_pct}%
            </div>
            <div className="text-ice-primary mt-1">
              Mission Decision: <strong>{s11.mission_decision}</strong> (Risk: {s11.risk_classification}, Provisional Fail Prob: {s11.provisional_failure_probability_pct ?? 'N/A'}%)
            </div>
            <div className="text-[10px] text-ice-muted mt-1">{s10.rul_scientific_note}</div>
          </div>
        </div>

        {/* 13, 14, 15 */}
        <div className="p-3 bg-space-dark rounded-lg border border-border-hairline space-y-2">
          <div>
            <span className="text-accent-cyan font-bold">13. ENGINEERING OBSERVATIONS: </span>
            <span className="text-ice-secondary">{s13.filter(Boolean).join(' | ')}</span>
          </div>
          <div>
            <span className="text-amber-300 font-bold">14. DATA QUALITY LIMITATIONS: </span>
            <span className="text-ice-secondary">{s14.limitations}</span>
          </div>
          <div>
            <span className="text-emerald-400 font-bold">15. RECOMMENDATIONS: </span>
            <span className="text-ice-primary">{s15.filter(Boolean).join(' • ')}</span>
          </div>
        </div>
      </div>
    </div>
  );
};
