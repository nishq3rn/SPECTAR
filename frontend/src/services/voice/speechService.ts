/**
 * Project SPECTAR - Browser Speech Recognition & Wake-Word Lifecycle Service
 * Configured wake command: "Friday" (strictly excludes "Hey SPECTAR", "SPECTAR", "inspector").
 *
 * State Flow:
 * Standby (WAKE_LISTENING) -> Wake detected ("Friday" / ACTIVATED)
 *   -> Listening for command (CAPTURING) -> Processing command (REASONING / EXECUTING)
 *   -> Speaking answer (SPEAKING) -> Standby (WAKE_LISTENING)
 */

import { VoiceLifecycleState } from '../../types/voice';

type SpeechRecognitionType = any;

export interface SpeechPlatformCapabilities {
  speechRecognitionSupported: boolean;
  speechSynthesisSupported: boolean;
  isSecureContext: boolean;
  continuousWakeSupported: boolean;
  limitationReason: string;
}

export interface SpeechLifecycleCallbacks {
  onStateChange?: (state: VoiceLifecycleState, detail?: string) => void;
  onTranscript?: (transcript: string, isFinal: boolean) => void;
  onWakeDetected?: (phrase: string, inlineCommand: string | null, interactionId: string) => void;
  onCommandCaptured?: (commandText: string, dedupeKey: string, interactionId: string) => void;
  onError?: (errorMessage: string) => void;
}

function escapeRegex(raw: string): string {
  return raw.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

/** Pure helper testing strict whole-word wake detection (default: "Friday"). */
export function detectWakePhrase(text: string, wakePhrase = 'Friday'): boolean {
  const cleanWake = (wakePhrase || 'Friday').trim();
  if (!cleanWake || !text) return false;
  const re = new RegExp(`\\b${escapeRegex(cleanWake)}\\b`, 'i');
  return re.test(text);
}

/** Strips everything up to and including the configured wake phrase cleanly. */
export function stripWakePrefix(text: string, wakePhrase = 'Friday'): string {
  const cleanWake = (wakePhrase || 'Friday').trim();
  if (!cleanWake || !text) return text.trim();
  const re = new RegExp(`^.*?\\b${escapeRegex(cleanWake)}\\b[,\\s:;-]*`, 'i');
  return text.replace(re, '').trim();
}

const EXCLUDED_ROBOTIC_VOICES = new Set([
  'Albert',
  'Bad News',
  'Bahh',
  'Bells',
  'Boing',
  'Bubbles',
  'Cellos',
  'Fred',
  'Good News',
  'Jester',
  'Junior',
  'Organ',
  'Ralph',
  'Superstar',
  'Trinoids',
  'Whisper',
  'Wobble',
  'Zarvox',
]);

const PREFERRED_LOCAL_VOICE_NAMES = [
  'Samantha',
  'Ava',
  'Allison',
  'Victoria',
  'Karen',
  'Daniel',
  'Serena',
  'Moira',
  'Rishi',
  'Alex',
  'Tessa',
];

export interface SpeechVoiceDiagnostic {
  lockedVoiceName: string | null;
  lockedVoiceURI: string | null;
  localService: boolean | null;
  lang: string | null;
  rate: number;
  pitch: number;
  voiceCount: number;
}

/** Normalizes technical units & telemetry notation so TTS pronounces them cleanly. */
export function normalizeSpeechText(text: string): string {
  return text
    .replace(/```[\s\S]*?```/g, '')
    .replace(/[#*_`]/g, '')
    .replace(/\bT\+(\d+(?:\.\d+)?)s\b/g, 'T plus $1 seconds')
    .replace(/°C\b/g, ' degrees Celsius')
    .replace(/°F\b/g, ' degrees Fahrenheit')
    .replace(/±/g, ' plus or minus ')
    .replace(/≥/g, ' greater than or equal to ')
    .replace(/≤/g, ' less than or equal to ')
    .replace(/σ\b/g, ' sigma')
    .replace(/→/g, ' to ')
    .replace(/[•·]/g, ', ')
    .replace(/\.{2,}/g, '.')
    .replace(/\s+/g, ' ')
    .trim();
}

/** Splits normalized text cleanly at sentence/clause bounds under Chromium's utterance limit. */
export function splitSpeechChunks(normalizedText: string, maxChars = 180): string[] {
  const clean = normalizedText.trim();
  if (!clean) return [];
  if (clean.length <= maxChars) return [clean];

  const sentences = clean.split(/(?<=[.!?;])\s+/);
  const chunks: string[] = [];
  let current = '';

  const pushWrapped = (piece: string) => {
    let remaining = piece.trim();
    while (remaining.length > maxChars) {
      let splitIdx = remaining.lastIndexOf(', ', maxChars);
      if (splitIdx < Math.floor(maxChars * 0.4)) {
        splitIdx = remaining.lastIndexOf(' ', maxChars);
      }
      if (splitIdx <= 0) splitIdx = maxChars;
      chunks.push(remaining.slice(0, splitIdx).trim());
      remaining = remaining.slice(splitIdx).replace(/^[,\s]+/, '').trim();
    }
    if (remaining) {
      chunks.push(remaining);
    }
  };

  for (const s of sentences) {
    const sentence = s.trim();
    if (!sentence) continue;
    if (sentence.length > maxChars) {
      if (current) {
        chunks.push(current);
        current = '';
      }
      pushWrapped(sentence);
    } else if (!current) {
      current = sentence;
    } else if (current.length + 1 + sentence.length <= maxChars) {
      current = `${current} ${sentence}`;
    } else {
      chunks.push(current);
      current = sentence;
    }
  }
  if (current) {
    chunks.push(current);
  }
  return chunks;
}

/** Deterministically selects one natural English voice (local OS voices preferred over remote cloud voices). */
export function selectStableVoice<T extends { name: string; lang: string; localService?: boolean; voiceURI?: string }>(
  voices: T[],
  lockedVoiceURI?: string | null
): T | null {
  const eligible = (voices || []).filter(
    (v) => v.lang && v.lang.toLowerCase().startsWith('en') && !EXCLUDED_ROBOTIC_VOICES.has(v.name)
  );
  if (!eligible.length) return null;

  if (lockedVoiceURI) {
    const existing = eligible.find((v) => (v.voiceURI || v.name) === lockedVoiceURI);
    if (existing) return existing;
  }

  const scoreVoice = (v: T): number => {
    let score = v.localService === true ? 1000 : 100;
    if (v.lang.toLowerCase() === 'en-us') score += 40;
    if (v.name.includes('Natural') || v.name.includes('Enhanced') || v.name.includes('Premium')) {
      score += 80;
    }
    const prefIdx = PREFERRED_LOCAL_VOICE_NAMES.findIndex((name) => v.name.includes(name));
    if (prefIdx !== -1) {
      score += 200 - prefIdx * 10;
    }
    if (v.name.includes('Google') && v.localService === false) {
      score += 15;
    }
    return score;
  };

  let best = eligible[0];
  let bestScore = scoreVoice(best);
  for (let i = 1; i < eligible.length; i++) {
    const sc = scoreVoice(eligible[i]);
    if (sc > bestScore) {
      best = eligible[i];
      bestScore = sc;
    }
  }
  return best;
}

export class SpeechService {
  private recognition: SpeechRecognitionType | null = null;
  private state: VoiceLifecycleState = 'DISABLED';
  private wakePhrase = 'Friday';
  private wakeArmed = false;
  private pushToTalkActive = false;
  private isActivatedCapture = false;
  private isMuted = false;
  private activeInteractionId = '';
  private sessionId = `sess_${Date.now().toString(36)}`;
  private callbacks: SpeechLifecycleCallbacks = {};

  private restartTimer: number | null = null;
  private captureTimeoutTimer: number | null = null;
  private resumeAfterSpeakTimer: number | null = null;
  private speakWatchdogTimer: number | null = null;
  private recentRestartTimestamps: number[] = [];
  private lastWakeTimestamp = 0;
  private lastSubmittedKey = '';
  private lastSubmittedAt = 0;
  private minValidResultIndex = 0;
  private visibilityListenerBound: (() => void) | null = null;

  // Deterministic TTS playback & anti-overlap state
  private activeSpeakToken = 0;
  private lockedVoiceURI: string | null = null;
  private lockedVoiceLocal: boolean | null = null;
  private currentUtterance: any = null;
  private voicesChangedListenerBound: (() => void) | null = null;
  private lastSpokenText = '';

  constructor(wakePhrase = 'Friday') {
    this.wakePhrase = (wakePhrase || 'Friday').trim();
    this.initRecognition();
    this.initSpeechSynthesis();
    this.bindVisibilityHandler();
  }

  public getWakePhrase(): string {
    return this.wakePhrase;
  }

  public setWakePhrase(phrase: string): void {
    this.wakePhrase = (phrase || 'Friday').trim();
  }

  public getSessionId(): string {
    return this.sessionId;
  }

  public getActiveInteractionId(): string {
    return this.activeInteractionId;
  }

  private nextInteractionId(): string {
    return `int_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 6)}`;
  }

  private logTransition(fromState: VoiceLifecycleState, toState: VoiceLifecycleState, note?: string): void {
    // Diagnostic state-transition log excluding raw audio & secrets
    const tag = this.activeInteractionId || this.sessionId;
    if (typeof console !== 'undefined' && console.debug) {
      console.debug(`[SPECTAR Voice][${tag}] ${fromState} -> ${toState}${note ? ` (${note})` : ''}`);
    }
  }

  private initSpeechSynthesis(): void {
    if (typeof window === 'undefined' || !window.speechSynthesis) return;
    const refreshVoice = () => {
      const voices = window.speechSynthesis.getVoices();
      const chosen = selectStableVoice(voices, this.lockedVoiceURI);
      if (chosen) {
        this.lockedVoiceURI = chosen.voiceURI || chosen.name;
        this.lockedVoiceLocal = Boolean(chosen.localService);
      }
    };
    refreshVoice();
    this.voicesChangedListenerBound = refreshVoice;
    if (typeof window.speechSynthesis.addEventListener === 'function') {
      window.speechSynthesis.addEventListener('voiceschanged', refreshVoice);
    } else if ('onvoiceschanged' in window.speechSynthesis) {
      window.speechSynthesis.onvoiceschanged = refreshVoice;
    }
  }

  private resolveLockedVoice(): any | null {
    if (typeof window === 'undefined' || !window.speechSynthesis) return null;
    const voices = window.speechSynthesis.getVoices();
    const chosen = selectStableVoice(voices, this.lockedVoiceURI);
    if (chosen) {
      this.lockedVoiceURI = chosen.voiceURI || chosen.name;
      this.lockedVoiceLocal = Boolean(chosen.localService);
      return chosen;
    }
    return null;
  }

  public getVoiceDiagnostics(): SpeechVoiceDiagnostic {
    const voices =
      typeof window !== 'undefined' && window.speechSynthesis
        ? window.speechSynthesis.getVoices()
        : [];
    const current = selectStableVoice(voices, this.lockedVoiceURI);
    return {
      lockedVoiceName: current?.name || this.lockedVoiceURI || null,
      lockedVoiceURI: current?.voiceURI || this.lockedVoiceURI || null,
      localService: current ? Boolean(current.localService) : this.lockedVoiceLocal,
      lang: current?.lang || 'en-US',
      rate: 1.0,
      pitch: 1.0,
      voiceCount: voices.length,
    };
  }

  private bindVisibilityHandler(): void {
    if (typeof document === 'undefined') return;
    this.visibilityListenerBound = () => {
      if (document.hidden && (this.wakeArmed || this.pushToTalkActive)) {
        this.isActivatedCapture = false;
        this.stopRecognitionInternal();
        if (this.wakeArmed) {
          this.setState(
            'INTERRUPTED',
            'Background tab suspended microphone wake listening; return to tab to resume.'
          );
        }
      } else if (!document.hidden && this.wakeArmed && !this.isMuted && this.state === 'INTERRUPTED') {
        this.scheduleRestart(250);
      }
    };
    document.addEventListener('visibilitychange', this.visibilityListenerBound);
  }

  private initRecognition(): void {
    if (typeof window === 'undefined') return;
    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (!SpeechRecognition) {
      this.recognition = null;
      return;
    }

    const rec = new SpeechRecognition();
    rec.continuous = true;
    rec.interimResults = true;
    rec.lang = 'en-US';
    rec.maxAlternatives = 1;

    rec.onresult = (event: any) => {
      // Echo & busy guard: discard transcripts during TTS readback, backend execution, or mute
      if (this.state === 'SPEAKING' || this.state === 'REASONING' || this.state === 'EXECUTING' || this.isMuted) {
        return;
      }

      const startIndex = Math.max(event.resultIndex ?? 0, this.minValidResultIndex);
      let interimTranscript = '';
      let finalTranscript = '';
      let highestFinalIdx = -1;

      for (let i = startIndex; i < event.results.length; ++i) {
        const piece = event.results[i][0]?.transcript || '';
        if (event.results[i].isFinal) {
          finalTranscript += ` ${piece}`;
          highestFinalIdx = i;
        } else {
          interimTranscript += ` ${piece}`;
        }
      }

      const finalClean = finalTranscript.trim();
      const interimClean = interimTranscript.trim();
      const currentText = finalClean || interimClean;
      if (!currentText) return;

      this.callbacks.onTranscript?.(currentText, Boolean(finalClean));

      // Mode 1: Push-to-Talk captures one utterance directly without requiring wake phrase
      if (this.pushToTalkActive) {
        this.setState(finalClean ? 'TRANSCRIBING' : 'CAPTURING');
        if (finalClean) {
          if (highestFinalIdx >= 0) this.minValidResultIndex = highestFinalIdx + 1;
          this.pushToTalkActive = false;
          this.stopRecognitionInternal();
          const cleaned = detectWakePhrase(finalClean, this.wakePhrase)
            ? stripWakePrefix(finalClean, this.wakePhrase)
            : finalClean;
          if (!cleaned) {
            // User hit Push-to-Talk and only said "Friday": treat gracefully cleanly
            this.isActivatedCapture = true;
            this.activeInteractionId = this.nextInteractionId();
            this.setState('ACTIVATED', `"${this.wakePhrase}" heard — speak your command.`);
            this.resetCaptureTimeout();
            return;
          }
          if (!this.activeInteractionId) this.activeInteractionId = this.nextInteractionId();
          this.emitCapturedCommand(cleaned);
        }
        return;
      }

      // Mode 2: Passive Wake Listening ("Friday" -> Capture Next Utterance -> Answer -> Standby)
      if (!this.wakeArmed) return;

      // Stage 2B: Already activated by "Friday" -> capture the next utterance as the command!
      if (this.isActivatedCapture) {
        const candidate = detectWakePhrase(currentText, this.wakePhrase)
          ? stripWakePrefix(currentText, this.wakePhrase)
          : currentText;

        this.resetCaptureTimeout();
        if (finalClean) {
          if (highestFinalIdx >= 0) this.minValidResultIndex = highestFinalIdx + 1;
          // Ignore bare accidental repetition of wake word immediately after activation
          if (!candidate) {
            this.setState('ACTIVATED', `"${this.wakePhrase}" active — waiting for your question or command...`);
            return;
          }
          this.clearCaptureTimeout();
          this.isActivatedCapture = false;
          this.setState('TRANSCRIBING');
          this.stopRecognitionInternal();
          this.emitCapturedCommand(candidate);
        } else if (candidate) {
          this.setState('CAPTURING');
        }
        return;
      }

      // Stage 2A: Waiting in standby for exact wake command "Friday"
      if (detectWakePhrase(currentText, this.wakePhrase)) {
        const now = Date.now();
        const afterWake = stripWakePrefix(currentText, this.wakePhrase);

        if (now - this.lastWakeTimestamp > 900) {
          this.lastWakeTimestamp = now;
          this.activeInteractionId = this.nextInteractionId();
          this.isActivatedCapture = true;
          this.setState(afterWake ? 'CAPTURING' : 'ACTIVATED', `"${this.wakePhrase}" detected — listening for command.`);
          this.resetCaptureTimeout();
          this.callbacks.onWakeDetected?.(this.wakePhrase, afterWake || null, this.activeInteractionId);
        }

        // Wait until user actually finalizes a non-empty command!
        if (finalClean) {
          if (highestFinalIdx >= 0) this.minValidResultIndex = highestFinalIdx + 1;
          if (afterWake) {
            // Wake + command spoken together cleanly in one breath ("Friday, what is the current RPM?")
            this.clearCaptureTimeout();
            this.isActivatedCapture = false;
            this.setState('TRANSCRIBING');
            this.stopRecognitionInternal();
            this.emitCapturedCommand(afterWake);
          } else {
            // Standalone "Friday": STAY activated & wait for next utterance (never send empty fake query!)
            this.isActivatedCapture = true;
            this.setState('ACTIVATED', `"${this.wakePhrase}" active — speak your command now.`);
            this.resetCaptureTimeout();
          }
        }
      }
    };

    rec.onerror = (event: any) => {
      const code = event?.error || 'unknown';
      if (code === 'no-speech' || code === 'aborted') {
        return;
      }
      this.isActivatedCapture = false;
      this.pushToTalkActive = false;
      this.clearCaptureTimeout();

      if (code === 'not-allowed' || code === 'service-not-allowed') {
        this.wakeArmed = false;
        this.setState('ERROR', 'Microphone permission denied by browser or OS settings.');
        this.callbacks.onError?.('Microphone access denied. Enable mic permission or use text input.');
        return;
      }
      if (code === 'audio-capture') {
        this.wakeArmed = false;
        this.setState('ERROR', 'No physical microphone input device detected.');
        this.callbacks.onError?.('No microphone hardware detected.');
        return;
      }
      if (code === 'network') {
        this.wakeArmed = false;
        this.setState('ERROR', 'Browser speech recognition service unreachable (network/Chrome STT required).');
        this.callbacks.onError?.(
          'Browser SpeechRecognition cannot reach cloud STT (blocked in Brave or offline). Use Chrome or text input.'
        );
        return;
      }
      this.wakeArmed = false;
      this.setState('ERROR', `Speech error: ${code}`);
      this.callbacks.onError?.(`Speech recognition error (${code}).`);
    };

    rec.onend = () => {
      this.minValidResultIndex = 0;
      if (this.state === 'SPEAKING' || this.state === 'REASONING' || this.state === 'EXECUTING') {
        return; // Do not restart while agent is answering or talking
      }
      if (this.wakeArmed && !this.isMuted && !(typeof document !== 'undefined' && document.hidden)) {
        if (this.restartTimer === null) {
          this.scheduleRestart(350);
        }
      } else if (!this.wakeArmed && !this.pushToTalkActive && this.state !== 'ERROR' && this.state !== 'INTERRUPTED') {
        this.setState(this.isMuted ? 'MUTED' : 'DISABLED');
      }
    };

    this.recognition = rec;
  }

  private emitCapturedCommand(commandText: string): void {
    const trimmed = commandText.trim();
    if (!trimmed) return;
    const now = Date.now();
    const interactionId = this.activeInteractionId || this.nextInteractionId();
    const dedupeKey = `${interactionId}::${trimmed.toLowerCase()}`;
    if (this.lastSubmittedKey === dedupeKey && now - this.lastSubmittedAt < 2500) {
      return;
    }
    this.lastSubmittedKey = dedupeKey;
    this.lastSubmittedAt = now;
    this.setState('REASONING', 'Processing command...');
    this.callbacks.onCommandCaptured?.(trimmed, dedupeKey, interactionId);
  }

  private clearRestartTimer(): void {
    if (this.restartTimer !== null) {
      window.clearTimeout(this.restartTimer);
      this.restartTimer = null;
    }
  }

  private clearCaptureTimeout(): void {
    if (this.captureTimeoutTimer !== null) {
      window.clearTimeout(this.captureTimeoutTimer);
      this.captureTimeoutTimer = null;
    }
  }

  private clearCurrentUtterance(): void {
    if (this.currentUtterance) {
      this.currentUtterance.onend = null;
      this.currentUtterance.onerror = null;
      this.currentUtterance = null;
    }
  }

  private clearSpeakWatchdog(): void {
    if (this.speakWatchdogTimer !== null) {
      window.clearTimeout(this.speakWatchdogTimer);
      this.speakWatchdogTimer = null;
    }
  }

  private resetCaptureTimeout(): void {
    this.clearCaptureTimeout();
    this.captureTimeoutTimer = window.setTimeout(() => {
      if (this.isActivatedCapture) {
        this.isActivatedCapture = false;
        const msg = `Listening timed out after "${this.wakePhrase}"; returned to standby.`;
        if (this.wakeArmed && !this.isMuted) {
          this.setState('WAKE_LISTENING', msg);
        } else {
          this.setState(this.isMuted ? 'MUTED' : 'DISABLED', msg);
        }
      }
    }, 12000);
  }

  private scheduleRestart(delayMs: number): void {
    this.clearRestartTimer();
    if (!this.recognition || !this.wakeArmed || this.isMuted) return;

    const now = Date.now();
    this.recentRestartTimestamps = this.recentRestartTimestamps.filter((t) => now - t < 6000);
    if (this.recentRestartTimestamps.length >= 6) {
      this.wakeArmed = false;
      this.isActivatedCapture = false;
      this.setState('ERROR', 'Wake listening stopped due to repeated browser microphone restarts.');
      this.callbacks.onError?.('Microphone listener restarted too many times; use Push-to-Talk or text.');
      return;
    }

    this.restartTimer = window.setTimeout(() => {
      this.restartTimer = null;
      if (!this.wakeArmed || this.isMuted || this.state === 'SPEAKING' || this.state === 'REASONING' || this.state === 'EXECUTING') {
        return;
      }
      this.recentRestartTimestamps.push(Date.now());
      this.startRecognitionInternal(this.isActivatedCapture ? 'ACTIVATED' : 'WAKE_LISTENING');
    }, delayMs);
  }

  private startRecognitionInternal(nextState: VoiceLifecycleState): boolean {
    if (!this.recognition) return false;
    try {
      this.minValidResultIndex = 0;
      this.recognition.start();
      this.setState(nextState);
      return true;
    } catch (e: any) {
      if (e?.name === 'InvalidStateError') {
        this.setState(nextState);
        return true;
      }
      this.setState('ERROR', e?.message || 'Unable to start speech recognition.');
      this.callbacks.onError?.(e?.message || 'Failed to start microphone listener.');
      return false;
    }
  }

  private stopRecognitionInternal(): void {
    this.clearRestartTimer();
    this.clearCaptureTimeout();
    if (this.recognition) {
      try {
        this.recognition.stop();
      } catch {
        // Ignore if already stopped
      }
    }
  }

  private setState(next: VoiceLifecycleState, detail?: string): void {
    if (this.state !== next) {
      this.logTransition(this.state, next, detail);
    }
    this.state = next;
    this.callbacks.onStateChange?.(next, detail);
  }

  public getState(): VoiceLifecycleState {
    return this.state;
  }

  public isWakeArmed(): boolean {
    return this.wakeArmed;
  }

  public getPlatformCapabilities(): SpeechPlatformCapabilities {
    const recSupported = this.recognition !== null;
    const ttsSupported = typeof window !== 'undefined' && 'speechSynthesis' in window;
    const secure = typeof window !== 'undefined' ? Boolean(window.isSecureContext) : false;

    let reason = '';
    if (!recSupported) {
      reason = 'Browser Web Speech Recognition API is not available in this browser (use Chrome/Safari or text input).';
    } else if (!secure) {
      reason = 'Microphone wake listening requires a secure context (http://localhost, http://127.0.0.1, or HTTPS).';
    } else {
      reason = 'Uses browser Web Speech API when opted-in (Chrome requires connectivity to browser STT; zero raw audio saved by SPECTAR).';
    }

    return {
      speechRecognitionSupported: recSupported,
      speechSynthesisSupported: ttsSupported,
      isSecureContext: secure,
      continuousWakeSupported: recSupported && secure,
      limitationReason: reason,
    };
  }

  public setCallbacks(cbs: SpeechLifecycleCallbacks): void {
    this.callbacks = { ...this.callbacks, ...cbs };
  }

  public async enableWakeListening(): Promise<boolean> {
    const caps = this.getPlatformCapabilities();
    if (!caps.speechRecognitionSupported || !caps.isSecureContext) {
      this.setState('ERROR', caps.limitationReason);
      this.callbacks.onError?.(caps.limitationReason);
      return false;
    }
    this.setState('PERMISSION_PENDING');
    if (typeof navigator !== 'undefined' && navigator.mediaDevices?.getUserMedia) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        stream.getTracks().forEach((track) => track.stop());
      } catch (err: any) {
        this.wakeArmed = false;
        this.setState('ERROR', 'Microphone permission denied or unavailable.');
        this.callbacks.onError?.(err?.message || 'Microphone permission denied.');
        return false;
      }
    }

    this.wakeArmed = true;
    this.pushToTalkActive = false;
    this.isActivatedCapture = false;
    this.isMuted = false;
    return this.startRecognitionInternal('WAKE_LISTENING');
  }

  public disableWakeListening(): void {
    this.wakeArmed = false;
    this.pushToTalkActive = false;
    this.isActivatedCapture = false;
    this.stopRecognitionInternal();
    this.setState(this.isMuted ? 'MUTED' : 'DISABLED');
  }

  public startPushToTalk(): boolean {
    const caps = this.getPlatformCapabilities();
    if (!caps.speechRecognitionSupported || !caps.isSecureContext) {
      this.setState('ERROR', caps.limitationReason);
      this.callbacks.onError?.(caps.limitationReason);
      return false;
    }
    this.activeInteractionId = this.nextInteractionId();
    this.pushToTalkActive = true;
    this.isActivatedCapture = false;
    this.cancelSpeech(false);
    return this.startRecognitionInternal('CAPTURING');
  }

  public stopPushToTalk(): void {
    this.pushToTalkActive = false;
    this.isActivatedCapture = false;
    if (!this.wakeArmed) {
      this.stopRecognitionInternal();
      this.setState(this.isMuted ? 'MUTED' : 'DISABLED');
    } else {
      this.startRecognitionInternal('WAKE_LISTENING');
    }
  }

  public markReasoning(executing = false): void {
    this.setState(executing ? 'EXECUTING' : 'REASONING');
  }

  public notifyIdleAfterTurn(): void {
    if (this.state === 'SPEAKING') return;
    this.isActivatedCapture = false;
    this.pushToTalkActive = false;
    if (this.wakeArmed && !this.isMuted) {
      this.startRecognitionInternal('WAKE_LISTENING');
    } else {
      this.setState(this.isMuted ? 'MUTED' : 'DISABLED');
    }
  }

  public speak(text: string, onEnd?: () => void): void {
    const speakToken = ++this.activeSpeakToken;

    if (this.isMuted) {
      this.notifyIdleAfterTurn();
      onEnd?.();
      return;
    }

    if (
      typeof window === 'undefined' ||
      !window.speechSynthesis ||
      typeof SpeechSynthesisUtterance === 'undefined'
    ) {
      const msg = 'Speech output unavailable in this browser; response shown in text.';
      this.callbacks.onError?.(msg);
      this.notifyIdleAfterTurn();
      onEnd?.();
      return;
    }

    this.lastSpokenText = text;
    // Set SPEAKING state BEFORE stopping SpeechRecognition to block async onend echo races
    this.setState('SPEAKING');
    if (this.resumeAfterSpeakTimer !== null) {
      window.clearTimeout(this.resumeAfterSpeakTimer);
      this.resumeAfterSpeakTimer = null;
    }
    this.clearSpeakWatchdog();
    this.clearCurrentUtterance();
    this.stopRecognitionInternal();
    window.speechSynthesis.cancel();

    const normalized = normalizeSpeechText(text);
    const chunks = splitSpeechChunks(normalized, 180);

    if (chunks.length === 0) {
      this.state = this.isMuted ? 'MUTED' : 'INTERRUPTED';
      this.notifyIdleAfterTurn();
      onEnd?.();
      return;
    }

    // Lock one single voice for ALL chunks of this utterance so voices never switch mid-response
    const lockedVoice = this.resolveLockedVoice();
    const lockedLang = lockedVoice?.lang || 'en-US';

    let settled = false;
    const finishSpeaking = (guardToken: number) => {
      if (settled || guardToken !== this.activeSpeakToken) return;
      settled = true;
      this.clearSpeakWatchdog();
      this.clearCurrentUtterance();
      if (this.resumeAfterSpeakTimer !== null) {
        window.clearTimeout(this.resumeAfterSpeakTimer);
      }
      // 400ms acoustic echo guard before re-opening mic in standby
      this.resumeAfterSpeakTimer = window.setTimeout(() => {
        this.resumeAfterSpeakTimer = null;
        if (guardToken !== this.activeSpeakToken) return;
        this.isActivatedCapture = false;
        this.pushToTalkActive = false;
        if (this.wakeArmed && !this.isMuted) {
          this.startRecognitionInternal('WAKE_LISTENING');
        } else {
          this.setState(this.isMuted ? 'MUTED' : 'DISABLED');
        }
        onEnd?.();
      }, 400);
    };

    const speakChunk = (chunkIdx: number) => {
      if (speakToken !== this.activeSpeakToken || this.isMuted) return;
      if (chunkIdx >= chunks.length) {
        finishSpeaking(speakToken);
        return;
      }

      const chunkText = chunks[chunkIdx];
      const utterance = new SpeechSynthesisUtterance(chunkText);
      utterance.rate = 1.0;
      utterance.pitch = 1.0;
      utterance.volume = 1.0;
      utterance.lang = lockedLang;
      if (lockedVoice) {
        utterance.voice = lockedVoice;
      }

      // Hold strong reference to prevent Chromium GC from dropping onend callbacks mid-utterance
      this.clearCurrentUtterance();
      this.currentUtterance = utterance;

      this.clearSpeakWatchdog();
      const maxChunkMs = Math.min(18000, Math.max(4000, chunkText.length * 105));
      this.speakWatchdogTimer = window.setTimeout(() => {
        if (speakToken !== this.activeSpeakToken) return;
        if (typeof console !== 'undefined' && console.warn) {
          console.warn(`[SPECTAR Voice] Speech chunk ${chunkIdx + 1}/${chunks.length} timed out cleanly.`);
        }
        window.speechSynthesis.cancel();
        finishSpeaking(speakToken);
      }, maxChunkMs);

      utterance.onend = () => {
        if (speakToken !== this.activeSpeakToken) return;
        this.clearSpeakWatchdog();
        if (chunkIdx + 1 < chunks.length) {
          speakChunk(chunkIdx + 1);
        } else {
          finishSpeaking(speakToken);
        }
      };

      utterance.onerror = (ev: any) => {
        if (speakToken !== this.activeSpeakToken) return;
        this.clearSpeakWatchdog();
        this.clearCurrentUtterance();
        const errCode = String(ev?.error || 'synthesis-failed');
        if (errCode === 'canceled' || errCode === 'interrupted') {
          finishSpeaking(speakToken);
          return;
        }
        // Fail the remaining chunks cleanly with a clear error rather than mixing voices midway
        const cleanupToken = ++this.activeSpeakToken;
        window.speechSynthesis.cancel();
        const errMsg =
          errCode === 'not-allowed'
            ? 'Browser blocked automatic audio playback; tap Replay on any message to listen.'
            : `Voice playback interrupted (${errCode}); tap Replay or read response text.`;
        this.callbacks.onError?.(errMsg);
        finishSpeaking(cleanupToken);
      };

      window.speechSynthesis.speak(utterance);
    };

    speakChunk(0);
  }

  public replayLastResponse(): boolean {
    if (!this.lastSpokenText || this.isMuted) return false;
    this.speak(this.lastSpokenText);
    return true;
  }

  public interruptSpeech(): void {
    ++this.activeSpeakToken;
    this.clearSpeakWatchdog();
    this.clearCurrentUtterance();
    this.isActivatedCapture = false;
    this.pushToTalkActive = false;
    if (typeof window !== 'undefined' && window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
    if (this.resumeAfterSpeakTimer !== null) {
      window.clearTimeout(this.resumeAfterSpeakTimer);
      this.resumeAfterSpeakTimer = null;
    }
    if (this.wakeArmed && !this.isMuted) {
      this.setState('INTERRUPTED');
      this.scheduleRestart(250);
    } else {
      this.setState(this.isMuted ? 'MUTED' : 'INTERRUPTED');
    }
  }

  public cancelSpeech(resetToIdle = false): void {
    ++this.activeSpeakToken;
    this.clearSpeakWatchdog();
    this.clearCurrentUtterance();
    if (this.resumeAfterSpeakTimer !== null) {
      window.clearTimeout(this.resumeAfterSpeakTimer);
      this.resumeAfterSpeakTimer = null;
    }
    if (typeof window !== 'undefined' && window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
    if (resetToIdle && this.state === 'SPEAKING') {
      this.isActivatedCapture = false;
      this.pushToTalkActive = false;
      if (this.wakeArmed && !this.isMuted) {
        this.startRecognitionInternal('WAKE_LISTENING');
      } else {
        this.setState(this.isMuted ? 'MUTED' : 'DISABLED');
      }
    }
  }

  public setMuted(muted: boolean): boolean {
    this.isMuted = muted;
    if (muted) {
      this.isActivatedCapture = false;
      this.pushToTalkActive = false;
      this.cancelSpeech();
      this.stopRecognitionInternal();
      this.setState('MUTED');
    } else {
      if (this.wakeArmed) {
        this.startRecognitionInternal('WAKE_LISTENING');
      } else {
        this.setState('DISABLED');
      }
    }
    return this.isMuted;
  }

  public toggleMute(): boolean {
    return this.setMuted(!this.isMuted);
  }

  public getIsMuted(): boolean {
    return this.isMuted;
  }

  public dispose(): void {
    ++this.activeSpeakToken;
    this.wakeArmed = false;
    this.pushToTalkActive = false;
    this.isActivatedCapture = false;
    this.clearCurrentUtterance();
    this.clearRestartTimer();
    this.clearCaptureTimeout();
    this.clearSpeakWatchdog();
    if (this.resumeAfterSpeakTimer !== null) {
      window.clearTimeout(this.resumeAfterSpeakTimer);
      this.resumeAfterSpeakTimer = null;
    }
    this.stopRecognitionInternal();
    this.cancelSpeech(false);
    if (this.visibilityListenerBound && typeof document !== 'undefined') {
      document.removeEventListener('visibilitychange', this.visibilityListenerBound);
      this.visibilityListenerBound = null;
    }
    if (
      this.voicesChangedListenerBound &&
      typeof window !== 'undefined' &&
      window.speechSynthesis
    ) {
      if (typeof window.speechSynthesis.removeEventListener === 'function') {
        window.speechSynthesis.removeEventListener('voiceschanged', this.voicesChangedListenerBound);
      } else if (window.speechSynthesis.onvoiceschanged === this.voicesChangedListenerBound) {
        window.speechSynthesis.onvoiceschanged = null;
      }
      this.voicesChangedListenerBound = null;
    }
    if (this.recognition) {
      this.recognition.onresult = null;
      this.recognition.onerror = null;
      this.recognition.onend = null;
    }
  }
}

export const defaultSpeechService = new SpeechService('Friday');
