// Dua cara mengubah ucapan jadi teks, dengan bentuk yang sama:
// - listenCloud: Deepgram Flux, mengerti kalimat campuran Indonesia dan Inggris. Suara dikirim langsung dari
//   browser ke Deepgram dengan token sekali jalan, tidak lewat server kita dan tidak disimpan.
// - listenBrowser: Web Speech API (Chrome dan Edge), cadangan bila Deepgram tidak tersedia.
import { api } from "./api";

export interface EarHandlers {
  /** Kalimat yang sudah pasti. */
  onFinal: (text: string) => void;
  /** Kalimat yang masih bisa berubah, menggantikan interim sebelumnya. */
  onInterim: (text: string) => void;
  onFail: () => void;
}

export interface Ear {
  /** Berhenti dan tunggu kata terakhir selesai dikenali. */
  finish: () => Promise<void>;
  cancel: () => void;
}

const CONNECT_TIMEOUT_MS = 3500;
/** Koneksi gagal atau putus berturut-turut sebanyak ini berarti Deepgram memang tidak bisa dipakai. */
const MAX_ATTEMPTS = 3;
const FINISH_TIMEOUT_MS = 1500;
/** Saat selesai menjawab tapi masih menyambung: tunggu lebih lama, karena seluruh ucapan masih ditahan. */
const FINISH_OFFLINE_MS = 6000;
/** Suara yang ditahan sampai Deepgram mulai menjawab, supaya tidak ada kata yang hilang (375 x 80 ms = 30 detik). */
const MAX_QUEUE = 375;

export const cloudListenSupported = () => !!navigator.mediaDevices?.getUserMedia && "AudioWorkletNode" in window && "WebSocket" in window;

export function listenCloud(sessionId: string, stream: MediaStream, h: EarHandlers): Ear {
  let ended = false;
  let ws: WebSocket | null = null;
  let queue: ArrayBuffer[] = [];
  let interim = "";
  let answering = false; // Deepgram sudah membalas di koneksi ini, jadi rekaman tidak perlu ditahan lagi
  let serial = 0;
  let failures = 0;
  let timer = 0;
  let finished: (() => void) | null = null;
  const ctx = new AudioContext();
  const isOpen = () => ws?.readyState === WebSocket.OPEN;

  const stopCapture = () => {
    if (ctx.state !== "closed") void ctx.close();
  };
  /** Teks yang belum dipastikan tetap disimpan saat koneksi berakhir. */
  const keepInterim = () => {
    if (interim) h.onFinal(interim);
    interim = "";
    h.onInterim("");
  };
  const drop = () => {
    clearTimeout(timer);
    if (!ws) return;
    ws.onopen = ws.onmessage = ws.onclose = null;
    ws.close();
    ws = null;
  };
  const end = (failed: boolean) => {
    if (ended) return;
    ended = true;
    stopCapture();
    keepInterim();
    drop();
    if (finished) finished();
    else if (failed) h.onFail();
  };

  const capture = async (rate: number) => {
    await ctx.audioWorklet.addModule("/pcm-worklet.js");
    if (ended) return;
    const node = new AudioWorkletNode(ctx, "pcm-worklet", { processorOptions: { rate } });
    node.port.onmessage = (e: MessageEvent<ArrayBuffer>) => {
      if (isOpen()) ws?.send(e.data);
      if (!answering && queue.length < MAX_QUEUE) queue.push(e.data);
    };
    ctx.createMediaStreamSource(stream).connect(node);
    node.connect(ctx.destination); // keluarannya hening, hanya supaya node ini diproses
    void ctx.resume();
  };

  const closeStream = () => ws?.send(JSON.stringify({ type: "CloseStream" }));

  const connect = () => {
    if (ended) return;
    const attempt = ++serial;
    answering = false;
    const again = () => {
      if (ended || attempt !== serial) return;
      failures += 1;
      if (failures >= MAX_ATTEMPTS) return end(true);
      keepInterim();
      drop();
      connect();
    };
    timer = window.setTimeout(again, CONNECT_TIMEOUT_MS);
    api.listen(sessionId).then(({ url, token }) => {
      if (ended || attempt !== serial) return;
      ws = new WebSocket(url, ["bearer", token]);
      ws.onopen = () => {
        clearTimeout(timer);
        timer = window.setTimeout(again, CONNECT_TIMEOUT_MS); // tersambung tapi diam
        for (const chunk of queue) ws?.send(chunk);
        if (finished) closeStream();
      };
      ws.onmessage = (e) => {
        if (typeof e.data !== "string") return;
        const m = JSON.parse(e.data) as { type: string; event?: string; transcript?: string };
        if (m.type === "Error") return again();
        clearTimeout(timer);
        if (m.type !== "TurnInfo") return;
        failures = 0;
        answering = true;
        queue = [];
        const text = m.transcript?.trim() ?? "";
        if (m.event === "EndOfTurn") {
          interim = "";
          h.onInterim("");
          if (text) h.onFinal(text);
        } else if (text !== interim) {
          interim = text;
          h.onInterim(text);
        }
      };
      ws.onclose = () => (finished ? end(false) : again());
    }, again);
  };

  capture(16_000).catch(() => end(true));
  connect();

  return {
    finish: () =>
      new Promise((resolve) => {
        if (ended) return resolve();
        finished = resolve;
        stopCapture();
        if (isOpen()) closeStream();
        window.setTimeout(() => end(false), isOpen() ? FINISH_TIMEOUT_MS : FINISH_OFFLINE_MS);
      }),
    cancel: () => {
      finished = () => undefined;
      end(false);
    },
  };
}

type Recognition = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((e: { resultIndex: number; results: ArrayLike<{ isFinal: boolean; 0: { transcript: string } }> }) => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
  abort: () => void;
};

function recognitionCtor(): (new () => Recognition) | undefined {
  const w = window as unknown as Record<string, unknown>;
  return (w.SpeechRecognition ?? w.webkitSpeechRecognition) as (new () => Recognition) | undefined;
}

export const browserListenSupported = () => !!recognitionCtor();

/** Gagal berturut-turut sebanyak ini berarti layanannya memang tidak jalan. */
const MAX_FAILURES = 5;

export function listenBrowser(h: EarHandlers, lang = "en-US"): Ear {
  const Ctor = recognitionCtor();
  if (!Ctor) {
    h.onFail();
    return { finish: () => Promise.resolve(), cancel: () => undefined };
  }
  let stopped = false;
  let failures = 0;
  let timer = 0;
  let interim = "";
  const rec = new Ctor();
  rec.lang = lang;
  rec.continuous = true;
  rec.interimResults = true;
  const start = () => {
    try {
      rec.start();
    } catch {
      /* sudah berjalan */
    }
  };
  const stop = () => {
    stopped = true;
    clearTimeout(timer);
    rec.abort();
  };
  const giveUp = () => {
    stopped = true;
    h.onFail();
  };
  rec.onresult = (e) => {
    if (stopped) return;
    failures = 0;
    let fin = "";
    interim = "";
    for (let i = e.resultIndex; i < e.results.length; i++) {
      const r = e.results[i];
      if (r.isFinal) fin += r[0].transcript;
      else interim += r[0].transcript;
    }
    if (fin.trim()) h.onFinal(fin.trim());
    h.onInterim(interim);
  };
  rec.onerror = (e) => {
    if (stopped) return;
    if (["not-allowed", "service-not-allowed", "audio-capture", "language-not-supported"].includes(e.error)) giveUp();
    else if (e.error !== "no-speech" && e.error !== "aborted") failures += 1;
  };
  // Chrome menghentikan sesi setelah hening. Mulai lagi selama masih aktif, makin jarang kalau terus gagal.
  rec.onend = () => {
    if (stopped) return;
    if (failures >= MAX_FAILURES) giveUp();
    else timer = window.setTimeout(start, failures ? 300 * 2 ** failures : 80);
  };
  start();
  return {
    finish: () => {
      stop();
      if (interim.trim()) h.onFinal(interim.trim());
      h.onInterim("");
      return Promise.resolve();
    },
    cancel: stop,
  };
}
