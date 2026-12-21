import {
  AudioLines,
  Captions,
  CaptionsOff,
  Keyboard,
  Loader2,
  Mic,
  MicOff,
  PanelRightClose,
  PanelRightOpen,
  PhoneOff,
  Send,
  ShieldCheck,
  Video,
  VideoOff,
  Volume2,
  VolumeX,
} from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router";
import type { AvatarState } from "../components/Avatar";
import Gembul from "../components/Gembul";
import GembulInterviewer from "../components/GembulInterviewer";
import proDasi from "../assets/gembul/pro-dasi.svg";
import { Button, Dialog, Logo, btnClass } from "../components/ui";
import { fmt, useI18n } from "../i18n";
import { INTERVIEWERS, typeInfo } from "../lib/catalog";
import { LipSync } from "../lib/lipsync";
import { speechRecognitionSupported, useCamera, useMicLevel, useSpeechToText } from "../lib/media";
import { CLOSING, acknowledge, answerCandidateQuestion, buildPlan, followUp } from "../lib/script";
import { appendTurn, endSession, getSession } from "../lib/store";
import type { Phase, SessionRecord, Turn } from "../lib/types";
import { speak, stopSpeaking } from "../lib/voice";
import { OfficeBackdrop } from "./Landing";

type Stage = "connecting" | "ai" | "user" | "thinking" | "finishing";
const PHASES: Phase[] = ["intro", "warmup", "core", "candidate", "closing"];

function mmss(ms: number) {
  const s = Math.max(0, Math.floor(ms / 1000));
  return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
}

function CtrlButton({
  on,
  onClick,
  label,
  children,
  danger,
  testId,
  wide,
  pressed,
}: {
  on: boolean;
  /** Status untuk pembaca layar. Default sama dengan `on`. */
  pressed?: boolean;
  onClick: () => void;
  label: string;
  children: ReactNode;
  danger?: boolean;
  testId: string;
  wide?: boolean;
}) {
  return (
    <motion.button
      type="button"
      onClick={onClick}
      aria-label={label}
      title={label}
      aria-pressed={danger ? undefined : (pressed ?? on)}
      whileTap={{ scale: 0.9 }}
      data-testid={testId}
      className={`flex h-12 items-center justify-center rounded-full ${wide ? "w-16" : "w-12"} ${
        danger ? "bg-danger text-white hover:bg-red-700" : on ? "bg-tile-2 text-room-text hover:bg-[#30364a]" : "bg-[#f1d7d4] text-[#8f1d14] hover:bg-[#f7e3e1]"
      }`}
    >
      {children}
    </motion.button>
  );
}

export default function Room() {
  const { id = "" } = useParams();
  const { t } = useI18n();
  const [record] = useState<SessionRecord | undefined>(() => getSession(id));

  if (!record) {
    return (
      <div className="dark-room flex min-h-screen flex-col items-center justify-center gap-6 bg-room p-6 text-center text-room-text">
        <Logo dark />
        <p className="max-w-sm text-lg" data-testid="room-not-found">{t.room.notFound}</p>
        <Link to="/mulai" className={btnClass("lime")}>{t.room.newSession}</Link>
      </div>
    );
  }
  if (record.endedAt) return <Navigate to={`/laporan/${id}`} replace />;
  return <RoomInner record={record} />;
}

function RoomInner({ record }: { record: SessionRecord }) {
  const { t } = useI18n();
  const nav = useNavigate();
  const cfg = record.config;
  const info = typeInfo(cfg.type);
  const who = info.interviewer;
  const name = INTERVIEWERS[who].name;
  const plan = useMemo(() => buildPlan(cfg, name), [cfg, name]);
  const lipsync = useMemo(() => new LipSync(), []);
  const voiceSupported = useMemo(speechRecognitionSupported, []);

  const [stage, setStage] = useState<Stage>("connecting");
  const [turns, setTurns] = useState<Turn[]>(record.turns);
  const [phase, setPhase] = useState<Phase>("intro");
  const [caption, setCaption] = useState({ text: "", shown: 0 });
  const [micOn, setMicOn] = useState(true);
  const [camOn, setCamOn] = useState(cfg.camera);
  const [ccOn, setCcOn] = useState(false);
  const [muted, setMuted] = useState(false);
  const [panel, setPanel] = useState(false);
  const [typeMode, setTypeMode] = useState(!voiceSupported);
  const [draft, setDraft] = useState("");
  const [answerError, setAnswerError] = useState("");
  const [confirmEnd, setConfirmEnd] = useState(false);
  const [startedAt, setStartedAt] = useState<number | null>(null);
  const [now, setNow] = useState(Date.now());

  const mic = useMicLevel(micOn);
  const cam = useCamera(camOn);
  const listeningByVoice = stage === "user" && micOn && !typeMode && voiceSupported;
  const stt = useSpeechToText(listeningByVoice);

  const flow = useRef({ q: 0, probed: false, cancel: null as null | (() => void), timers: [] as number[], alive: true });
  const mutedRef = useRef(muted);
  mutedRef.current = muted;
  const videoRef = useRef<HTMLVideoElement>(null);
  const answerRef = useRef<HTMLTextAreaElement>(null);
  const listEnd = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (videoRef.current) videoRef.current.srcObject = cam.stream;
  }, [cam.stream]);

  // Mikrofon ditolak atau tidak ada: pindah ke mode ketik supaya sesi tetap bisa jalan.
  useEffect(() => {
    if (mic.state === "denied" || mic.state === "unsupported") setTypeMode(true);
  }, [mic.state]);

  useEffect(() => {
    const iv = window.setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(iv);
  }, []);

  useEffect(() => {
    listEnd.current?.scrollIntoView({ block: "end" });
  }, [turns, panel]);

  const later = (fn: () => void, ms: number) => {
    flow.current.timers.push(window.setTimeout(() => flow.current.alive && fn(), ms));
  };

  const addTurn = useCallback(
    (turn: Turn) => {
      appendTurn(cfg.id, turn);
      setTurns((prev) => [...prev, turn]);
    },
    [cfg.id],
  );

  const say = useCallback(
    (text: string, ph: Phase, after: () => void, meta: { q?: number; probe?: boolean; record?: boolean } = {}) => {
      setPhase(ph);
      if (meta.record !== false) {
        addTurn({ speaker: "ai", text, phase: ph, questionIndex: meta.q ?? flow.current.q, probe: meta.probe, at: Date.now() });
      }
      setCaption({ text, shown: 0 });
      setStage("ai");
      flow.current.cancel = speak(
        text,
        { voice: who, muted: mutedRef.current },
        {
          onWord: (i, w, d) => {
            lipsync.speakWord(w, d);
            setCaption((c) => ({ ...c, shown: i + 1 }));
          },
          onEnd: () => {
            lipsync.stop();
            flow.current.cancel = null;
            if (flow.current.alive) after();
          },
        },
      );
    },
    [addTurn, lipsync, who],
  );

  const toUser = useCallback(() => {
    setDraft("");
    setAnswerError("");
    stt.reset();
    setStage("user");
  }, [stt]);

  const finish = useCallback(() => {
    endSession(cfg.id, false);
    setStage("finishing");
    later(() => nav(`/laporan/${cfg.id}`), 1800);
  }, [cfg.id, nav]);

  /** Tanggapan AI setelah jawaban user untuk pertanyaan f.q. */
  const respond = (text: string) => {
    const f = flow.current;
    const q = plan[f.q];
    if (q.phase === "candidate") {
      const noQuestion = /^(no|nope|none|not really|i don't|i do not|no,|nothing)/i.test(text.trim()) && text.split(/\s+/).length < 12;
      const closing = CLOSING[cfg.persona];
      if (noQuestion) say(closing, "closing", finish);
      else say(answerCandidateQuestion(cfg.persona), "candidate", () => later(() => say(closing, "closing", finish), 500));
      return;
    }
    const probe = !f.probed ? followUp(q, text, cfg.type, cfg.persona) : null;
    if (probe) {
      f.probed = true;
      say(probe, q.phase, toUser, { probe: true });
      return;
    }
    f.q += 1;
    f.probed = false;
    const next = plan[f.q];
    say(`${acknowledge(cfg.persona, f.q)} ${next.text}`, next.phase, toUser);
  };

  // Mulai sesi setelah animasi "menghubungkan". Jika sesi sudah punya percakapan
  // (user me-refresh atau kembali lewat tombol Back), lanjutkan dari giliran terakhir.
  useEffect(() => {
    const f = flow.current;
    f.alive = true;
    f.timers.push(
      window.setTimeout(() => {
        const past = record.turns;
        setStartedAt(past[0]?.at ?? Date.now());
        const last = past[past.length - 1];
        if (!last) {
          say(plan[0].text, plan[0].phase, toUser, { q: 0 });
          return;
        }
        f.q = Math.min(last.questionIndex ?? 0, plan.length - 1);
        if (last.speaker === "ai") {
          if (last.phase === "closing") {
            finish();
            return;
          }
          f.probed = !!last.probe;
          // Ulangi pertanyaan terakhir tanpa mencatatnya dua kali.
          say(last.text, last.phase, toUser, { record: false });
        } else {
          const prevAi = [...past].reverse().find((x) => x.speaker === "ai");
          f.probed = !!prevAi?.probe && prevAi.questionIndex === last.questionIndex;
          setStage("thinking");
          later(() => respond(last.text), 600);
        }
      }, 2200),
    );
    return () => {
      f.alive = false;
      f.timers.forEach(clearTimeout);
      f.timers = [];
      f.cancel?.();
      stopSpeaking();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const submit = (text: string, mode: "voice" | "text", durationMs?: number) => {
    if (stage !== "user") return; // cegah kiriman ganda (klik dua kali)
    const f = flow.current;
    const q = plan[f.q];
    addTurn({ speaker: "user", text, phase: q.phase, questionIndex: f.q, inputMode: mode, durationMs, at: Date.now() });
    setStage("thinking");
    later(() => respond(text), 700 + Math.random() * 600);
  };

  const sendTyped = () => {
    const text = draft.trim();
    if (!text) {
      setAnswerError(t.room.answerEmpty);
      answerRef.current?.focus();
      return;
    }
    submit(text, "text");
  };

  const sendVoice = () => {
    const text = `${stt.finalText} ${stt.interim}`.trim();
    if (!text) {
      setAnswerError(t.room.answerEmpty);
      return;
    }
    const dur = stt.startedAt.current ? performance.now() - stt.startedAt.current : undefined;
    submit(text, "voice", dur);
  };

  const endNow = () => {
    flow.current.alive = false;
    flow.current.timers.forEach(clearTimeout);
    flow.current.cancel?.();
    stopSpeaking();
    endSession(cfg.id, true);
    nav(`/laporan/${cfg.id}`);
  };

  const avatarState: AvatarState = stage === "ai" ? "speaking" : stage === "user" ? "listening" : stage === "thinking" ? "thinking" : "idle";
  const elapsed = startedAt ? now - startedAt : 0;
  const phaseIdx = PHASES.indexOf(phase);
  const words = caption.text.split(/\s+/);
  const currentQuestion = [...turns].reverse().find((x) => x.speaker === "ai")?.text;

  const status =
    stage === "ai"
      ? { icon: <AudioLines className="h-4 w-4 text-lime" aria-hidden="true" />, text: fmt(t.room.speaking, { name }) }
      : stage === "user"
        ? { icon: <Mic className="h-4 w-4 text-lime" aria-hidden="true" />, text: t.room.listening }
        : stage === "thinking"
          ? { icon: <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />, text: fmt(t.room.thinking, { name }) }
          : null;

  return (
    <div className="dark-room flex h-dvh flex-col overflow-hidden bg-room text-room-text">
      {/* Bar atas */}
      <header className="flex items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex min-w-0 items-center gap-4">
          <span className="hidden sm:block"><Logo dark /></span>
          <div className="min-w-0">
            <p className="truncate font-semibold" data-testid="room-title">
              {t.types[cfg.type]} · {cfg.role}
            </p>
            <p className="flex items-center gap-1.5 text-xs text-room-muted">
              <ShieldCheck className="h-3.5 w-3.5 text-lime" aria-hidden="true" /> {t.room.notRecorded}
            </p>
          </div>
        </div>
        <ol className="hidden items-center gap-1 lg:flex" aria-label="Fase interview" data-testid="phase-stepper">
          {PHASES.map((p, i) => (
            <li
              key={p}
              aria-current={i === phaseIdx ? "step" : undefined}
              className={`rounded-full px-3 py-1 text-xs font-semibold ${i === phaseIdx ? "bg-lime text-ink" : i < phaseIdx ? "text-room-text" : "text-room-muted"}`}
            >
              {t.room.phases[p]}
            </li>
          ))}
        </ol>
        <p className="shrink-0 rounded-full bg-tile px-3 py-1.5 font-mono text-sm tabular-nums" aria-label={t.room.elapsed} data-testid="room-timer">
          {mmss(elapsed)} <span className="text-room-muted">/ {info.minutes}:00</span>
        </p>
      </header>

      <div className="flex min-h-0 flex-1 gap-3 px-3 pb-2 sm:px-4">
        {/* Panggung utama */}
        <main id="main" className="relative flex min-h-0 flex-1 flex-col">
          <div className="relative min-h-0 flex-1 overflow-hidden rounded-3xl bg-gradient-to-b from-[#2a3550] to-[#161b28]">
            <OfficeBackdrop />
            <div className={`absolute inset-0 rounded-3xl ring-4 ring-inset ${stage === "ai" ? "ring-lime/70" : "ring-transparent"}`} style={{ transition: "box-shadow 300ms" }} aria-hidden="true" />
            <div className="absolute inset-x-0 bottom-0 flex h-full items-end justify-center">
              <GembulInterviewer persona={cfg.persona} state={avatarState} lipsync={lipsync} className="h-[90%] max-h-[640px]" />
            </div>

            <AnimatePresence>
              {status && (
                <motion.p
                  key={stage}
                  initial={{ opacity: 0, y: -8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, transition: { duration: 0.12 } }}
                  className="absolute left-4 top-4 inline-flex items-center gap-2 rounded-full bg-black/50 px-3 py-1.5 text-sm font-semibold backdrop-blur"
                  role="status"
                  data-testid="room-status"
                  data-stage={stage}
                >
                  {status.icon} {status.text}
                </motion.p>
              )}
            </AnimatePresence>

            <span className="absolute bottom-4 left-4 rounded-lg bg-black/50 px-3 py-1.5 text-sm font-semibold backdrop-blur">
              {name} · {t.common[INTERVIEWERS[who].titleKey]}
            </span>

            {/* Subtitle */}
            <AnimatePresence>
              {ccOn && (stage === "ai" || (listeningByVoice && (stt.finalText || stt.interim))) && (
                <motion.p
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0 }}
                  className="absolute bottom-36 left-1/2 w-[min(92%,720px)] -translate-x-1/2 sm:bottom-44 rounded-xl bg-black/70 px-4 py-2.5 text-center text-lg leading-snug"
                  data-testid="captions"
                >
                  {stage === "ai" ? words.slice(0, caption.shown).join(" ") : `${stt.finalText} ${stt.interim}`}
                </motion.p>
              )}
            </AnimatePresence>

            {/* Tile diri sendiri */}
            <motion.div
              drag
              dragMomentum={false}
              dragConstraints={{ left: -600, right: 0, top: -400, bottom: 0 }}
              className="absolute bottom-4 right-4 h-28 w-40 cursor-grab overflow-hidden rounded-2xl border border-white/15 bg-tile-2 shadow-xl active:cursor-grabbing sm:h-36 sm:w-52"
              data-testid="self-tile"
            >
              {camOn && cam.state === "granted" ? (
                <video ref={videoRef} autoPlay muted playsInline className="h-full w-full scale-x-[-1] object-cover" />
              ) : (
                <div className="flex h-full items-center justify-center">
                  <span
                    className="flex h-14 w-14 items-center justify-center rounded-full bg-brand font-display text-xl font-bold text-white"
                    style={{ boxShadow: micOn ? `0 0 0 ${2 + mic.level * 14}px rgba(212,242,90,0.45)` : "none", transition: "box-shadow 80ms" }}
                  >
                    {t.room.you.slice(0, 1)}
                  </span>
                </div>
              )}
              <span className="absolute bottom-1.5 left-2 flex items-center gap-1 text-xs font-semibold">
                {micOn ? <Mic className="h-3.5 w-3.5" aria-hidden="true" /> : <MicOff className="h-3.5 w-3.5 text-coral" aria-hidden="true" />} {t.room.you}
              </span>
            </motion.div>

            {/* Overlay menghubungkan dan menyelesaikan */}
            <AnimatePresence>
              {(stage === "connecting" || stage === "finishing") && (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0, transition: { duration: 0.4 } }}
                  className="absolute inset-0 flex flex-col items-center justify-center gap-4 bg-room/85 backdrop-blur-md"
                  data-testid={stage === "connecting" ? "room-connecting" : "room-finishing"}
                >
                  {stage === "finishing" ? (
                    <Gembul mood="mikir" size={150} testId="gembul-room" />
                  ) : (
                    <div className="relative">
                      <motion.span className="absolute inset-0 rounded-full bg-lime/30" animate={{ scale: [1, 1.6], opacity: [0.6, 0] }} transition={{ repeat: Infinity, duration: 1.4 }} />
                      <img src={proDasi} alt="" className="relative h-36 w-36" draggable={false} />
                    </div>
                  )}
                  <p className="font-display text-xl font-bold">{stage === "connecting" ? fmt(t.room.connecting, { name }) : t.room.finishing}</p>
                  {stage === "connecting" && <p className="text-room-muted">{t.room.connectingSub}</p>}
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {/* Area menjawab */}
          <AnimatePresence>
            {stage === "user" && (
              <motion.section
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: 8, transition: { duration: 0.12 } }}
                className="mt-3 rounded-3xl bg-tile p-4"
                aria-label={t.room.answerLabel}
                data-testid="answer-dock"
              >
                {listeningByVoice ? (
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
                    <div className="min-w-0 flex-1">
                      <p className="text-xs font-bold uppercase tracking-wider text-room-muted">{t.room.liveTranscript}</p>
                      <p className="mt-1 min-h-6 text-[15px]" aria-live="polite" data-testid="live-transcript">
                        {stt.finalText || stt.interim ? (
                          <>
                            {stt.finalText} <span className="text-room-muted">{stt.interim}</span>
                          </>
                        ) : (
                          <span className="text-room-muted">{t.room.waitingVoice}</span>
                        )}
                      </p>
                      {answerError && <p role="alert" className="mt-1 text-sm font-semibold text-coral">{answerError}</p>}
                    </div>
                    <div className="flex gap-2">
                      <Button variant="ghost" size="sm" className="text-room-text hover:bg-white/10" onClick={() => setTypeMode(true)} data-testid="switch-type">
                        <Keyboard className="h-4 w-4" aria-hidden="true" /> {t.room.typeInstead}
                      </Button>
                      <Button variant="lime" onClick={sendVoice} data-testid="done-answering">
                        {t.room.done}
                      </Button>
                    </div>
                  </div>
                ) : (
                  <div>
                    <label htmlFor="answer" className="text-xs font-bold uppercase tracking-wider text-room-muted">{t.room.answerLabel}</label>
                    {!micOn && !typeMode && <p className="mt-1 text-sm text-room-muted">{t.room.micMuted}</p>}
                    <div className="mt-2 flex flex-col gap-3 sm:flex-row sm:items-end">
                      <textarea
                        id="answer"
                        ref={answerRef}
                        autoFocus
                        value={draft}
                        onChange={(e) => {
                          setDraft(e.target.value);
                          if (answerError) setAnswerError("");
                        }}
                        onKeyDown={(e) => {
                          if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) sendTyped();
                        }}
                        rows={3}
                        maxLength={4000}
                        placeholder={t.room.answerPh}
                        aria-invalid={!!answerError}
                        aria-describedby={answerError ? "answer-error" : undefined}
                        className="min-h-24 flex-1 resize-none rounded-2xl border-2 border-room-line bg-room px-4 py-3 text-[15px] text-room-text placeholder:text-room-muted focus:border-lime focus:outline-none"
                        data-testid="answer-input"
                      />
                      <div className="flex gap-2 sm:flex-col">
                        {voiceSupported && micOn && mic.state === "granted" && (
                          <Button variant="ghost" size="sm" className="text-room-text hover:bg-white/10" onClick={() => setTypeMode(false)} data-testid="switch-voice">
                            <Mic className="h-4 w-4" aria-hidden="true" /> {t.room.speakInstead}
                          </Button>
                        )}
                        <Button variant="lime" onClick={sendTyped} data-testid="send-answer">
                          <Send className="h-4 w-4" aria-hidden="true" /> {t.room.send}
                        </Button>
                      </div>
                    </div>
                    {answerError && <p id="answer-error" role="alert" className="mt-2 text-sm font-semibold text-coral" data-testid="answer-error">{answerError}</p>}
                  </div>
                )}
              </motion.section>
            )}
          </AnimatePresence>
        </main>

        {/* Panel transkrip */}
        <AnimatePresence>
          {panel && (
            <motion.aside
              initial={{ opacity: 0, x: 40 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 40, transition: { duration: 0.15 } }}
              transition={{ type: "spring", stiffness: 320, damping: 32 }}
              className="absolute inset-x-3 bottom-24 top-20 z-20 flex flex-col rounded-3xl bg-tile p-4 shadow-2xl lg:static lg:w-96"
              aria-label={t.room.transcript}
              data-testid="transcript-panel"
            >
              <h2 className="font-sans text-sm font-bold uppercase tracking-wider text-room-muted">{t.room.question}</h2>
              <p className="mt-2 rounded-2xl bg-room p-3 text-[15px]">{currentQuestion ?? "..."}</p>
              <h2 className="mt-5 font-sans text-sm font-bold uppercase tracking-wider text-room-muted">{t.room.transcript}</h2>
              <div className="mt-2 min-h-0 flex-1 space-y-3 overflow-y-auto pr-1">
                {turns.length === 0 && <p className="text-room-muted">{t.room.transcriptEmpty}</p>}
                {turns.map((x, i) => (
                  <div key={i} className={x.speaker === "ai" ? "" : "pl-6"}>
                    <p className={`text-xs font-bold ${x.speaker === "ai" ? "text-lime" : "text-[#9db0ff]"}`}>{x.speaker === "ai" ? name : t.room.you}</p>
                    <p className="text-[15px] leading-relaxed">{x.text}</p>
                  </div>
                ))}
                <div ref={listEnd} />
              </div>
            </motion.aside>
          )}
        </AnimatePresence>
      </div>

      {/* Kontrol */}
      <footer className="flex items-center justify-center gap-2 px-4 pb-4 pt-2 sm:gap-3">
        <CtrlButton on={micOn} onClick={() => setMicOn((v) => !v)} label={micOn ? t.room.micOn : t.room.micOff} testId="ctrl-mic">
          {micOn ? <Mic className="h-5 w-5" aria-hidden="true" /> : <MicOff className="h-5 w-5" aria-hidden="true" />}
        </CtrlButton>
        <CtrlButton on={camOn} onClick={() => setCamOn((v) => !v)} label={camOn ? t.room.camOn : t.room.camOff} testId="ctrl-cam">
          {camOn ? <Video className="h-5 w-5" aria-hidden="true" /> : <VideoOff className="h-5 w-5" aria-hidden="true" />}
        </CtrlButton>
        <CtrlButton on={!muted} onClick={() => setMuted((v) => !v)} label={muted ? t.room.soundOff : t.room.soundOn} testId="ctrl-sound">
          {muted ? <VolumeX className="h-5 w-5" aria-hidden="true" /> : <Volume2 className="h-5 w-5" aria-hidden="true" />}
        </CtrlButton>
        <CtrlButton on={true} pressed={ccOn} onClick={() => setCcOn((v) => !v)} label={ccOn ? t.room.ccOn : t.room.ccOff} testId="ctrl-cc">
          {ccOn ? <Captions className="h-5 w-5 text-lime" aria-hidden="true" /> : <CaptionsOff className="h-5 w-5" aria-hidden="true" />}
        </CtrlButton>
        <CtrlButton on={true} pressed={panel} onClick={() => setPanel((v) => !v)} label={panel ? t.room.notesOn : t.room.notesOff} testId="ctrl-panel">
          {panel ? <PanelRightClose className="h-5 w-5 text-lime" aria-hidden="true" /> : <PanelRightOpen className="h-5 w-5" aria-hidden="true" />}
        </CtrlButton>
        <CtrlButton on={true} danger wide onClick={() => setConfirmEnd(true)} label={t.room.end} testId="ctrl-end">
          <PhoneOff className="h-5 w-5" aria-hidden="true" />
        </CtrlButton>
      </footer>

      <Dialog open={confirmEnd} onClose={() => setConfirmEnd(false)} title={t.room.endTitle} dark testId="end-dialog">
        <p className="mt-2 text-room-muted">{t.room.endBody}</p>
        <div className="mt-6 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
          <Button variant="ghost" className="text-room-text hover:bg-white/10" onClick={() => setConfirmEnd(false)} data-testid="end-cancel">
            {t.room.endCancel}
          </Button>
          <Button variant="danger" onClick={endNow} data-testid="end-confirm">
            {t.room.endConfirm}
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
