/**
 * Module 2 — Live Multi-Channel Telemetry Monitoring (Phase 8 Stream)
 * Reads synchronized chronological records from FlightContext.
 * Supports multi-channel comparison plotting, documented threshold overlays,
 * Play/Pause/Resume/Stop/Reset/Step/Seek/Speed controls, and per-channel min/max/avg/trend/validity.
 */

import React, { useMemo, useState } from 'react';
import { useFlightContext } from '../context/FlightContext';
import { LiveChannelTelemetry } from '../types/api';

const SERIES_COLORS = ['#00D2FF', '#F59E0B', '#10B981'];

export const LiveMonitoringPage: React.FC = () => {
  const {
    flightState,
    focusedChartChannels: selectedChannels,
    setFocusedChartChannels: setSelectedChannels,
    startStream,
    pauseStream,
    resumeStream,
    stopStream,
    resetStream,
    stepStream,
    seekStream,
    setSpeed,
  } = useFlightContext();

  const [showUnavailable, setShowUnavailable] = useState<boolean>(false);

  const channelsMap = flightState?.live_channels || {};
  const history = flightState?.rolling_history || [];
  const status = flightState?.stream_status || 'IDLE';
  const isPlaying = status === 'PLAYING';
  const isPaused = status === 'PAUSED';
  const speed = flightState?.speed_multiplier ?? 1.0;

  // Separate measured/calculated available channels vs unavailable
  const { availableList, unavailableList } = useMemo(() => {
    const avail: LiveChannelTelemetry[] = [];
    const unavail: LiveChannelTelemetry[] = [];
    Object.values(channelsMap).forEach((ch) => {
      if (ch.data_origin === 'UNAVAILABLE') {
        unavail.push(ch);
      } else {
        avail.push(ch);
      }
    });
    return { availableList: avail, unavailableList: unavail };
  }, [channelsMap]);

  // Auto-ensure active selected channels exist for the current flight
  const activePlotChannels = useMemo(() => {
    const availNames = new Set(availableList.map((c) => c.canonical_name));
    const valid = selectedChannels.filter((c) => availNames.has(c));
    if (valid.length > 0) return valid;
    return availableList.slice(0, 2).map((c) => c.canonical_name);
  }, [selectedChannels, availableList]);

  const togglePlotChannel = (cname: string) => {
    if (selectedChannels.includes(cname)) {
      if (selectedChannels.length > 1) {
        setSelectedChannels(selectedChannels.filter((x) => x !== cname));
      }
    } else {
      setSelectedChannels([...selectedChannels.slice(-2), cname]);
    }
  };

  // Compute SVG polyline paths normalized independently per trace when multi-channel, or scaled accurately
  const primaryChannel = activePlotChannels[0];
  const primaryMeta = primaryChannel ? channelsMap[primaryChannel] : undefined;

  const chartTraces = useMemo(() => {
    if (history.length < 2) return [];
    return activePlotChannels.map((chName, idx) => {
      const vals = history.map((h) => h[chName]).filter((v) => typeof v === 'number' && Number.isFinite(v)) as number[];
      if (vals.length < 2) return { chName, color: SERIES_COLORS[idx % 3], points: '', min: 0, max: 0 };
      const minV = Math.min(...vals);
      const maxV = Math.max(...vals);
      const pad = Math.max(0.5, (maxV - minV) * 0.12);
      const lo = minV - pad;
      const hi = maxV + pad;
      const span = hi - lo || 1;

      const pts = history
        .map((h, i) => {
          const val = h[chName];
          if (typeof val !== 'number' || !Number.isFinite(val)) return null;
          const x = (i / Math.max(1, history.length - 1)) * 740;
          const y = 185 - ((val - lo) / span) * 165;
          return `${x.toFixed(1)},${y.toFixed(1)}`;
        })
        .filter(Boolean)
        .join(' ');

      return { chName, color: SERIES_COLORS[idx % 3], points: pts, min: lo, max: hi };
    });
  }, [history, activePlotChannels]);

  // Documented threshold Y coordinate on primary channel
  const primaryThresholdY = useMemo(() => {
    if (!primaryMeta?.bounds?.warn_high || chartTraces.length === 0) return null;
    const t0 = chartTraces[0];
    if (t0.chName !== primaryChannel) return null;
    const span = t0.max - t0.min || 1;
    const y = 185 - ((primaryMeta.bounds.warn_high - t0.min) / span) * 165;
    if (y < 5 || y > 195) return null;
    return y;
  }, [primaryMeta, chartTraces, primaryChannel]);

  if (!flightState) {
    return <div className="p-8 font-mono text-xs text-ice-muted">Select and load a flight to inspect telemetry.</div>;
  }

  return (
    <div className="flex flex-col gap-5 select-none font-mono">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 bg-space-surface/90 border border-border-hairline p-4 rounded-xl">
        <div>
          <h1 className="text-lg sm:text-xl font-bold text-ice-primary tracking-wide">
            LIVE MULTI-CHANNEL TELEMETRY & REPLAY CONSOLE
          </h1>
          <p className="text-xs text-ice-muted mt-0.5">
            {flightState.flight_id} • {availableList.length} Active Measured Channels • Window: {history.length} recent points @ {flightState.flight_meta?.sampling_rate_hz || 1} Hz
          </p>
        </div>

        <div className="flex items-center gap-2 text-xs">
          <span className="px-2.5 py-1 rounded bg-space-dark border border-border-hairline text-accent-cyan font-bold">
            {status}
          </span>
        </div>
      </div>

      {/* Interactive Stream Controls + Seek Scrubber */}
      <div className="bg-space-surface border border-accent-electric/40 rounded-xl p-4 flex flex-col gap-3 shadow-[0_0_15px_rgba(30,107,255,0.12)]">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            {isPlaying ? (
              <button
                onClick={() => pauseStream()}
                className="px-3.5 py-1.5 rounded-lg bg-amber-500/20 hover:bg-amber-500/30 text-amber-300 border border-amber-500/50 text-xs font-bold"
              >
                ⏸ Pause Stream
              </button>
            ) : (
              <button
                onClick={() => (isPaused ? resumeStream() : startStream(speed))}
                className="px-4 py-1.5 rounded-lg bg-accent-electric hover:bg-accent-electric/80 text-white border border-accent-cyan/50 text-xs font-bold"
              >
                ▶ {isPaused ? 'Resume Stream' : 'Start Stream'}
              </button>
            )}
            <button onClick={() => stepStream()} className="px-3 py-1.5 rounded-lg bg-space-elevated hover:bg-space-dark text-ice-primary border border-border-hairline text-xs">
              ⏭ Step (+1)
            </button>
            <button onClick={() => stopStream()} className="px-3 py-1.5 rounded-lg bg-rose-950/40 hover:bg-rose-900/50 text-rose-300 border border-rose-500/40 text-xs">
              ⏹ Stop
            </button>
            <button onClick={() => resetStream()} className="px-3 py-1.5 rounded-lg bg-space-elevated hover:bg-space-dark text-ice-muted border border-border-hairline text-xs">
              ↻ Reset
            </button>
          </div>

          <div className="flex items-center gap-1.5 text-xs flex-wrap">
            <span className="text-ice-muted">Playback Speed:</span>
            {[0.5, 1, 2, 3, 4, 5, 10, 20].map((spd) => (
              <button
                key={spd}
                onClick={() => setSpeed(spd)}
                className={`px-2 py-1 rounded text-[11px] ${
                  speed === spd ? 'bg-accent-cyan text-space-dark font-bold' : 'bg-space-dark text-ice-muted border border-border-hairline'
                }`}
              >
                {spd}x
              </button>
            ))}
          </div>
        </div>

        {/* Seek Bar */}
        <div className="flex items-center gap-3 text-[11px]">
          <span className="text-ice-muted w-24">T+{flightState.current_timestamp_sec.toFixed(1)}s</span>
          <input
            type="range"
            min={0}
            max={Math.max(1, flightState.total_records - 1)}
            value={Math.max(0, flightState.current_index - 1)}
            onChange={(e) => seekStream(Number(e.target.value))}
            className="flex-1 accent-cyan-400 cursor-pointer h-1.5 bg-space-dark rounded-lg"
          />
          <span className="text-accent-cyan w-32 text-right">
            {flightState.current_index} / {flightState.total_records} ({flightState.progress_pct.toFixed(0)}%)
          </span>
        </div>
      </div>

      {/* Synchronized Multi-Channel Oscilloscope Plot */}
      <div className="bg-space-surface border border-border-hairline rounded-xl p-4 flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-hairline/60 pb-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-bold text-ice-primary uppercase">Synchronized Oscilloscope (Click up to 3 channels):</span>
            {availableList.slice(0, 10).map((ch) => {
              const idx = activePlotChannels.indexOf(ch.canonical_name);
              const isSelected = idx !== -1;
              return (
                <button
                  key={ch.canonical_name}
                  onClick={() => togglePlotChannel(ch.canonical_name)}
                  className={`px-2 py-0.5 rounded text-[10px] border transition-all ${
                    isSelected
                      ? 'bg-space-dark text-ice-primary font-bold'
                      : 'bg-space-elevated/40 text-ice-muted border-border-hairline hover:text-ice-primary'
                  }`}
                  style={isSelected ? { borderColor: SERIES_COLORS[idx % 3], color: SERIES_COLORS[idx % 3] } : undefined}
                >
                  {ch.display_name}
                </button>
              );
            })}
          </div>
          <div className="text-[10px] text-ice-muted">
            {primaryMeta?.bounds?.warn_high
              ? `Primary Limit: ${primaryMeta.bounds.warn_high} ${primaryMeta.unit} (${primaryMeta.bounds.source || 'Configured'})`
              : 'Primary Limit: Threshold not configured'}
          </div>
        </div>

        <div className="relative w-full h-56 bg-space-dark/90 rounded-xl border border-border-hairline p-3 overflow-hidden">
          {history.length < 2 ? (
            <div className="h-full flex items-center justify-center text-xs text-ice-muted">
              Press "Start Stream" or "Step (+1)" to trace chronological flight waveforms across time.
            </div>
          ) : (
            <svg viewBox="0 0 740 200" className="w-full h-full">
              {/* Grid */}
              <line x1="0" y1="40" x2="740" y2="40" stroke="#1E3050" strokeDasharray="3 3" />
              <line x1="0" y1="100" x2="740" y2="100" stroke="#1E3050" strokeDasharray="3 3" />
              <line x1="0" y1="160" x2="740" y2="160" stroke="#1E3050" strokeDasharray="3 3" />

              {primaryThresholdY !== null && (
                <>
                  <line x1="0" y1={primaryThresholdY} x2="740" y2={primaryThresholdY} stroke="#EF4444" strokeDasharray="6 3" strokeWidth="1.5" />
                  <text x="8" y={primaryThresholdY - 4} fill="#EF4444" fontSize="9">WARN THRESHOLD ({primaryMeta?.bounds?.warn_high})</text>
                </>
              )}

              {chartTraces.map((tr) => (
                <polyline
                  key={tr.chName}
                  fill="none"
                  stroke={tr.color}
                  strokeWidth="2.2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  points={tr.points}
                />
              ))}
            </svg>
          )}
        </div>

        {/* Legend with live values */}
        <div className="flex flex-wrap gap-4 text-[11px]">
          {chartTraces.map((tr, i) => {
            const meta = channelsMap[tr.chName];
            return (
              <div key={tr.chName} className="flex items-center gap-2">
                <span className="w-3 h-1 rounded" style={{ backgroundColor: SERIES_COLORS[i % 3] }} />
                <span className="text-ice-muted">{meta?.display_name}:</span>
                <span className="font-bold text-ice-primary">
                  {meta?.value !== null && meta?.value !== undefined ? `${meta.value} ${meta.unit}` : 'NO SAMPLE'}
                </span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Exhaustive Measured Channel Table (Current, Unit, Min, Max, Avg, Trend, Threshold, Validity) */}
      <div className="bg-space-surface border border-border-hairline rounded-xl p-4 flex flex-col gap-3">
        <div className="flex items-center justify-between border-b border-border-hairline/60 pb-2">
          <span className="text-xs font-bold text-ice-primary uppercase">
            Recorded Flight Parameters — Statistics & Validity ({availableList.length} Active / {unavailableList.length} Unavailable)
          </span>
          <button
            onClick={() => setShowUnavailable((v) => !v)}
            className="text-[11px] text-accent-cyan hover:underline"
          >
            {showUnavailable ? 'Hide Unavailable Channels' : `Show Unavailable Channels (${unavailableList.length})`}
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-border-hairline text-ice-muted text-[10px] uppercase">
                <th className="py-2 px-2">Parameter</th>
                <th className="py-2 px-2">Current</th>
                <th className="py-2 px-2">Min / Max / Avg</th>
                <th className="py-2 px-2">Trend</th>
                <th className="py-2 px-2">Threshold Status</th>
                <th className="py-2 px-2">Data Origin / Validity</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-hairline/40">
              {availableList.map((ch) => (
                <tr key={ch.canonical_name} className="hover:bg-space-elevated/40">
                  <td className="py-2.5 px-2">
                    <div className="font-bold text-ice-primary">{ch.display_name}</div>
                    <div className="text-[10px] text-ice-muted">{ch.original_column} ({ch.raw_unit} → {ch.unit})</div>
                  </td>
                  <td className="py-2.5 px-2 font-bold text-accent-cyan">
                    {ch.value !== null && ch.value !== undefined ? `${ch.value.toFixed(2)} ${ch.unit}` : 'MISSING'}
                  </td>
                  <td className="py-2.5 px-2 text-ice-secondary text-[11px]">
                    {ch.min ?? '—'} / {ch.max ?? '—'} / {ch.avg ?? '—'}
                  </td>
                  <td className="py-2.5 px-2 text-[11px]">
                    <span className={ch.trend === 'RISING' ? 'text-amber-300' : ch.trend === 'FALLING' ? 'text-sky-400' : 'text-emerald-400'}>
                      {ch.trend}
                    </span>
                  </td>
                  <td className="py-2.5 px-2">
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] border ${
                        ch.threshold_status === 'CRITICAL'
                          ? 'bg-rose-950/60 text-rose-300 border-rose-500/40'
                          : ch.threshold_status === 'WARNING'
                          ? 'bg-amber-950/60 text-amber-300 border-amber-500/40'
                          : ch.threshold_status === 'NOMINAL'
                          ? 'bg-emerald-950/40 text-emerald-400 border-emerald-500/30'
                          : 'bg-slate-900 text-slate-400 border-slate-700'
                      }`}
                    >
                      {ch.threshold_status === 'NOT_CONFIGURED' ? 'Threshold not configured' : ch.threshold_status}
                    </span>
                  </td>
                  <td className="py-2.5 px-2 text-[10px]">
                    <span className="text-ice-primary">{ch.data_origin}</span> / <span className="text-emerald-400">{ch.validity}</span>
                  </td>
                </tr>
              ))}
              {showUnavailable &&
                unavailableList.map((ch) => (
                  <tr key={ch.canonical_name} className="opacity-55">
                    <td className="py-2 px-2">{ch.display_name}</td>
                    <td className="py-2 px-2 text-slate-400">UNAVAILABLE</td>
                    <td className="py-2 px-2">—</td>
                    <td className="py-2 px-2">UNAVAILABLE</td>
                    <td className="py-2 px-2">UNAVAILABLE</td>
                    <td className="py-2 px-2 text-slate-400">Not present in source dataset</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
