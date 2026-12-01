/**
 * Project SPECTAR — Persistent Agentic Co-Pilot & Voice Console
 * Accessible across all 10 Ground Control Station screens. Provides state-reactive
 * status ring (with reduced-motion support), explicit mic privacy consent, continuous
 * "Friday" wake-word loop + Push-to-Talk, evidence & citation drawers, Class 2
 * action confirmation previews, post-execution verification badges, and 1-click Undo.
 */

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ListChecks,
  Mic,
  MicOff,
  Radio,
  RotateCcw,
  Send,
  ShieldAlert,
  Sparkles,
  Square,
  Volume2,
  VolumeX,
  X,
} from 'lucide-react';
import { useFlightContext } from '../../context/FlightContext';
import { apiService } from '../../services/api';
import { defaultSpeechService } from '../../services/voice/speechService';
import {
  CapabilitySpecItem,
  VoiceLifecycleState,
  VoiceQueryResult,
  VoiceUndoAction,
} from '../../types/voice';

interface VoiceAssistantWidgetProps {
  activeNav?: string;
  onNavigate?: (pageId: string) => void;
}

interface ChatEntry {
  id: string;
  userText: string;
  result: VoiceQueryResult | null;
  error?: string;
  createdAt: string;
}

const STATE_BADGES: Record<VoiceLifecycleState, { label: string; colorClass: string; ringColor: string }> = {
  DISABLED: { label: 'STANDBY', colorClass: 'text-ice-muted border-border-hairline', ringColor: 'border-ice-muted/40' },
  PERMISSION_PENDING: { label: 'MIC CONSENT...', colorClass: 'text-status-warning border-status-warning/50', ringColor: 'border-status-warning' },
  WAKE_LISTENING: { label: 'STANDBY ("Friday")', colorClass: 'text-accent-cyan border-accent-cyan/60', ringColor: 'border-accent-cyan' },
  ACTIVATED: { label: '"Friday" ACTIVE — SPEAK CMD', colorClass: 'text-accent-cyan border-accent-cyan', ringColor: 'border-accent-cyan' },
  CAPTURING: { label: 'LISTENING FOR COMMAND', colorClass: 'text-status-critical border-status-critical', ringColor: 'border-status-critical' },
  TRANSCRIBING: { label: 'TRANSCRIBING', colorClass: 'text-accent-electric border-accent-electric', ringColor: 'border-accent-electric' },
  REASONING: { label: 'PROCESSING COMMAND', colorClass: 'text-accent-electric border-accent-electric', ringColor: 'border-accent-electric' },
  EXECUTING: { label: 'EXECUTING & VERIFYING', colorClass: 'text-status-nominal border-status-nominal', ringColor: 'border-status-nominal' },
  SPEAKING: { label: 'SPEAKING', colorClass: 'text-accent-cyan border-accent-cyan/70', ringColor: 'border-accent-cyan' },
  INTERRUPTED: { label: 'INTERRUPTED / SUSPENDED', colorClass: 'text-status-warning border-status-warning/60', ringColor: 'border-status-warning' },
  MUTED: { label: 'MUTED', colorClass: 'text-status-warning border-border-hairline', ringColor: 'border-status-warning/50' },
  ERROR: { label: 'VOICE UNAVAILABLE', colorClass: 'text-status-critical border-status-critical/60', ringColor: 'border-status-critical' },
};

const QUICK_PROMPTS = [
  'What is the current RPM?',
  'Is CHT within limit for this engine?',
  'What is this screen measuring?',
  'What changed in the current flight?',
  'Compare this run with the baseline',
  'Show the features I can control',
];

export const VoiceAssistantWidget: React.FC<VoiceAssistantWidgetProps> = ({
  activeNav = 'overview',
  onNavigate,
}) => {
  const {
    flightState,
    focusedChartChannels,
    setFocusedChartChannels,
    refreshState,
    refreshCatalog,
  } = useFlightContext();

  const [isOpen, setIsOpen] = useState<boolean>(false);
  const [activeTab, setActiveTab] = useState<'chat' | 'capabilities'>('chat');
  const [voiceState, setVoiceState] = useState<VoiceLifecycleState>('DISABLED');
  const [stateDetail, setStateDetail] = useState<string>('');
  const [wakeArmed, setWakeArmed] = useState<boolean>(false);
  const [isMuted, setIsMuted] = useState<boolean>(false);
  const [micConsentGranted, setMicConsentGranted] = useState<boolean>(false);
  const [showConsentPrompt, setShowConsentPrompt] = useState<'wake' | 'ptt' | null>(null);
  const [retainTranscript, setRetainTranscript] = useState<boolean>(false);
  const [liveTranscript, setLiveTranscript] = useState<string>('');
  const [isBusy, setIsBusy] = useState<boolean>(false);
  const [inputText, setInputText] = useState<string>('');
  const [feed, setFeed] = useState<ChatEntry[]>([]);
  const [expandedEvidenceIds, setExpandedEvidenceIds] = useState<Record<string, boolean>>({});
  const [pendingConfirm, setPendingConfirm] = useState<{ prompt: string; actionName?: string } | null>(null);
  const [activeUndo, setActiveUndo] = useState<VoiceUndoAction | null>(null);
  const [capabilities, setCapabilities] = useState<Record<string, CapabilitySpecItem[]>>({});
  const [capCount, setCapCount] = useState<number>(0);

  const feedEndRef = useRef<HTMLDivElement | null>(null);
  const activeAbortRef = useRef<AbortController | null>(null);
  const voiceInitiatedNavRef = useRef<string | null>(null);
  const prevNavRef = useRef<string>(activeNav);
  const platformCaps = useMemo(() => defaultSpeechService.getPlatformCapabilities(), []);

  // Keep latest page & telemetry context accessible inside async speech callbacks cleanly
  const latestCtxRef = useRef({ activeNav, flightId: flightState?.flight_id || null, focusedChartChannels });
  useEffect(() => {
    latestCtxRef.current = {
      activeNav,
      flightId: flightState?.flight_id || null,
      focusedChartChannels,
    };
  }, [activeNav, flightState?.flight_id, focusedChartChannels]);

  useEffect(() => {
    feedEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [feed, pendingConfirm]);

  // Global keyboard shortcuts: Ctrl+Space (toggle drawer), Esc (interrupt speech / close)
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey && e.code === 'Space') || ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key.toLowerCase() === 's')) {
        e.preventDefault();
        setIsOpen((prev) => !prev);
      } else if (e.key === 'Escape') {
        if (voiceState === 'SPEAKING') {
          defaultSpeechService.interruptSpeech();
        } else if (isOpen) {
          setIsOpen(false);
        }
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [isOpen, voiceState]);

  // Clean up active audio when the user manually navigates between screens
  useEffect(() => {
    if (prevNavRef.current !== activeNav) {
      prevNavRef.current = activeNav;
      if (voiceInitiatedNavRef.current === activeNav) {
        voiceInitiatedNavRef.current = null;
      } else {
        defaultSpeechService.cancelSpeech(true);
      }
    }
  }, [activeNav]);

  const applyClientActions = useCallback(
    async (res: VoiceQueryResult) => {
      const actions = res.client_actions || [];
      for (const act of actions) {
        if (act.type === 'navigate' && act.target_page && onNavigate) {
          voiceInitiatedNavRef.current = act.target_page;
          onNavigate(act.target_page);
        } else if (act.type === 'select_chart_channels' && act.channels?.length) {
          setFocusedChartChannels(act.channels);
        } else if (act.type === 'select_flight' || act.type === 'sync_flight_state') {
          await Promise.all([refreshState(), refreshCatalog()]);
        } else if (act.type === 'export_report' && act.flight_id && act.format) {
          const base = import.meta.env.VITE_API_BASE_URL || '';
          window.open(
            `${base}/api/v1/flights/${encodeURIComponent(act.flight_id)}/report/export?format=${encodeURIComponent(act.format)}`,
            '_blank',
            'noopener'
          );
        }
      }
      // Fallback for legacy single action shape
      if (!actions.length && res.action?.type === 'navigate' && res.action.target_page && onNavigate) {
        voiceInitiatedNavRef.current = res.action.target_page;
        onNavigate(res.action.target_page);
      }
    },
    [onNavigate, refreshCatalog, refreshState, setFocusedChartChannels]
  );

  const submitQuery = useCallback(
    async (queryText: string, dedupeKey?: string, interactionId?: string) => {
      const trimmed = queryText.trim();
      if (!trimmed) return;
      const reqId = interactionId || dedupeKey || `web_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;

      // Cancel any stale in-flight request or prior spoken answer before issuing the new command
      defaultSpeechService.cancelSpeech(false);
      if (activeAbortRef.current) {
        activeAbortRef.current.abort();
      }
      const controller = new AbortController();
      activeAbortRef.current = controller;

      setIsBusy(true);
      defaultSpeechService.markReasoning(false);
      setLiveTranscript('');

      try {
        const res = await apiService.sendVoiceQuery(
          trimmed,
          {
            current_page: latestCtxRef.current.activeNav,
            flight_id: latestCtxRef.current.flightId,
            selected_chart_channels: latestCtxRef.current.focusedChartChannels,
          },
          reqId,
          defaultSpeechService.getSessionId(),
          controller.signal
        );
        if (controller.signal.aborted) return;
        const result: VoiceQueryResult = res.result;

        defaultSpeechService.markReasoning(Boolean(result.action || result.client_actions?.length));
        await applyClientActions(result);
        if (controller.signal.aborted) return;

        if (result.requires_confirmation && result.confirmation_prompt) {
          setPendingConfirm({ prompt: result.confirmation_prompt, actionName: result.action?.action });
        } else {
          setPendingConfirm(null);
        }
        setActiveUndo(result.undo_action || null);

        const entry: ChatEntry = {
          id: result.interaction_id || result.turn_id || reqId,
          userText: retainTranscript ? trimmed : '(Live command — history OFF)',
          result,
          createdAt: new Date().toLocaleTimeString(),
        };

        setFeed((prev) => (retainTranscript ? [...prev.slice(-19), entry] : [entry]));
        defaultSpeechService.speak(result.response_text);
      } catch (err: unknown) {
        if (controller.signal.aborted || (err as Error)?.name === 'AbortError') {
          defaultSpeechService.notifyIdleAfterTurn();
          return;
        }
        const errMsg = (err as Error)?.message || 'SPECTAR backend unreachable or query timed out.';
        setFeed((prev) => [
          ...(retainTranscript ? prev.slice(-19) : []),
          {
            id: reqId,
            userText: retainTranscript ? trimmed : '(Live command — history OFF)',
            result: null,
            error: errMsg,
            createdAt: new Date().toLocaleTimeString(),
          },
        ]);
        defaultSpeechService.notifyIdleAfterTurn();
      } finally {
        if (activeAbortRef.current === controller) {
          activeAbortRef.current = null;
        }
        setIsBusy(false);
      }
    },
    [applyClientActions, retainTranscript]
  );

  // Wire SpeechService callbacks once & clean up cleanly on unmount
  useEffect(() => {
    defaultSpeechService.setCallbacks({
      onStateChange: (next, detail) => {
        setVoiceState(next);
        if (detail !== undefined) setStateDetail(detail);
        setWakeArmed(defaultSpeechService.isWakeArmed());
      },
      onTranscript: (text) => {
        setLiveTranscript(text);
      },
      onWakeDetected: (_phrase, inlineCmd, interactionId) => {
        setIsOpen(true);
        if (!inlineCmd) {
          setLiveTranscript('');
          setStateDetail(`"Friday" heard [${interactionId}] — listening for your command...`);
        }
      },
      onCommandCaptured: (commandText, dedupeKey, interactionId) => {
        submitQuery(commandText, dedupeKey, interactionId);
      },
      onError: (msg) => {
        setStateDetail(msg);
      },
    });
  }, [submitQuery]);

  useEffect(() => {
    return () => {
      activeAbortRef.current?.abort();
      defaultSpeechService.dispose();
    };
  }, []);

  const loadCapabilities = useCallback(async () => {
    try {
      const res = await apiService.getVoiceCapabilities();
      setCapabilities(res.grouped || {});
      setCapCount(res.total_count || 0);
    } catch {
      // Safe non-fatal fallback if offline
    }
  }, []);

  useEffect(() => {
    if (isOpen && activeTab === 'capabilities') {
      loadCapabilities();
    }
  }, [isOpen, activeTab, flightState?.flight_id, loadCapabilities]);

  const handleArmWake = async () => {
    if (wakeArmed) {
      defaultSpeechService.disableWakeListening();
      setWakeArmed(false);
      return;
    }
    if (!micConsentGranted) {
      setShowConsentPrompt('wake');
      return;
    }
    const ok = await defaultSpeechService.enableWakeListening();
    setWakeArmed(ok);
  };

  const handlePushToTalk = () => {
    if (voiceState === 'CAPTURING') {
      defaultSpeechService.stopPushToTalk();
      return;
    }
    if (!micConsentGranted) {
      setShowConsentPrompt('ptt');
      return;
    }
    defaultSpeechService.startPushToTalk();
  };

  const handleConsentConfirm = async () => {
    setMicConsentGranted(true);
    const target = showConsentPrompt;
    setShowConsentPrompt(null);
    if (target === 'wake') {
      const ok = await defaultSpeechService.enableWakeListening();
      setWakeArmed(ok);
    } else if (target === 'ptt') {
      defaultSpeechService.startPushToTalk();
    }
  };

  const handleConfirmDecision = async (confirmed: boolean) => {
    setIsBusy(true);
    setPendingConfirm(null);
    try {
      const res = await apiService.confirmVoiceAction(confirmed, {
        current_page: latestCtxRef.current.activeNav,
        flight_id: latestCtxRef.current.flightId,
        selected_chart_channels: latestCtxRef.current.focusedChartChannels,
      });
      const result: VoiceQueryResult = res.result;
      await applyClientActions(result);
      setActiveUndo(result.undo_action || null);
      setFeed((prev) => [
        ...(retainTranscript ? prev.slice(-19) : []),
        {
          id: result.turn_id,
          userText: confirmed ? 'Confirm (Yes)' : 'Cancel (No)',
          result,
          createdAt: new Date().toLocaleTimeString(),
        },
      ]);
      defaultSpeechService.speak(result.response_text);
    } catch (err: unknown) {
      setStateDetail((err as Error)?.message || 'Confirmation call failed.');
    } finally {
      setIsBusy(false);
    }
  };

  const handleCancelActive = async () => {
    activeAbortRef.current?.abort();
    defaultSpeechService.interruptSpeech();
    setIsBusy(false);
    setPendingConfirm(null);
    setLiveTranscript('');
    try {
      await apiService.cancelVoiceAction();
    } catch {
      // Safe ignore
    }
  };

  const handleToggleMute = () => {
    const m = defaultSpeechService.toggleMute();
    setIsMuted(m);
  };

  const handleResetSession = async () => {
    activeAbortRef.current?.abort();
    setIsBusy(false);
    setFeed([]);
    setPendingConfirm(null);
    setActiveUndo(null);
    setLiveTranscript('');
    try {
      await apiService.resetVoiceSession();
      setStateDetail('Conversation memory reset cleanly.');
    } catch {
      // Non-fatal
    }
  };

  const badge = STATE_BADGES[voiceState];

  return (
    <div className="fixed bottom-9 right-5 z-50 font-mono text-ice-primary">
      {/* Minimized Floating Operator Presence Capsule */}
      {!isOpen && (
        <div className="flex items-center gap-2">
          {wakeArmed && (
            <button
              onClick={handleArmWake}
              className="px-2.5 py-2 rounded-full bg-space-surface/95 border border-accent-cyan/50 text-[10px] text-accent-cyan shadow-lg hover:bg-accent-cyan/10 flex items-center gap-1.5"
              title='Disable "Friday" wake listening'
              aria-label="Disable Friday wake listening"
            >
              <Radio className="w-3.5 h-3.5 animate-pulse motion-reduce:animate-none" />
              <span>FRIDAY ON</span>
            </button>
          )}
          <button
            onClick={() => setIsOpen(true)}
            className={`flex items-center gap-2.5 px-3.5 py-2 rounded-full bg-space-surface/95 backdrop-blur border ${badge.ringColor} shadow-[0_0_24px_rgba(0,210,255,0.22)] hover:scale-[1.03] transition-all group`}
            title="Open SPECTAR Aerospace Copilot (Ctrl+Space)"
            aria-label="Open SPECTAR Aerospace Copilot"
          >
            <span className={`relative flex items-center justify-center w-6 h-6 rounded-full bg-accent-electric/90 text-white font-bold text-xs border ${badge.ringColor}`}>
              <Sparkles className="w-3.5 h-3.5" />
              {(voiceState === 'WAKE_LISTENING' || voiceState === 'ACTIVATED' || voiceState === 'CAPTURING' || voiceState === 'SPEAKING') && (
                <span className="absolute inset-0 rounded-full border border-accent-cyan animate-ping motion-reduce:animate-none opacity-60" />
              )}
            </span>
            <div className="text-left leading-tight">
              <div className="text-[11px] font-bold tracking-wider text-ice-primary group-hover:text-accent-cyan">
                SPECTAR COPILOT
              </div>
              <div className="text-[9px] text-ice-muted">
                {badge.label} • {flightState?.flight_id || 'NO FLIGHT'}
              </div>
            </div>
          </button>
        </div>
      )}

      {/* Expanded Persistent Co-Pilot Drawer */}
      {isOpen && (
        <section
          role="dialog"
          aria-label="SPECTAR Aerospace Copilot"
          className="w-[430px] max-w-[calc(100vw-2rem)] h-[600px] max-h-[calc(100vh-5.5rem)] bg-space-surface/95 backdrop-blur-md border border-accent-electric/50 rounded-2xl shadow-2xl flex flex-col overflow-hidden"
        >
          {/* Header Bar */}
          <div className="px-4 py-2.5 border-b border-border-hairline/70 bg-space-base/80 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className={`relative w-7 h-7 rounded-full flex items-center justify-center bg-accent-electric/20 border-2 ${badge.ringColor}`}>
                <Activity className="w-3.5 h-3.5 text-accent-cyan" />
              </div>
              <div className="min-w-0">
                <div className="text-xs font-bold tracking-wide text-ice-primary flex items-center gap-1.5">
                  <span>SPECTAR COPILOT</span>
                  <span className={`px-1.5 py-0.5 text-[9px] rounded border ${badge.colorClass}`}>
                    {badge.label}
                  </span>
                </div>
                <div className="text-[10px] text-ice-muted truncate">
                  Screen: {activeNav} • {flightState?.flight_id || 'NONE'} ({flightState?.stream_status || 'IDLE'})
                </div>
              </div>
            </div>

            <div className="flex items-center gap-1">
              <button
                onClick={handleToggleMute}
                className={`p-1.5 rounded-lg border text-xs ${isMuted ? 'bg-status-critical/15 border-status-critical/40 text-status-critical' : 'border-transparent text-ice-muted hover:text-ice-primary hover:bg-space-elevated'}`}
                title={isMuted ? 'Unmute Speech Readback' : 'Mute Speech Readback'}
                aria-label={isMuted ? 'Unmute Speech Readback' : 'Mute Speech Readback'}
              >
                {isMuted ? <VolumeX className="w-3.5 h-3.5" /> : <Volume2 className="w-3.5 h-3.5" />}
              </button>
              <button
                onClick={() => setIsOpen(false)}
                className="p-1.5 rounded-lg text-ice-muted hover:text-ice-primary hover:bg-space-elevated"
                title="Minimize (Esc)"
                aria-label="Minimize Copilot"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Sub-Navigation Tabs (Copilot vs Discovered Capabilities) */}
          <div className="px-3 py-1.5 border-b border-border-hairline/50 flex items-center justify-between bg-space-base/40 text-[10px]">
            <div className="flex items-center gap-1">
              <button
                onClick={() => setActiveTab('chat')}
                className={`px-2.5 py-1 rounded-md font-semibold transition-colors ${activeTab === 'chat' ? 'bg-accent-electric/25 text-accent-cyan border border-accent-electric/40' : 'text-ice-muted hover:text-ice-primary'}`}
              >
                Live Co-Pilot
              </button>
              <button
                onClick={() => setActiveTab('capabilities')}
                className={`px-2.5 py-1 rounded-md font-semibold flex items-center gap-1 transition-colors ${activeTab === 'capabilities' ? 'bg-accent-electric/25 text-accent-cyan border border-accent-electric/40' : 'text-ice-muted hover:text-ice-primary'}`}
              >
                <ListChecks className="w-3 h-3" />
                <span>Capabilities {capCount > 0 ? `(${capCount})` : ''}</span>
              </button>
            </div>

            <div className="flex items-center gap-2">
              <button
                onClick={() => {
                  const next = !retainTranscript;
                  setRetainTranscript(next);
                  if (!next) setFeed((prev) => prev.slice(-1));
                }}
                className={`px-2 py-0.5 rounded border text-[9px] ${retainTranscript ? 'border-accent-cyan/40 text-accent-cyan' : 'border-border-hairline text-ice-muted'}`}
                title="Toggle local session transcript retention"
              >
                Transcripts: {retainTranscript ? 'ON' : 'OFF'}
              </button>
              <button
                onClick={handleResetSession}
                className="text-ice-muted hover:text-ice-primary"
                title="Clear conversation & reset pending state"
              >
                Clear
              </button>
            </div>
          </div>

          {/* Privacy & Platform Consent Prompt (Shown strictly before mic activation) */}
          {showConsentPrompt && (
            <div className="m-3 p-3 rounded-xl bg-accent-electric/10 border border-accent-cyan/50 text-[11px] flex flex-col gap-2">
              <div className="font-bold text-accent-cyan flex items-center gap-1.5">
                <ShieldAlert className="w-4 h-4" />
                <span>Microphone Consent & Privacy Notice</span>
              </div>
              <p className="text-ice-primary/90 leading-relaxed">
                {platformCaps.limitationReason} No raw audio files are saved by SPECTAR, and no external LLM API leaves this workspace.
              </p>
              <div className="flex gap-2">
                <button
                  onClick={handleConsentConfirm}
                  className="flex-1 py-1.5 rounded-lg bg-accent-cyan/20 hover:bg-accent-cyan/30 border border-accent-cyan text-accent-cyan font-bold"
                >
                  Allow Mic & Continue
                </button>
                <button
                  onClick={() => setShowConsentPrompt(null)}
                  className="px-3 py-1.5 rounded-lg bg-space-elevated border border-border-hairline text-ice-muted"
                >
                  Stay Text-Only
                </button>
              </div>
            </div>
          )}

          {/* Voice Status / Live Transcript / Error Strip */}
          {(liveTranscript || stateDetail || voiceState === 'SPEAKING') && (
            <div
              aria-live="polite"
              className={`px-3 py-1.5 text-[10px] border-b border-border-hairline/50 flex items-center justify-between gap-2 ${
                voiceState === 'ERROR' ? 'bg-status-critical/10 text-status-critical' : 'bg-space-base/60 text-ice-muted'
              }`}
            >
              <span className="truncate">
                {liveTranscript ? `Heard: "${liveTranscript}"` : stateDetail || 'Speech output active...'}
              </span>
              {voiceState === 'SPEAKING' && (
                <button
                  onClick={() => defaultSpeechService.interruptSpeech()}
                  className="px-2 py-0.5 rounded bg-status-warning/20 border border-status-warning/50 text-status-warning font-bold flex items-center gap-1 flex-shrink-0"
                >
                  <Square className="w-2.5 h-2.5" />
                  Interrupt
                </button>
              )}
            </div>
          )}

          {/* MAIN CONTENT BODY */}
          {activeTab === 'capabilities' ? (
            <div className="flex-1 overflow-y-auto p-3 flex flex-col gap-3 text-[11px]">
              <div className="text-[10px] text-ice-muted leading-relaxed">
                Live capability surface discovered from SPECTAR runtime services for <strong>{flightState?.flight_id || 'ACTIVE FLIGHT'}</strong>.
              </div>
              {Object.entries(capabilities).map(([clsName, list]) => (
                <div key={clsName} className="rounded-xl border border-border-hairline/70 bg-space-base/50 p-2.5 flex flex-col gap-1.5">
                  <div className="text-[10px] font-bold tracking-wider text-accent-cyan">
                    {clsName.replace(/_/g, ' ')} ({list.length})
                  </div>
                  {list.map((cap) => (
                    <div key={cap.capability_id} className="p-2 rounded-lg bg-space-elevated/60 border border-border-hairline/40 flex flex-col gap-0.5">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-ice-primary">{cap.title}</span>
                        <span className="text-[9px] px-1.5 py-0.5 rounded bg-space-base border border-border-hairline text-ice-muted uppercase">
                          {cap.availability}
                        </span>
                      </div>
                      <div className="text-[10px] text-ice-muted">{cap.description}</div>
                      <div className="text-[9px] text-ice-muted/80">Source: {cap.data_source}</div>
                    </div>
                  ))}
                </div>
              ))}
            </div>
          ) : (
            <div className="flex-1 overflow-y-auto p-3 flex flex-col gap-3">
              {feed.length === 0 && (
                <div className="p-3 rounded-xl bg-space-base/60 border border-border-hairline/60 text-[11px] text-ice-muted leading-relaxed">
                  <div className="font-bold text-ice-primary mb-1">SPECTAR Ground Station Co-Pilot Ready</div>
                  Ask live questions about sensor readings, documented engine limits, Digital Twin residuals, fault diagnoses,
                  baseline comparisons, or operate simulation replay and views. Say <strong>"Friday"</strong> once armed, use Push-to-Talk, or type below.
                </div>
              )}

              {feed.map((item) => {
                const res = item.result;
                const showEv = Boolean(expandedEvidenceIds[item.id]);
                const isClass3 = res?.permission_class === 'CLASS_3_PROHIBITED';

                return (
                  <div key={item.id} className="flex flex-col gap-1.5 text-xs">
                    {/* User Bubble */}
                    <div className="self-end max-w-[85%] px-3 py-1.5 rounded-xl bg-accent-electric/20 border border-accent-electric/40 text-ice-primary text-[11px]">
                      {item.userText}
                    </div>

                    {/* Assistant Response */}
                    {item.error ? (
                      <div className="p-2.5 rounded-xl bg-status-critical/10 border border-status-critical/40 text-status-critical text-[11px]">
                        {item.error}
                      </div>
                    ) : res ? (
                      <div
                        className={`p-3 rounded-xl border text-[11px] leading-relaxed flex flex-col gap-2 ${
                          isClass3
                            ? 'bg-status-critical/10 border-status-critical/40 text-ice-primary'
                            : 'bg-space-base/80 border-border-hairline/80 text-ice-primary'
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2 text-[9px] text-ice-muted">
                          <span className="font-bold text-accent-cyan uppercase">
                            {res.capability_id || res.intent}
                          </span>
                          <div className="flex items-center gap-1.5">
                            {res.provenance && (
                              <span className="px-1.5 py-0.5 rounded bg-space-elevated border border-border-hairline text-ice-muted">
                                {res.provenance.flight_id} • {res.provenance.operating_mode}
                              </span>
                            )}
                            {res.verification && (
                              <span
                                className={`flex items-center gap-0.5 px-1.5 py-0.5 rounded border ${
                                  res.verification.verified
                                    ? 'border-status-nominal/50 text-status-nominal bg-status-nominal/10'
                                    : 'border-status-warning/50 text-status-warning bg-status-warning/10'
                                }`}
                              >
                                <CheckCircle2 className="w-2.5 h-2.5" />
                                {res.verification.verified ? 'VERIFIED' : 'CHECK'}
                              </span>
                            )}
                          </div>
                        </div>

                        {res.provenance?.context_shifted && (
                          <div className="text-[10px] px-2 py-1 rounded bg-status-warning/10 border border-status-warning/30 text-status-warning flex items-center gap-1">
                            <AlertTriangle className="w-3 h-3 flex-shrink-0" />
                            <span>Context updated: {res.provenance.shift_reasons.join('; ')}</span>
                          </div>
                        )}

                        <p className="text-ice-primary">{res.response_text}</p>

                        {platformCaps.speechSynthesisSupported && (
                          <div className="flex items-center justify-end">
                            <button
                              type="button"
                              onClick={() => defaultSpeechService.speak(res.response_text)}
                              disabled={isMuted}
                              className="text-[10px] px-2 py-0.5 rounded bg-space-elevated/80 hover:bg-space-elevated border border-border-hairline text-accent-cyan disabled:opacity-40 flex items-center gap-1"
                              title="Replay spoken answer"
                            >
                              <Volume2 className="w-3 h-3" />
                              <span>Replay</span>
                            </button>
                          </div>
                        )}

                        {/* Expandable Evidence & Citations Toggle */}
                        {((res.evidence && res.evidence.length > 0) || (res.citations && res.citations.length > 0)) && (
                          <div>
                            <button
                              onClick={() =>
                                setExpandedEvidenceIds((prev) => ({ ...prev, [item.id]: !showEv }))
                              }
                              className="text-[10px] text-accent-cyan hover:underline flex items-center gap-1"
                            >
                              {showEv ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                              <span>Evidence & Citations ({(res.evidence?.length || 0) + (res.citations?.length || 0)})</span>
                            </button>

                            {showEv && (
                              <div className="mt-1.5 p-2 rounded-lg bg-space-elevated/70 border border-border-hairline/60 flex flex-col gap-1.5 text-[10px]">
                                {res.evidence?.map((ev, idx) => (
                                  <div key={idx} className="flex items-center justify-between gap-2 border-b border-border-hairline/40 pb-1 last:border-0 last:pb-0">
                                    <div>
                                      <div className="font-semibold text-ice-primary">{ev.label}</div>
                                      <div className="text-[9px] text-ice-muted">
                                        {ev.origin}/{ev.validity} • {ev.timestamp} • {ev.source}
                                      </div>
                                    </div>
                                    <div className="font-bold text-accent-cyan whitespace-nowrap">
                                      {ev.value} {ev.unit || ''}
                                    </div>
                                  </div>
                                ))}
                                {res.citations && res.citations.length > 0 && (
                                  <div className="text-[9px] text-ice-muted pt-0.5">
                                    Sources: {res.citations.join(' | ')}
                                  </div>
                                )}
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    ) : null}
                  </div>
                );
              })}

              {/* Pending Confirmation Preview Card */}
              {pendingConfirm && (
                <div className="p-3 rounded-xl bg-status-warning/15 border border-status-warning/50 flex flex-col gap-2 text-[11px]">
                  <div className="font-bold text-status-warning flex items-center gap-1.5">
                    <AlertTriangle className="w-4 h-4" />
                    <span>Class 2 Action Preview — Confirmation Required</span>
                  </div>
                  <p className="text-ice-primary">{pendingConfirm.prompt}</p>
                  <div className="flex gap-2">
                    <button
                      onClick={() => handleConfirmDecision(true)}
                      disabled={isBusy}
                      className="flex-1 py-1.5 rounded-lg bg-status-warning hover:bg-status-warning/85 text-space-base font-bold"
                    >
                      Confirm & Execute
                    </button>
                    <button
                      onClick={() => handleConfirmDecision(false)}
                      disabled={isBusy}
                      className="flex-1 py-1.5 rounded-lg bg-space-elevated border border-border-hairline text-ice-muted hover:text-ice-primary"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              )}

              {/* One-Click Reversible Undo Banner */}
              {activeUndo && !pendingConfirm && (
                <div className="px-3 py-1.5 rounded-xl bg-accent-cyan/10 border border-accent-cyan/40 flex items-center justify-between text-[10px]">
                  <span className="text-ice-primary">Reversible action completed</span>
                  <button
                    onClick={() => submitQuery('undo')}
                    disabled={isBusy}
                    className="flex items-center gap-1 px-2 py-0.5 rounded bg-accent-cyan/20 hover:bg-accent-cyan/30 text-accent-cyan font-bold"
                  >
                    <RotateCcw className="w-3 h-3" />
                    <span>{activeUndo.label}</span>
                  </button>
                </div>
              )}

              <div ref={feedEndRef} />
            </div>
          )}

          {/* Voice Deck + Quick Suggestions + Input Footer */}
          <div className="p-3 border-t border-border-hairline/70 bg-space-base/80 flex flex-col gap-2">
            {/* Voice Capture & Cancel Bar */}
            <div className="flex items-center gap-1.5 text-[10px]">
              <button
                onClick={handleArmWake}
                className={`flex-1 py-1.5 px-2 rounded-lg border font-bold flex items-center justify-center gap-1.5 transition-all ${
                  wakeArmed
                    ? 'bg-accent-cyan/20 border-accent-cyan text-accent-cyan'
                    : 'bg-space-elevated border-border-hairline text-ice-muted hover:text-ice-primary'
                }`}
                title='Toggle continuous "Friday" wake-word listener'
              >
                <Radio className="w-3.5 h-3.5" />
                <span>{wakeArmed ? 'Stop "Friday"' : 'Arm "Friday"'}</span>
              </button>

              <button
                onClick={handlePushToTalk}
                className={`flex-1 py-1.5 px-2 rounded-lg border font-bold flex items-center justify-center gap-1.5 transition-all ${
                  voiceState === 'CAPTURING'
                    ? 'bg-status-critical/25 border-status-critical text-status-critical'
                    : 'bg-accent-electric/20 border-accent-electric/50 text-ice-primary hover:bg-accent-electric/30'
                }`}
                title="Capture single spoken command without wake phrase"
              >
                {voiceState === 'CAPTURING' ? <MicOff className="w-3.5 h-3.5" /> : <Mic className="w-3.5 h-3.5" />}
                <span>{voiceState === 'CAPTURING' ? 'Stop PTT' : 'Push-to-Talk'}</span>
              </button>

              {(isBusy || pendingConfirm || voiceState === 'SPEAKING') && (
                <button
                  onClick={handleCancelActive}
                  className="py-1.5 px-2.5 rounded-lg bg-status-critical/15 border border-status-critical/40 text-status-critical font-bold"
                  title="Stop speech / cancel pending action"
                >
                  Stop
                </button>
              )}
            </div>

            {/* Honest Browser Platform Notice */}
            {!platformCaps.continuousWakeSupported && (
              <div className="text-[9px] text-status-warning leading-tight">
                {platformCaps.limitationReason}
              </div>
            )}

            {/* Quick Capability Chips */}
            <div className="flex flex-wrap gap-1">
              {QUICK_PROMPTS.map((q) => (
                <button
                  key={q}
                  onClick={() => submitQuery(q)}
                  disabled={isBusy}
                  className="px-2 py-0.5 rounded text-[9px] bg-space-elevated hover:bg-accent-electric/25 hover:text-accent-cyan text-ice-muted border border-border-hairline/80 transition-colors"
                >
                  {q}
                </button>
              ))}
            </div>

            {/* Text Input Form */}
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (inputText.trim() && !isBusy) {
                  submitQuery(inputText);
                  setInputText('');
                }
              }}
              className="flex gap-1.5"
            >
              <input
                type="text"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                placeholder='Ask SPECTAR or say "Friday..."'
                aria-label="SPECTAR command or question input"
                className="flex-1 bg-space-surface border border-border-hairline rounded-lg px-2.5 py-1.5 text-xs text-ice-primary focus:outline-none focus:border-accent-cyan"
              />
              <button
                type="submit"
                disabled={isBusy || !inputText.trim()}
                className="px-3 py-1.5 bg-accent-electric hover:bg-accent-electric/85 disabled:opacity-40 text-white rounded-lg text-xs font-bold flex items-center gap-1"
                aria-label="Send query to SPECTAR"
              >
                <Send className="w-3.5 h-3.5" />
                <span>Ask</span>
              </button>
            </form>
          </div>
        </section>
      )}
    </div>
  );
};
