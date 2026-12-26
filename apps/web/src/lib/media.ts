// Akses mikrofon dan kamera. Stream hanya dipakai langsung di browser (meter level, preview kamera,
// pengenalan suara) dan dihentikan saat komponen dilepas. Tidak ada rekaman yang disimpan. Untuk mengenali
// ucapan, suara dialirkan ke Deepgram atau ke layanan browser (lib/listen.ts).
import { useEffect, useRef, useState } from "react";
import { browserListenSupported, cloudListenSupported, listenBrowser, listenCloud, type Ear, type EarHandlers } from "./listen";

export type PermissionState = "idle" | "asking" | "granted" | "denied" | "unsupported";

/** `cloud`: server menyediakan Deepgram. */
export const voiceAnswerSupported = (cloud: boolean) => (cloud && cloudListenSupported()) || browserListenSupported();

export function useMicLevel(enabled: boolean) {
  const [micStream, setMicStream] = useState<MediaStream | null>(null);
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
      .getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } })
      .then((s) => {
        if (cancelled) {
          s.getTracks().forEach((t) => t.stop());
          return;
        }
        stream = s;
        setMicStream(s);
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
      setMicStream(null);
      stream?.getTracks().forEach((t) => t.stop());
      ctx?.close();
    };
  }, [enabled]);

  return { state, level, levelRef, stream: micStream };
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

/** Hasil pertama baru datang setelah kata pertama selesai diucapkan. */
const FIRST_WORD_MS = 500;

interface ListenSource {
  sessionId: string;
  /** Server punya Deepgram. Kalau tidak, atau kalau gagal terus, dipakai pengenalan suara browser. */
  cloud: boolean;
  stream: MediaStream | null;
}

/** Mendengarkan selama `active`. finalText berisi kalimat yang sudah pasti, interim yang masih berubah. */
export function useSpeechToText(active: boolean, { sessionId, cloud, stream }: ListenSource) {
  const [finalText, setFinalText] = useState("");
  const [interim, setInterim] = useState("");
  const [failed, setFailed] = useState(false);
  const [cloudFailed, setCloudFailed] = useState(false); // sisa sesi memakai layanan browser
  const [round, setRound] = useState(0); // bertambah untuk mendengarkan lagi setelah finish()
  const heard = useRef<{ first: number; last: number } | null>(null);
  const latest = useRef({ final: "", interim: "" });
  const ear = useRef<Ear | null>(null);
  const useCloud = cloud && cloudListenSupported() && !cloudFailed;
  const source = useCloud ? stream : null;

  useEffect(() => {
    if (!active || (useCloud && !source)) return;
    let gone = false;
    const mark = () => {
      const now = performance.now();
      heard.current = { first: heard.current?.first ?? now - FIRST_WORD_MS, last: now };
    };
    const handlers: EarHandlers = {
      onFinal: (text) => {
        if (gone) return;
        if (!latest.current.interim) mark();
        latest.current.final = `${latest.current.final} ${text}`.trim();
        setFinalText(latest.current.final);
      },
      onInterim: (text) => {
        if (gone) return;
        if (text) mark();
        latest.current.interim = text;
        setInterim(text);
      },
      onFail: () => {
        if (gone) return;
        if (useCloud) setCloudFailed(true);
        else setFailed(true);
      },
    };
    const mine = source ? listenCloud(sessionId, source, handlers) : listenBrowser(handlers);
    ear.current = mine;
    return () => {
      mine.cancel();
      gone = true;
      if (ear.current === mine) ear.current = null;
    };
  }, [active, sessionId, useCloud, source, round]);

  /** Mulai jawaban baru, atau lanjutkan dari teks yang sudah diketik. */
  const reset = (text = "") => {
    latest.current = { final: text, interim: "" };
    setFinalText(text);
    setInterim("");
    heard.current = null;
  };
  /** Berhenti mendengarkan, lalu berikan teks lengkap termasuk kata yang baru saja diucapkan. Kosong: dengarkan lagi. */
  const finish = async () => {
    await ear.current?.finish();
    const text = `${latest.current.final} ${latest.current.interim}`.trim();
    if (!text) setRound((n) => n + 1);
    return text;
  };
  /** Lama bicara, dari kata pertama sampai kata terakhir. Waktu berpikir sebelum bicara tidak ikut. */
  const spokenMs = () => (heard.current ? Math.round(heard.current.last - heard.current.first) : undefined);

  return { finalText, interim, text: `${finalText} ${interim}`.trim(), failed, reset, finish, spokenMs };
}
