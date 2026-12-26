// Suara interviewer untuk demo UI memakai speechSynthesis bawaan browser.
// Produksi memakai ElevenLabs (K-34) lewat backend. Jika browser tidak punya suara
// (misalnya browser headless saat tes otomatis), mulut tetap bergerak memakai jadwal waktu.
import type { InterviewerId } from "./catalog";

export interface SpeakHandlers {
  onWord: (wordIndex: number, word: string, durationMs: number) => void;
  onEnd: () => void;
}

export interface SpeakOptions {
  voice: InterviewerId;
  muted: boolean;
  rate?: number;
}

function wordDuration(word: string, rate: number) {
  return (110 + word.length * 62) / rate;
}

function pickVoice(id: InterviewerId): SpeechSynthesisVoice | undefined {
  if (!("speechSynthesis" in window)) return undefined;
  const voices = speechSynthesis.getVoices().filter((v) => v.lang.toLowerCase().startsWith("en"));
  const female = /(female|samantha|zira|jenny|aria|ava|serena|karen|moira|susan|google us english)/i;
  const male = /(male|daniel|david|guy|alex|fred|george|ryan|google uk english male)/i;
  const want = id === "bella" ? female : male;
  return voices.find((v) => want.test(v.name)) ?? voices[0];
}

/** Chrome mengisi daftar suara belakangan. Ditunggu sekali saja, supaya kalimat pertama tidak bisu. */
let voicesReady = !("speechSynthesis" in window);
function whenVoicesReady(run: () => void): () => void {
  if (voicesReady || speechSynthesis.getVoices().length) {
    voicesReady = true;
    run();
    return () => undefined;
  }
  let done = false;
  const go = () => {
    if (done) return;
    done = true;
    voicesReady = true;
    clearTimeout(timer);
    speechSynthesis.removeEventListener("voiceschanged", go);
    run();
  };
  const timer = window.setTimeout(go, 800);
  speechSynthesis.addEventListener("voiceschanged", go);
  return () => {
    done = true;
    clearTimeout(timer);
    speechSynthesis.removeEventListener("voiceschanged", go);
  };
}

/** Pengali kecepatan dari localStorage "ib.voiceRate" (0,5 sampai 10). Dipakai tes otomatis agar sesi lebih cepat. */
function rateMultiplier(): number {
  const v = Number(localStorage.getItem("ib.voiceRate"));
  return Number.isFinite(v) && v > 0 ? Math.min(10, Math.max(0.5, v)) : 1;
}

export interface Speech {
  cancel: () => void;
  /** Membisukan di tengah kalimat. Gerak mulut dan subtitle tetap berjalan sampai kalimat selesai. */
  mute: () => void;
}

export function speak(text: string, opts: SpeakOptions, h: SpeakHandlers): Speech {
  const rate = (opts.rate ?? 1) * rateMultiplier();
  const words = text.split(/\s+/).filter(Boolean);
  const durations = words.map((w) => wordDuration(w, rate));
  const total = durations.reduce((a, b) => a + b, 0);
  const timers: number[] = [];
  let finished = false;
  let usingTimers = false;
  let detached = false; // suara browser tidak lagi menentukan jalannya kalimat
  let word = 0;
  let stopWaiting = () => undefined as void;

  const later = (fn: () => void, ms: number) => timers.push(window.setTimeout(() => !finished && fn(), ms));
  const finish = () => {
    if (finished) return;
    finished = true;
    timers.forEach(clearTimeout);
    h.onEnd();
  };
  const onWord = (i: number) => {
    word = i;
    h.onWord(i, words[i], durations[i]);
  };
  const runTimers = (from: number, endByTimer = true) => {
    if (usingTimers || finished) return;
    usingTimers = true;
    let t = 0;
    for (let i = from; i < words.length; i++) {
      later(() => onWord(i), t);
      t += durations[i];
    }
    if (endByTimer) later(finish, t + 250);
  };

  const begin = () => {
    if (finished || detached) return;
    const voice = pickVoice(opts.voice);
    if (!voice) {
      detached = true;
      runTimers(0);
      return;
    }
    // Petakan indeks karakter ke indeks kata untuk event boundary.
    const starts: number[] = [];
    let pos = 0;
    for (const w of words) {
      const at = text.indexOf(w, pos);
      starts.push(at);
      pos = at + w.length;
    }
    const u = new SpeechSynthesisUtterance(text);
    u.voice = voice;
    u.lang = voice.lang;
    u.rate = Math.min(rate, 2);
    let started = false;
    let gotBoundary = false;
    u.onstart = () => {
      started = true;
      // Beberapa browser tidak mengirim boundary. Jika 400 ms tanpa boundary, pakai jadwal waktu.
      later(() => !gotBoundary && !detached && runTimers(0, false), 400);
    };
    u.onboundary = (e) => {
      if (detached || finished || (e.name && e.name !== "word")) return;
      gotBoundary = true;
      const idx = starts.findIndex((s, i) => e.charIndex >= s && (i === starts.length - 1 || e.charIndex < starts[i + 1]));
      if (!usingTimers) onWord(Math.max(idx, 0));
    };
    u.onend = () => !detached && finish();
    u.onerror = () => {
      if (detached || finished) return;
      if (started) finish();
      else {
        detached = true;
        runTimers(0);
      }
    };
    speechSynthesis.cancel();
    speechSynthesis.speak(u);
    // Jaga-jaga: jika suara tidak pernah mulai, jalankan jadwal waktu. Jika macet, akhiri.
    later(() => {
      if (started || detached) return;
      detached = true;
      speechSynthesis.cancel();
      runTimers(0);
    }, 1200);
    later(finish, total * 2.2 + 4000);
  };

  if (opts.muted) {
    detached = true;
    runTimers(0);
  } else {
    stopWaiting = whenVoicesReady(begin);
  }

  return {
    cancel: () => {
      finished = true;
      timers.forEach(clearTimeout);
      stopWaiting();
      stopSpeaking();
    },
    mute: () => {
      if (detached || finished) return;
      detached = true;
      stopWaiting();
      timers.forEach(clearTimeout);
      usingTimers = false;
      stopSpeaking();
      runTimers(word);
    },
  };
}

export function stopSpeaking() {
  if ("speechSynthesis" in window) speechSynthesis.cancel();
}
