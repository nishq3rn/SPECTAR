/**
 * Module 8 — Persistent Multi-Flight Historical Data & Audit Trail
 * Preserves completed flight sessions even after switching flights.
 * Supports filtering by Flight ID, Module, and Severity, plus telemetry trajectory inspection.
 */

import React, { useCallback, useEffect, useState } from 'react';
import { apiService } from '../services/api';
import { useFlightContext } from '../context/FlightContext';
import { FlightAuditHistoryResponse } from '../types/api';

export const HistoricalDataPage: React.FC = () => {
  const { flightState, flights, selectFlight } = useFlightContext();
  const [auditData, setAuditData] = useState<FlightAuditHistoryResponse | null>(null);
  const [flightFilter, setFlightFilter] = useState<string>('ALL');
  const [moduleFilter, setModuleFilter] = useState<string>('ALL');
  const [severityFilter, setSeverityFilter] = useState<string>('ALL');
  const [activeTab, setActiveTab] = useState<'events' | 'sessions' | 'trajectory'>('events');
  const [loading, setLoading] = useState(false);

  const loadHistory = useCallback(async () => {
    try {
      setLoading(true);
      const res = await apiService.getFlightAuditHistory(flightFilter, moduleFilter, severityFilter);
      setAuditData(res);
    } finally {
      setLoading(false);
    }
  }, [flightFilter, moduleFilter, severityFilter]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory, flightState?.flight_id]);

  useEffect(() => {
    const st = flightState?.stream_status;
    if (st === 'PAUSED' || st === 'STOPPED' || st === 'COMPLETED') {
      loadHistory();
    }
  }, [loadHistory, flightState?.stream_status]);

  const events = auditData?.events || [];
  const archivedFlights = auditData?.archived_flights || [];
  const trajectory = flightState?.rolling_history || [];

  return (
    <div className="flex flex-col gap-5 select-none font-mono">
      {/* Header & Tabs */}
      <div className="flex flex-wrap items-center justify-between gap-4 bg-space-surface/90 border border-border-hairline p-4 rounded-xl">
        <div>
          <h1 className="text-lg sm:text-xl font-bold text-ice-primary tracking-wide">
            PERSISTENT FLIGHT AUDIT TRAIL & HISTORICAL DATA
          </h1>
          <p className="text-xs text-ice-muted mt-0.5">
            Completed flight sessions remain preserved across flight switches • {loading ? 'Refreshing...' : `${events.length} filtered events`}
          </p>
        </div>

        <div className="flex gap-1 bg-space-dark p-1 rounded-lg border border-border-hairline text-xs">
          {[
            { id: 'events', label: 'Audit Event Log' },
            { id: 'sessions', label: `Preserved Sessions (${archivedFlights.length})` },
            { id: 'trajectory', label: 'Active Flight Telemetry' },
          ].map((t) => (
            <button
              key={t.id}
              onClick={() => setActiveTab(t.id as any)}
              className={`px-3 py-1 rounded ${
                activeTab === t.id ? 'bg-accent-electric text-white font-bold' : 'text-ice-muted hover:text-ice-primary'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      {/* Tab 1: Filtered Multi-Flight Event Audit Log */}
      {activeTab === 'events' && (
        <div className="bg-space-surface border border-border-hairline rounded-xl p-5 flex flex-col gap-4">
          <div className="flex flex-wrap items-center gap-3 border-b border-border-hairline/60 pb-3 text-xs">
            <select
              value={flightFilter}
              onChange={(e) => setFlightFilter(e.target.value)}
              className="bg-space-dark border border-border-hairline rounded-lg px-2.5 py-1.5 text-ice-primary"
            >
              <option value="ALL">All Flights</option>
              {flights.map((f) => (
                <option key={f.flight_id} value={f.flight_id}>{f.flight_id}</option>
              ))}
            </select>

            <select
              value={moduleFilter}
              onChange={(e) => setModuleFilter(e.target.value)}
              className="bg-space-dark border border-border-hairline rounded-lg px-2.5 py-1.5 text-ice-primary"
            >
              <option value="ALL">All Modules</option>
              <option value="INGESTION">INGESTION</option>
              <option value="STREAM">STREAM</option>
              <option value="DIAGNOSTICS">DIAGNOSTICS</option>
            </select>

            <select
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="bg-space-dark border border-border-hairline rounded-lg px-2.5 py-1.5 text-ice-primary"
            >
              <option value="ALL">All Severities</option>
              <option value="INFO">INFO</option>
              <option value="WARNING">WARNING</option>
              <option value="CRITICAL">CRITICAL</option>
            </select>

            <button onClick={loadHistory} className="px-3 py-1.5 rounded-lg bg-space-elevated border border-border-hairline text-accent-cyan">
              ↻ Refresh
            </button>
          </div>

          <div className="overflow-x-auto max-h-[500px] overflow-y-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-border-hairline text-ice-muted text-[10px] uppercase">
                  <th className="py-2 px-2">Flight ID</th>
                  <th className="py-2 px-2">Flight Time</th>
                  <th className="py-2 px-2">Module</th>
                  <th className="py-2 px-2">Severity</th>
                  <th className="py-2 px-2">Event Type</th>
                  <th className="py-2 px-2">Message</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-hairline/40">
                {events.map((ev) => (
                  <tr key={ev.event_id} className="hover:bg-space-elevated/40">
                    <td className="py-2 px-2 text-accent-cyan font-bold">{ev.flight_id}</td>
                    <td className="py-2 px-2 text-ice-secondary">T+{ev.timestamp_sec}s</td>
                    <td className="py-2 px-2 text-ice-primary">{ev.module}</td>
                    <td className="py-2 px-2">
                      <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${ev.severity === 'CRITICAL' ? 'bg-rose-950/60 text-rose-300' : ev.severity === 'WARNING' ? 'bg-amber-950/60 text-amber-300' : 'bg-cyan-950/50 text-accent-cyan'}`}>
                        {ev.severity}
                      </span>
                    </td>
                    <td className="py-2 px-2 text-ice-muted">{ev.event_type}</td>
                    <td className="py-2 px-2 text-ice-primary">{ev.message}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 2: Preserved Flight Session Summaries */}
      {activeTab === 'sessions' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {archivedFlights.length === 0 ? (
            <div className="bg-space-surface border border-border-hairline rounded-xl p-8 text-center text-xs text-ice-muted col-span-2">
              Stream flights and switch between them to preserve comparative flight session records here.
            </div>
          ) : (
            archivedFlights.map((af) => (
              <div key={af.flight_id} className="bg-space-surface border border-border-hairline rounded-xl p-4 flex flex-col justify-between gap-3">
                <div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm font-bold text-accent-cyan">{af.flight_id}</span>
                    <span className="text-xs px-2 py-0.5 rounded bg-space-dark border border-border-hairline">
                      Risk: {af.risk || 'N/A'}
                    </span>
                  </div>
                  <div className="text-xs text-ice-primary mt-1">{af.title}</div>
                  <div className="text-[11px] text-ice-muted mt-2">
                    Final EHI: <strong>{af.ehi ?? 'N/A'}</strong> • Faults Detected: <strong>{af.fault_count}</strong>
                  </div>
                </div>
                <button
                  onClick={() => selectFlight(af.flight_id)}
                  className="px-3 py-1.5 rounded bg-space-elevated hover:bg-space-dark border border-border-hairline text-xs text-accent-cyan text-center"
                >
                  Reload {af.flight_id}
                </button>
              </div>
            ))
          )}
        </div>
      )}

      {/* Tab 3: Rolling Trajectory Buffer of Currently Selected Flight */}
      {activeTab === 'trajectory' && (
        <div className="bg-space-surface border border-border-hairline rounded-xl p-5 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-border-hairline text-ice-muted text-[10px]">
                <th className="py-2 px-2">Frame</th>
                <th className="py-2 px-2">Time (s)</th>
                <th className="py-2 px-2">State</th>
                <th className="py-2 px-2">RPM</th>
                <th className="py-2 px-2">CHT (°C)</th>
                <th className="py-2 px-2">EGT (°C)</th>
                <th className="py-2 px-2">Oil P (bar)</th>
                <th className="py-2 px-2">EHI</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-hairline/40">
              {[...trajectory].reverse().slice(0, 25).map((row) => (
                <tr key={row.index} className="hover:bg-space-elevated/40">
                  <td className="py-2 px-2 text-ice-muted">{row.index}</td>
                  <td className="py-2 px-2 text-ice-secondary">{row.timestamp_sec}s</td>
                  <td className="py-2 px-2 text-accent-cyan">{row.operating_state}</td>
                  <td className="py-2 px-2 text-ice-primary font-bold">{row.engine_speed_rpm?.toFixed(0) ?? '—'}</td>
                  <td className="py-2 px-2 text-amber-300">{row.cylinder_head_temperature_c?.toFixed(1) ?? '—'}</td>
                  <td className="py-2 px-2 text-rose-300">{row.exhaust_gas_temperature_c?.toFixed(1) ?? '—'}</td>
                  <td className="py-2 px-2 text-ice-primary">{row.oil_pressure_bar?.toFixed(2) ?? '—'}</td>
                  <td className="py-2 px-2 text-emerald-400 font-bold">{row.ehi ?? 'N/A'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
