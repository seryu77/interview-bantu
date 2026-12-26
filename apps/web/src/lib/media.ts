// Akses mikrofon dan kamera. Stream hanya dipakai langsung di browser (meter level, preview kamera,
// pengenalan suara) dan dihentikan saat komponen dilepas. Tidak ada rekaman yang disimpan atau dikirim.
import { useEffect, useRef, useState } from "react";

export type PermissionState = "idle" | "asking" | "granted" | "denied" | "unsupported";

export function useMicLevel(enabled: boolean) {
  const [state, setState] = useState<PermissionState>("idle");
  const levelRef = useRef(0);
  const [level, setLevel] = useState(0);

  useEffect(() => {
    if (!enabled) {
      levelRef.current = 0;
      setLevel(0);
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      setState("unsupported");
      return;
    }
    let stream: MediaStream | null = null;
    let ctx: AudioContext | null = null;
    let raf = 0;
    let cancelled = false;
    setState("asking");
    navigator.mediaDevices
      .getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } })
      .then((s) => {
        if (cancelled) {
          s.getTracks().forEach((t) => t.stop());
          return;
        }
        stream = s;
        setState("granted");
        ctx = new AudioContext();
        const src = ctx.createMediaStreamSource(s);
        const an = ctx.createAnalyser();
        an.fftSize = 512;
        src.connect(an);
        const buf = new Uint8Array(an.fftSize);
        let last = 0;
        const tick = (t: number) => {
          an.getByteTimeDomainData(buf);
          let sum = 0;
          for (const v of buf) sum += ((v - 128) / 128) ** 2;
          const rms = Math.min(1, Math.sqrt(sum / buf.length) * 4);
          levelRef.current = levelRef.current * 0.6 + rms * 0.4;
          if (t - last > 60) {
            last = t;
            setLevel(levelRef.current);
          }
          raf = requestAnimationFrame(tick);
        };
        raf = requestAnimationFrame(tick);
      })
      .catch(() => !cancelled && setState("denied"));
    return () => {
      cancelled = true;
      cancelAnimationFrame(raf);
      stream?.getTracks().forEach((t) => t.stop());
      ctx?.close();
    };
  }, [enabled]);

  return { state, level, levelRef };
}

export function useCamera(enabled: boolean) {
  const [state, setState] = useState<PermissionState>("idle");
  const [stream, setStream] = useState<MediaStream | null>(null);

  useEffect(() => {
    if (!enabled) {
      setStream(null);
      setState("idle");
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      setState("unsupported");
      return;
    }
    let s: MediaStream | null = null;
    let cancelled = false;
    setState("asking");
    navigator.mediaDevices
      .getUserMedia({ video: { width: 640, height: 480, facingMode: "user" } })
      .then((got) => {
        if (cancelled) {
          got.getTracks().forEach((t) => t.stop());
          return;
        }
        s = got;
        setStream(got);
        setState("granted");
      })
      .catch(() => !cancelled && setState("denied"));
    return () => {
      cancelled = true;
      s?.getTracks().forEach((t) => t.stop());
    };
  }, [enabled]);

  return { state, stream };
}

// Web Speech API: hanya ada di Chrome dan Edge. Browser lain memakai mode ketik.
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

export const speechRecognitionSupported = () => !!recognitionCtor();

/** Gagal berturut-turut sebanyak ini berarti layanannya memang tidak jalan. */
const MAX_FAILURES = 5;
/** Hasil pertama baru datang setelah kata pertama selesai diucapkan. */
const FIRST_WORD_MS = 500;

/** Mendengarkan selama `active`. finalText berisi kalimat yang sudah pasti, interim yang masih berubah. */
export function useSpeechToText(active: boolean, lang = "en-US") {
  const [finalText, setFinalText] = useState("");
  const [interim, setInterim] = useState("");
  const [failed, setFailed] = useState(false);
  const heard = useRef<{ first: number; last: number } | null>(null);

  useEffect(() => {
    const Ctor = recognitionCtor();
    if (!active || !Ctor) return;
    let stopped = false;
    let failures = 0;
    let timer = 0;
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
    const giveUp = () => {
      stopped = true;
      setFailed(true);
    };
    rec.onresult = (e) => {
      if (stopped) return;
      failures = 0;
      const now = performance.now();
      heard.current = { first: heard.current?.first ?? now - FIRST_WORD_MS, last: now };
      let fin = "";
      let tmp = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const r = e.results[i];
        if (r.isFinal) fin += r[0].transcript;
        else tmp += r[0].transcript;
      }
      if (fin) setFinalText((p) => (p ? `${p} ${fin.trim()}` : fin.trim()));
      setInterim(tmp);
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
    return () => {
      stopped = true;
      clearTimeout(timer);
      rec.abort();
    };
  }, [active, lang]);

  /** Mulai jawaban baru, atau lanjutkan dari teks yang sudah diketik. */
  const reset = (text = "") => {
    setFinalText(text);
    setInterim("");
    heard.current = null;
  };
  /** Lama bicara, dari kata pertama sampai kata terakhir. Waktu berpikir sebelum bicara tidak ikut. */
  const spokenMs = () => (heard.current ? Math.round(heard.current.last - heard.current.first) : undefined);

  return { finalText, interim, text: `${finalText} ${interim}`.trim(), failed, reset, spokenMs };
}
