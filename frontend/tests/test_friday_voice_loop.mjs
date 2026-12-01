/**
 * SPECTAR Frontend SpeechService State-Machine Verification (Friday Wake & Echo Control)
 * Exercises the actual SpeechService TypeScript implementation using mocked Web Speech APIs.
 */

import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import esbuild from '../node_modules/esbuild/lib/main.js';

const tmpOut = path.join(os.tmpdir(), 'spectar_speech_test.mjs');
await esbuild.build({
  entryPoints: [path.resolve('frontend/src/services/voice/speechService.ts')],
  outfile: tmpOut,
  bundle: true,
  format: 'esm',
  platform: 'browser',
});

// Setup mocked browser Web Speech & window environment before importing SpeechService
let lastRecognitionInstance = null;
let lastUtterance = null;
let spokenUtterances = [];
let cancelCalls = 0;
let micShouldDeny = false;
let mockVoices = [
  { lang: 'en-US', name: 'Fred', localService: true, voiceURI: 'Fred' },
  { lang: 'en-US', name: 'Google US English', localService: false, voiceURI: 'Google US English' },
  { lang: 'en-US', name: 'Samantha', localService: true, voiceURI: 'Samantha' },
  { lang: 'en-GB', name: 'Daniel', localService: true, voiceURI: 'Daniel' },
];
let voiceChangeListeners = [];

class MockSpeechRecognition {
  constructor() {
    this.continuous = false;
    this.interimResults = false;
    this.lang = '';
    this.maxAlternatives = 1;
    this.started = false;
    this.onresult = null;
    this.onerror = null;
    this.onend = null;
    lastRecognitionInstance = this;
  }
  start() {
    this.started = true;
  }
  stop() {
    this.started = false;
    // Simulate async browser onend slightly after stop()
    setTimeout(() => this.onend && this.onend(), 10);
  }
  emitTranscript(text, isFinal, idx = 0) {
    if (!this.onresult) return;
    const results = [];
    for (let i = 0; i <= idx; i++) {
      const item = [{ transcript: i === idx ? text : 'prev' }];
      item.isFinal = i === idx ? isFinal : true;
      results.push(item);
    }
    this.onresult({ resultIndex: idx, results });
  }
}

globalThis.window = {
  SpeechRecognition: MockSpeechRecognition,
  isSecureContext: true,
  setTimeout: globalThis.setTimeout.bind(globalThis),
  clearTimeout: globalThis.clearTimeout.bind(globalThis),
  speechSynthesis: {
    getVoices: () => mockVoices,
    addEventListener: (ev, cb) => {
      if (ev === 'voiceschanged') voiceChangeListeners.push(cb);
    },
    removeEventListener: (ev, cb) => {
      if (ev === 'voiceschanged') voiceChangeListeners = voiceChangeListeners.filter((x) => x !== cb);
    },
    speak: (utt) => {
      lastUtterance = utt;
      spokenUtterances.push(utt);
    },
    cancel: () => {
      cancelCalls += 1;
    },
  },
};
globalThis.SpeechSynthesisUtterance = class {
  constructor(text) {
    this.text = text;
    this.voice = null;
    this.lang = '';
    this.rate = 1;
    this.pitch = 1;
    this.volume = 1;
    this.onend = null;
    this.onerror = null;
  }
};
Object.defineProperty(globalThis, 'navigator', {
  value: {
    mediaDevices: {
      getUserMedia: async () => {
        if (micShouldDeny) throw new Error('Permission dismissed');
        return { getTracks: () => [{ stop: () => {} }] };
      },
    },
  },
  configurable: true,
});

const {
  SpeechService,
  detectWakePhrase,
  stripWakePrefix,
  selectStableVoice,
  normalizeSpeechText,
  splitSpeechChunks,
} = await import(pathToFileURL(tmpOut).href);

try {
  console.log('================================================================');
  console.log('SPECTAR FRIDAY WAKE-WORD & VOICE STATE-MACHINE TESTS');
  console.log('================================================================');

  // 1. Unit checks on wake phrase matching boundaries
  assert.equal(detectWakePhrase('Friday', 'Friday'), true);
  assert.equal(detectWakePhrase('Friday, what is the RPM?', 'Friday'), true);
  assert.equal(detectWakePhrase('Hey SPECTAR', 'Friday'), false);
  assert.equal(detectWakePhrase('SPECTAR what is engine health', 'Friday'), false);
  assert.equal(detectWakePhrase('inspector', 'Friday'), false);
  assert.equal(detectWakePhrase('in spector mode', 'Friday'), false);
  assert.equal(stripWakePrefix('Friday, what is my engine health?', 'Friday'), 'what is my engine health?');
  assert.equal(stripWakePrefix('Friday', 'Friday'), '');
  console.log('  [PASS] Strict wake matching ("Friday" only; rejects "Hey SPECTAR" & "inspector")');

  const states = [];
  const wakes = [];
  const commands = [];
  const errors = [];

  const svc = new SpeechService('Friday');
  svc.setCallbacks({
    onStateChange: (s) => states.push(s),
    onWakeDetected: (p, inline, id) => wakes.push({ p, inline, id }),
    onCommandCaptured: (cmd, key, id) => commands.push({ cmd, key, id }),
    onError: (e) => errors.push(e),
  });

  // 2. Arm wake listening cleanly
  const armed = await svc.enableWakeListening();
  assert.equal(armed, true);
  assert.equal(svc.getState(), 'WAKE_LISTENING');

  // 3. Reject "Hey SPECTAR" and "inspector" while in Standby
  lastRecognitionInstance.emitTranscript('Hey SPECTAR', true, 0);
  lastRecognitionInstance.emitTranscript('inspector', true, 1);
  assert.equal(svc.getState(), 'WAKE_LISTENING');
  assert.equal(wakes.length, 0);
  assert.equal(commands.length, 0);
  console.log('  [PASS] Ignored non-wake utterances ("Hey SPECTAR", "inspector") in standby');

  // 4. Say solo "Friday" -> activates command listening, MUST NOT send fake command or Engine Health!
  lastRecognitionInstance.emitTranscript('Friday', false, 2);
  lastRecognitionInstance.emitTranscript('Friday', true, 2);
  assert.equal(wakes.length, 1);
  assert.equal(svc.getState(), 'ACTIVATED');
  assert.equal(commands.length, 0, 'Solo wake phrase must wait for command instead of sending default!');

  // 5. Next utterance captures the actual command ("What is my engine health?") once only
  lastRecognitionInstance.emitTranscript('What is my', false, 3);
  assert.equal(svc.getState(), 'CAPTURING');
  lastRecognitionInstance.emitTranscript('What is my engine health?', true, 3);
  // Duplicate final emission guard check:
  lastRecognitionInstance.emitTranscript('What is my engine health?', true, 3);
  assert.equal(commands.length, 1);
  assert.equal(commands[0].cmd, 'What is my engine health?');
  assert.equal(commands[0].id, wakes[0].id, 'Wake and captured command share interactionId');
  assert.equal(svc.getState(), 'REASONING');
  console.log('  [PASS] Two-stage flow: Standby -> "Friday" -> Listening -> Captures exact command once');

  // 6. Simulate speaking answer & verify TTS echo immunity + auto-return to Standby
  svc.speak('Engine health is 69.5 out of 100.');
  assert.equal(svc.getState(), 'SPEAKING');
  // Echo arrives while speaking -> MUST be ignored
  lastRecognitionInstance.emitTranscript('Friday what is engine health', true, 4);
  assert.equal(commands.length, 1);
  // Finish TTS playback & wait for echo-guard window
  lastUtterance.onend();
  await new Promise((r) => setTimeout(r, 460));
  assert.equal(svc.getState(), 'WAKE_LISTENING', 'Must return cleanly to standby after speaking');
  console.log('  [PASS] TTS echo blocked during speech & auto-returned to Standby (WAKE_LISTENING)');

  // 7. Second turn with different question spoken inline ("Friday, what is the current RPM?")
  await new Promise((r) => setTimeout(r, 950)); // Wait past wake cooldown
  lastRecognitionInstance.emitTranscript('Friday, what is the current RPM?', true, 0);
  assert.equal(commands.length, 2);
  assert.equal(commands[1].cmd, 'what is the current RPM?');
  console.log('  [PASS] Second turn distinct command captured cleanly after returning to standby');

  // 8. Interrupt & cancel cleanly return without getting stuck
  svc.speak('Long explanation text');
  assert.equal(svc.getState(), 'SPEAKING');
  svc.interruptSpeech();
  assert.equal(svc.getState(), 'INTERRUPTED');
  await new Promise((r) => setTimeout(r, 320));
  assert.equal(svc.getState(), 'WAKE_LISTENING');

  // 9. Voice consistency, chunking, rate/pitch stability, stale-callback isolation, error clarity & replay
  const picked = selectStableVoice(mockVoices);
  assert.equal(picked.name, 'Samantha', 'Must prefer local high-clarity OS voice over remote Google/robotic voices');
  const noRobotic = selectStableVoice([
    { lang: 'en-US', name: 'Fred', localService: true, voiceURI: 'Fred' },
    { lang: 'en-US', name: 'Zarvox', localService: true, voiceURI: 'Zarvox' },
  ]);
  assert.equal(noRobotic, null, 'Must never select novelty robotic macOS voices');

  const norm = normalizeSpeechText('At T+38.0s, CHT is 162.4°C (±1.5°C).');
  assert.equal(norm.includes('degrees Celsius'), true);
  assert.equal(norm.includes('T plus 38.0 seconds'), true);
  assert.equal(norm.includes('plus or minus'), true);

  const longParagraph =
    'Engine Health Index is 84.2 out of 100 at T+42.0s. ' +
    'Cylinder head temperature is 168.5°C, well within certified limits of 215°C. ' +
    'Oil pressure is 4.1 bar and fuel flow is 11.2 lph. ' +
    'Digital Twin residuals remain nominal across all measured channels.';
  const chunks = splitSpeechChunks(normalizeSpeechText(longParagraph), 180);
  assert.equal(chunks.length >= 2, true, 'Long response should be chunked safely under Chromium limits');
  assert.equal(chunks.every((c) => c.length <= 180), true);

  spokenUtterances = [];
  const finishProm = new Promise((res) => svc.speak(longParagraph, res));
  assert.equal(spokenUtterances.length, 1);
  // Inject remote voice into voiceschanged mid-utterance — MUST NOT switch voice mid-response!
  mockVoices = [
    { lang: 'en-US', name: 'Google US English', localService: false, voiceURI: 'Google US English' },
    { lang: 'en-US', name: 'Samantha', localService: true, voiceURI: 'Samantha' },
  ];
  voiceChangeListeners.forEach((cb) => cb());
  spokenUtterances[0].onend();
  if (spokenUtterances.length > 1) {
    spokenUtterances[1].onend();
  }
  if (spokenUtterances.length > 2) {
    spokenUtterances[2].onend();
  }
  await finishProm;
  assert.equal(
    spokenUtterances.every(
      (u) => u.voice && u.voice.voiceURI === 'Samantha' && u.rate === 1.0 && u.pitch === 1.0
    ),
    true,
    'Every chunk in a spoken response must keep the exact same locked natural voice, rate=1.0, pitch=1.0'
  );

  // Stale callback isolation test: speak A -> immediately speak B -> A's delayed onend MUST NOT cancel/finish B
  spokenUtterances = [];
  svc.speak('First obsolete response');
  const uttA = spokenUtterances[0];
  const staleOnendA = uttA.onend;
  svc.speak('Second authoritative response');
  const uttB = spokenUtterances[1];
  assert.equal(uttA.onend, null, 'clearCurrentUtterance detaches prior utterance listeners on new speech');
  staleOnendA(); // stale captured browser callback from cancelled A
  assert.equal(svc.getState(), 'SPEAKING', 'Stale callback from cancelled utterance A must not affect active B');
  uttB.onend();
  await new Promise((r) => setTimeout(r, 460));
  assert.equal(svc.getState(), 'WAKE_LISTENING');

  // Error handling: real synthesis error (e.g. not-allowed) stops remaining chunks cleanly without mixing voices
  const errCountBefore = errors.length;
  spokenUtterances = [];
  svc.speak(longParagraph);
  spokenUtterances[0].onerror({ error: 'not-allowed' });
  assert.equal(errors.length, errCountBefore + 1);
  assert.equal(spokenUtterances.length, 1, 'Remaining chunks must abort cleanly on synthesis error');
  await new Promise((r) => setTimeout(r, 460));
  assert.equal(svc.getState(), 'WAKE_LISTENING');

  // Replay last response works cleanly
  spokenUtterances = [];
  assert.equal(svc.replayLastResponse(), true);
  assert.equal(spokenUtterances.length, 1);
  svc.cancelSpeech(true);
  await new Promise((r) => setTimeout(r, 460));
  assert.equal(svc.getState(), 'WAKE_LISTENING');
  console.log('  [PASS] Voice lock (local OS preferred), chunking, stale-token isolation, error reporting & replay verified');

  // 10. Error recovery: recognition network & mic permission denial do not stick in listening
  lastRecognitionInstance.onerror({ error: 'network' });
  assert.equal(svc.getState(), 'ERROR');
  assert.equal(svc.isWakeArmed(), false);

  micShouldDeny = true;
  const deniedOk = await svc.enableWakeListening();
  assert.equal(deniedOk, false);
  assert.equal(svc.getState(), 'ERROR');
  assert.equal(svc.isWakeArmed(), false);

  svc.dispose();
  console.log('  [PASS] Interruption, network error, permission denial & dispose verified');
  console.log('ALL FRONTEND FRIDAY VOICE LOOP TESTS PASSED!');
} finally {
  if (fs.existsSync(tmpOut)) fs.unlinkSync(tmpOut);
}
