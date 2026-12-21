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
  onerror: (() => void) | null;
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

/** Mendengarkan selama `active`. finalText berisi kalimat yang sudah pasti, interim yang masih berubah. */
export function useSpeechToText(active: boolean, lang = "en-US") {
  const [finalText, setFinalText] = useState("");
  const [interim, setInterim] = useState("");
  const startedAt = useRef<number | null>(null);

  useEffect(() => {
    const Ctor = recognitionCtor();
    if (!active || !Ctor) return;
    let stopped = false;
    const rec = new Ctor();
    rec.lang = lang;
    rec.continuous = true;
    rec.interimResults = true;
    startedAt.current = performance.now();
    rec.onresult = (e) => {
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
    rec.onerror = () => undefined;
    // Chrome menghentikan sesi setelah hening. Mulai lagi selama masih aktif.
    rec.onend = () => {
      if (!stopped) {
        try {
          rec.start();
        } catch {
          /* sudah berjalan */
        }
      }
    };
    try {
      rec.start();
    } catch {
      /* diabaikan */
    }
    return () => {
      stopped = true;
      rec.abort();
    };
  }, [active, lang]);

  const reset = () => {
    setFinalText("");
    setInterim("");
    startedAt.current = performance.now();
  };

  return { finalText, interim, reset, startedAt };
}
