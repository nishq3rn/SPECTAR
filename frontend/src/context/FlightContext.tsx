/**
 * Project SPECTAR — Global Flight & Synchronized Telemetry Context
 * One Flight, One Source of Truth:
 * Every module in the application reads directly from this shared context synchronized over
 * WebSocket (/api/v1/flights/ws) with automatic HTTP fallback, guaranteeing zero stale data
 * leakage across flight switches and exact timestamp synchronization across all 10 modules.
 */

import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { apiService } from '../services/api';
import { FlightMetadataItem, UnifiedFlightState } from '../types/api';

interface FlightContextValue {
  flights: FlightMetadataItem[];
  datasetClassification: Record<string, string[]>;
  flightState: UnifiedFlightState | null;
  loadingFlights: boolean;
  switchingFlight: boolean;
  wsConnected: boolean;
  error: string | null;
  focusedChartChannels: string[];
  setFocusedChartChannels: (channels: string[]) => void;
  refreshCatalog: () => Promise<void>;
  refreshState: () => Promise<void>;
  selectFlight: (flightId: string) => Promise<void>;
  startStream: (speed?: number) => Promise<void>;
  pauseStream: () => Promise<void>;
  resumeStream: () => Promise<void>;
  stopStream: () => Promise<void>;
  resetStream: () => Promise<void>;
  stepStream: () => Promise<void>;
  seekStream: (index: number) => Promise<void>;
  setSpeed: (speed: number) => Promise<void>;
}

const FlightContext = createContext<FlightContextValue | null>(null);

export const FlightProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [flights, setFlights] = useState<FlightMetadataItem[]>([]);
  const [datasetClassification, setDatasetClassification] = useState<Record<string, string[]>>({});
  const [flightState, setFlightState] = useState<UnifiedFlightState | null>(null);
  const [loadingFlights, setLoadingFlights] = useState<boolean>(true);
  const [switchingFlight, setSwitchingFlight] = useState<boolean>(false);
  const [wsConnected, setWsConnected] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [focusedChartChannels, setFocusedChartChannels] = useState<string[]>([
    'engine_speed_rpm',
    'cylinder_head_temperature_c',
  ]);
  const wsRef = useRef<WebSocket | null>(null);
  const currentFlightIdRef = useRef<string | null>(null);
  const pendingWsFrameRef = useRef<UnifiedFlightState | null>(null);
  const flushRafRef = useRef<number | null>(null);

  const refreshCatalog = useCallback(async () => {
    try {
      setLoadingFlights(true);
      const res = await apiService.listFlights();
      setFlights(res.flights || []);
      setDatasetClassification(res.dataset_classification || {});
      setError(null);
    } catch (err: unknown) {
      setError((err as Error)?.message || 'Failed to load flight catalog');
    } finally {
      setLoadingFlights(false);
    }
  }, []);

  const applyIncomingState = useCallback((next: UnifiedFlightState) => {
    currentFlightIdRef.current = next.flight_id;
    let needsFullSync = false;
    setFlightState((prev) => {
      if (Array.isArray(next.rolling_history) && next.flight_meta) {
        return next;
      }
      if (prev && prev.flight_id === next.flight_id) {
        const delta = next.rolling_history_delta || [];
        const mergedHistory = Array.isArray(next.rolling_history)
          ? next.rolling_history
          : delta.length > 0
          ? [...(prev.rolling_history || []), ...delta].slice(-180)
          : prev.rolling_history || [];
        return {
          ...prev,
          ...next,
          flight_meta: next.flight_meta || prev.flight_meta,
          validation: next.validation || prev.validation,
          rolling_history: mergedHistory,
        };
      }
      needsFullSync = true;
      return {
        ...next,
        flight_meta: next.flight_meta ?? null,
        rolling_history: next.rolling_history || next.rolling_history_delta || [],
      };
    });
    setError(null);
    if (needsFullSync) {
      apiService
        .getFlightState()
        .then((full) => {
          currentFlightIdRef.current = full.flight_id;
          setFlightState(full);
        })
        .catch(() => {});
    }
  }, []);

  const refreshState = useCallback(async () => {
    try {
      const st = await apiService.getFlightState();
      applyIncomingState(st);
    } catch (err: unknown) {
      setError((err as Error)?.message || 'Unable to fetch unified flight telemetry state');
    }
  }, [applyIncomingState]);

  useEffect(() => {
    refreshCatalog();
    refreshState();
  }, [refreshCatalog, refreshState]);

  // Persistent WebSocket telemetry subscription with reconnect
  useEffect(() => {
    let active = true;
    let reconnectTimer: number | undefined;

    const connectWs = () => {
      if (!active) return;
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const apiBase = import.meta.env.VITE_API_BASE_URL || '';
      const wsUrl = apiBase
        ? `${apiBase.replace(/^http/, 'ws')}/api/v1/flights/ws`
        : `${protocol}//${window.location.host}/api/v1/flights/ws`;

      try {
        const ws = new WebSocket(wsUrl);
        wsRef.current = ws;

        ws.onopen = () => {
          if (active) setWsConnected(true);
        };

        ws.onmessage = (evt) => {
          if (!active) return;
          try {
            const incoming = JSON.parse(evt.data) as UnifiedFlightState;
            const pending = pendingWsFrameRef.current;
            if (
              pending &&
              pending.flight_id === incoming.flight_id &&
              !Array.isArray(incoming.rolling_history) &&
              Array.isArray(incoming.rolling_history_delta)
            ) {
              const combinedDelta = [
                ...(pending.rolling_history_delta || []),
                ...incoming.rolling_history_delta,
              ].slice(-180);
              pendingWsFrameRef.current = {
                ...pending,
                ...incoming,
                flight_meta: incoming.flight_meta || pending.flight_meta,
                validation: incoming.validation || pending.validation,
                rolling_history_delta: combinedDelta,
              };
            } else {
              pendingWsFrameRef.current = incoming;
            }

            if (flushRafRef.current === null) {
              flushRafRef.current = window.requestAnimationFrame(() => {
                flushRafRef.current = null;
                if (!active) return;
                const frame = pendingWsFrameRef.current;
                pendingWsFrameRef.current = null;
                if (frame) {
                  applyIncomingState(frame);
                }
              });
            }
          } catch {
            // Ignore malformed socket frame
          }
        };

        ws.onclose = () => {
          if (!active) return;
          setWsConnected(false);
          reconnectTimer = window.setTimeout(connectWs, 2000);
        };

        ws.onerror = () => {
          ws.close();
        };
      } catch {
        setWsConnected(false);
        reconnectTimer = window.setTimeout(connectWs, 2500);
      }
    };

    connectWs();
    return () => {
      active = false;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      if (flushRafRef.current !== null) {
        window.cancelAnimationFrame(flushRafRef.current);
        flushRafRef.current = null;
      }
      pendingWsFrameRef.current = null;
      if (wsRef.current) wsRef.current.close();
    };
  }, [applyIncomingState]);

  // Backup polling heartbeat if WebSocket unavailable
  useEffect(() => {
    if (wsConnected) return;
    const ms = flightState?.stream_status === 'PLAYING' ? 450 : 2500;
    const timer = setInterval(refreshState, ms);
    return () => clearInterval(timer);
  }, [wsConnected, flightState?.stream_status, refreshState]);

  const selectFlight = useCallback(async (flightId: string) => {
    try {
      setSwitchingFlight(true);
      setError(null);
      // Clear current flight immediately so zero stale UI state lingers during switch
      setFlightState(null);
      const next = await apiService.selectFlight(flightId);
      applyIncomingState(next);
    } catch (err: unknown) {
      setError((err as Error)?.message || `Failed to load flight ${flightId}`);
    } finally {
      setSwitchingFlight(false);
    }
  }, [applyIncomingState]);

  const startStream = useCallback(async (speed?: number) => {
    const next = await apiService.startFlightStream(speed);
    applyIncomingState(next);
  }, [applyIncomingState]);

  const pauseStream = useCallback(async () => {
    const next = await apiService.pauseFlightStream();
    applyIncomingState(next);
  }, [applyIncomingState]);

  const resumeStream = useCallback(async () => {
    const next = await apiService.resumeFlightStream();
    applyIncomingState(next);
  }, [applyIncomingState]);

  const stopStream = useCallback(async () => {
    const next = await apiService.stopFlightStream();
    applyIncomingState(next);
  }, [applyIncomingState]);

  const resetStream = useCallback(async () => {
    const next = await apiService.resetFlightStream();
    applyIncomingState(next);
  }, [applyIncomingState]);

  const stepStream = useCallback(async () => {
    const next = await apiService.stepFlightStream();
    applyIncomingState(next);
  }, [applyIncomingState]);

  const seekStream = useCallback(async (index: number) => {
    const next = await apiService.seekFlightStream(index);
    applyIncomingState(next);
  }, [applyIncomingState]);

  const setSpeed = useCallback(async (speed: number) => {
    const next = await apiService.setFlightStreamSpeed(speed);
    applyIncomingState(next);
  }, [applyIncomingState]);

  const contextValue = useMemo<FlightContextValue>(
    () => ({
      flights,
      datasetClassification,
      flightState,
      loadingFlights,
      switchingFlight,
      wsConnected,
      error,
      focusedChartChannels,
      setFocusedChartChannels,
      refreshCatalog,
      refreshState,
      selectFlight,
      startStream,
      pauseStream,
      resumeStream,
      stopStream,
      resetStream,
      stepStream,
      seekStream,
      setSpeed,
    }),
    [
      flights,
      datasetClassification,
      flightState,
      loadingFlights,
      switchingFlight,
      wsConnected,
      error,
      focusedChartChannels,
      refreshCatalog,
      refreshState,
      selectFlight,
      startStream,
      pauseStream,
      resumeStream,
      stopStream,
      resetStream,
      stepStream,
      seekStream,
      setSpeed,
    ]
  );

  return (
    <FlightContext.Provider value={contextValue}>
      {children}
    </FlightContext.Provider>
  );
};

export const useFlightContext = (): FlightContextValue => {
  const ctx = useContext(FlightContext);
  if (!ctx) {
    throw new Error('useFlightContext must be used inside a FlightProvider');
  }
  return ctx;
};
