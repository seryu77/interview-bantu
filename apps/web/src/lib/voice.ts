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

/** Mengucapkan teks. Mengembalikan fungsi untuk membatalkan. */
/** Pengali kecepatan dari localStorage "ib.voiceRate" (0,5 sampai 10). Dipakai tes otomatis agar sesi lebih cepat. */
function rateMultiplier(): number {
  const v = Number(localStorage.getItem("ib.voiceRate"));
  return Number.isFinite(v) && v > 0 ? Math.min(10, Math.max(0.5, v)) : 1;
}

export function speak(text: string, opts: SpeakOptions, h: SpeakHandlers): () => void {
  const rate = (opts.rate ?? 1) * rateMultiplier();
  const words = text.split(/\s+/).filter(Boolean);
  const durations = words.map((w) => wordDuration(w, rate));
  const total = durations.reduce((a, b) => a + b, 0);
  const timers: number[] = [];
  let finished = false;
  let usingTimers = false;

  const finish = () => {
    if (finished) return;
    finished = true;
    timers.forEach(clearTimeout);
    h.onEnd();
  };

  const runTimers = (fromIndex: number, endByTimer = true) => {
    if (usingTimers) return;
    usingTimers = true;
    let t = 0;
    for (let i = fromIndex; i < words.length; i++) {
      const at = t;
      timers.push(window.setTimeout(() => h.onWord(i, words[i], durations[i]), at));
      t += durations[i];
    }
    if (endByTimer) timers.push(window.setTimeout(finish, t + 250));
  };

  const voice = opts.muted ? undefined : pickVoice(opts.voice);
  if (!voice) {
    runTimers(0);
    return () => {
      finished = true;
      timers.forEach(clearTimeout);
    };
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
    timers.push(
      window.setTimeout(() => {
        if (!gotBoundary && !finished) runTimers(0, false);
      }, 400),
    );
  };
  u.onboundary = (e) => {
    if (e.name && e.name !== "word") return;
    gotBoundary = true;
    let idx = starts.findIndex((s, i) => e.charIndex >= s && (i === starts.length - 1 || e.charIndex < starts[i + 1]));
    if (idx < 0) idx = 0;
    if (!usingTimers) h.onWord(idx, words[idx], durations[idx]);
  };
  u.onend = finish;
  u.onerror = () => {
    if (!started) runTimers(0);
    else finish();
  };

  speechSynthesis.cancel();
  speechSynthesis.speak(u);
  // Jaga-jaga: jika suara tidak pernah mulai, jalankan jadwal waktu. Jika macet, akhiri.
  timers.push(window.setTimeout(() => !started && runTimers(0), 1200));
  timers.push(window.setTimeout(finish, total * 2.2 + 4000));

  return () => {
    finished = true;
    timers.forEach(clearTimeout);
    speechSynthesis.cancel();
  };
}

export function stopSpeaking() {
  if ("speechSynthesis" in window) speechSynthesis.cancel();
}
