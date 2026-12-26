// Jalannya satu interview di browser: memuat sesi, mengucapkan giliran AI, dan mengirim jawaban.
// Keputusan "apa yang ditanyakan berikutnya" sepenuhnya milik server (services/api/.../engine.py).
import { useCallback, useEffect, useRef, useState } from "react";
import { api, errorKind, pending } from "./api";
import type { LipSync } from "./lipsync";
import type { AnswerInput, Exchange, Phase, Session, SpeechClip, Turn } from "./types";
import { speak, type Speech } from "./voice";
import type { InterviewerId } from "./catalog";

export type Stage = "connecting" | "ai" | "user" | "thinking" | "finishing" | "offline";

const CONNECT_MS = 1600;
const THINK_MS = 700;
const FINISH_MS = 1200;
/** Setelah gagal sebanyak ini, sisa sesi memakai suara browser supaya suaranya tidak berganti-ganti. */
const MAX_CLIP_FAILURES = 2;

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
export const isOver = (s: Session) => s.status !== "created" && s.status !== "live";

/** Gabungkan tanpa duplikat: kiriman ulang bisa mengembalikan giliran yang sudah tampil. */
function merge(a: Turn[], b: Turn[]): Turn[] {
  return [...new Map([...a, ...b].map((t) => [t.seq, t])).values()].sort((x, y) => x.seq - y.seq);
}

interface Options {
  session: Session;
  voice: InterviewerId;
  muted: boolean;
  lipsync: LipSync;
  onMyTurn: () => void;
  onDone: () => void;
}

export function useInterview(o: Options) {
  const id = o.session.id;
  const [stage, setStage] = useState<Stage>("connecting");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [phase, setPhase] = useState<Phase>("intro");
  const [caption, setCaption] = useState({ text: "", shown: 0 });
  const [startedAt, setStartedAt] = useState<number | null>(o.session.started_at);
  const opts = useRef(o);
  opts.current = o;
  /** Bertambah tiap kali alur dimulai ulang atau dihentikan. Langkah dari alur lama berhenti sendiri. */
  const run = useRef(0);
  const speech = useRef<Speech | null>(null);
  const retry = useRef<() => void>(() => undefined);

  const clipFailures = useRef(0);
  const fetchClip = useCallback(
    async (turn: Turn): Promise<SpeechClip | null> => {
      const { session, muted } = opts.current;
      if (!session.voice.speak || muted || clipFailures.current >= MAX_CLIP_FAILURES) return null;
      try {
        return await api.speech(id, turn.seq);
      } catch {
        clipFailures.current += 1;
        return null;
      }
    },
    [id],
  );

  const say = useCallback((turn: Turn, clip: SpeechClip | null, mine: number) => {
    setPhase(turn.phase);
    setCaption({ text: turn.text, shown: 0 });
    setStage("ai");
    return new Promise<void>((resolve) => {
      const { lipsync, voice, muted } = opts.current;
      speech.current = speak(
        turn.text,
        { voice, muted, clip },
        {
          onWord: (i, w, d) => {
            lipsync.speakWord(w, d);
            setCaption((c) => ({ ...c, shown: i + 1 }));
          },
          onEnd: () => {
            lipsync.stop();
            speech.current = null;
            if (run.current === mine) resolve();
          },
        },
      );
    });
  }, []);

  const play = useCallback(
    async (ex: Pick<Exchange, "ai" | "done">, mine: number) => {
      // Semua suara diminta sekaligus, supaya tidak ada jeda di antara dua kalimat.
      const clips = ex.ai.map(fetchClip);
      for (const [i, turn] of ex.ai.entries()) {
        const clip = await clips[i];
        if (run.current !== mine) return;
        setTurns((prev) => merge(prev, [turn]));
        await say(turn, clip, mine);
      }
      if (ex.done) {
        setStage("finishing");
        await wait(FINISH_MS);
        if (run.current === mine) opts.current.onDone();
        return;
      }
      opts.current.onMyTurn();
      setStage("user");
    },
    [fetchClip, say],
  );

  const send = useCallback(
    async (input: AnswerInput, mine: number) => {
      setStage("thinking");
      try {
        const [ex] = await Promise.all([api.answer(id, input), wait(THINK_MS)]);
        pending.clear(id);
        if (run.current === mine) await play(ex, mine);
      } catch (e) {
        if (run.current !== mine) return;
        const kind = errorKind(e);
        if (kind === "offline" || kind === "server") {
          retry.current = () => void send(input, run.current);
          setStage("offline");
        } else {
          // Sesi berubah di tempat lain (misalnya tab kedua): ikuti keadaan di server.
          pending.clear(id);
          resume.current();
        }
      }
    },
    [id, play],
  );

  const resume = useRef<() => void>(() => undefined);
  resume.current = () => {
    const mine = ++run.current;
    setStage("connecting");
    void (async () => {
      try {
        await wait(CONNECT_MS);
        if (run.current !== mine) return; // StrictMode memasang efek dua kali: hanya yang terakhir memanggil start
        let s = await api.get(id);
        if (run.current !== mine) return;
        if (isOver(s)) return opts.current.onDone();
        if (s.status === "created") {
          const ex = await api.start(id);
          s = ex.session;
          setStartedAt(s.started_at);
          if (run.current === mine) await play(ex, mine);
          return;
        }
        const past = await api.transcript(id);
        if (run.current !== mine) return;
        setTurns(past);
        setStartedAt(s.started_at);
        const unsent = pending.read(id);
        if (unsent) return void (await send(unsent, mine));
        // Ulangi pertanyaan terakhir supaya user tahu harus menjawab apa.
        await play({ ai: past.filter((t) => t.speaker === "ai").slice(-1), done: false }, mine);
      } catch (e) {
        if (run.current !== mine) return;
        if (errorKind(e) === "notFound") return opts.current.onDone();
        retry.current = () => resume.current();
        setStage("offline");
      }
    })();
  };

  const stop = useCallback(() => {
    run.current += 1;
    speech.current?.cancel();
    speech.current = null;
    opts.current.lipsync.stop();
  }, []);

  useEffect(() => {
    resume.current();
    return stop;
  }, [stop]);

  useEffect(() => {
    if (o.muted) speech.current?.mute();
  }, [o.muted]);

  const submit = (text: string, mode: "voice" | "text", durationMs?: number) => {
    if (stage !== "user") return; // cegah kiriman ganda (klik dua kali)
    const input: AnswerInput = { text, input_mode: mode, duration_ms: durationMs, turn_id: crypto.randomUUID?.() ?? `t-${Date.now()}-${Math.random().toString(36).slice(2)}` };
    pending.save(id, input);
    // Nomor sementara di antara giliran server; diganti saat transkrip dimuat ulang.
    setTurns((prev) => [...prev, { seq: (prev.at(-1)?.seq ?? 0) + 0.5, speaker: "user", text, phase }]);
    void send(input, run.current);
  };

  /** Akhiri lebih awal. Melempar error bila server tidak terjangkau, supaya user bisa mencoba lagi. */
  const end = async () => {
    try {
      await api.end(id);
    } catch (e) {
      if (!["conflict", "notFound"].includes(errorKind(e))) throw e;
    }
    stop();
    pending.clear(id);
    opts.current.onDone();
  };

  return { stage, turns, phase, caption, startedAt, submit, end, retry: () => retry.current() };
}
