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
import GembulInterviewer, { type AvatarState } from "../components/GembulInterviewer";
import { Button, Dialog, LoadError, Loading, Logo, btnClass } from "../components/ui";
import { fmt, useI18n } from "../i18n";
import { INTERVIEWERS, typeInfo } from "../lib/catalog";
import { LipSync } from "../lib/lipsync";
import { useCamera, useMicLevel, useSpeechToText, voiceAnswerSupported } from "../lib/media";
import { api } from "../lib/api";
import type { Phase, Session } from "../lib/types";
import { useInterview, isOver } from "../lib/useInterview";
import { useLoad } from "../lib/useLoad";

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
        danger ? "bg-danger text-white hover:bg-red-800" : on ? "bg-tile-2 text-room-text hover:bg-room-line" : "bg-[#f1d7d4] text-[#8f1d14] hover:bg-[#f7e3e1]"
      }`}
    >
      {children}
    </motion.button>
  );
}

export default function Room() {
  const { id = "" } = useParams();
  const { t } = useI18n();
  const load = useLoad(() => api.get(id), [id]);

  if (load.state === "loading") return <Loading dark label={t.common.loading} />;
  if (load.state === "error" && load.kind !== "notFound") return <LoadError dark onRetry={load.retry} />;
  if (load.state === "error") {
    return (
      <div className="dark-room flex min-h-screen flex-col items-center justify-center gap-6 bg-room p-6 text-center text-room-text">
        <Logo dark />
        <p className="max-w-sm text-lg" data-testid="room-not-found">{t.room.notFound}</p>
        <Link to="/mulai" className={btnClass("lime")}>{t.room.newSession}</Link>
      </div>
    );
  }
  if (isOver(load.data)) return <Navigate to={`/laporan/${id}`} replace />;
  return <RoomInner key={id} session={load.data} />;
}

function RoomInner({ session: cfg }: { session: Session }) {
  const { t } = useI18n();
  const nav = useNavigate();
  const info = typeInfo(cfg.type);
  const who = info.interviewer;
  const name = INTERVIEWERS[who].name;
  const lipsync = useMemo(() => new LipSync(), []);
  const voiceSupported = useMemo(() => voiceAnswerSupported(cfg.voice.listen), [cfg.voice.listen]);

  const [micOn, setMicOn] = useState(true);
  const [camOn, setCamOn] = useState(cfg.camera);
  const [ccOn, setCcOn] = useState(false);
  const [muted, setMuted] = useState(false);
  const [panel, setPanel] = useState(false);
  const [typeMode, setTypeMode] = useState(!voiceSupported);
  const [draft, setDraft] = useState("");
  /** Sebagian jawaban diketik, jadi kecepatan bicaranya tidak bisa diukur. */
  const typed = useRef(false);
  const [answerError, setAnswerError] = useState("");
  const [confirmEnd, setConfirmEnd] = useState(false);
  const [ending, setEnding] = useState<"idle" | "busy" | "failed">("idle");
  const [now, setNow] = useState(Date.now());

  const onMyTurn = useCallback(() => {
    setDraft("");
    setAnswerError("");
    typed.current = false;
    resetStt.current();
  }, []);
  const onDone = useCallback(() => nav(`/laporan/${cfg.id}`, { replace: true }), [cfg.id, nav]);
  const { stage, turns, phase, caption, startedAt, submit, end, retry } = useInterview({ session: cfg, voice: who, muted, lipsync, onMyTurn, onDone });

  const mic = useMicLevel(micOn);
  const cam = useCamera(camOn);
  const listeningByVoice = stage === "user" && micOn && !typeMode && voiceSupported;
  const stt = useSpeechToText(listeningByVoice, { sessionId: cfg.id, cloud: cfg.voice.listen, stream: mic.stream });
  const resetStt = useRef(stt.reset);
  resetStt.current = stt.reset;

  const videoRef = useRef<HTMLVideoElement>(null);
  const answerRef = useRef<HTMLTextAreaElement>(null);
  const listEnd = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (videoRef.current) videoRef.current.srcObject = cam.stream;
  }, [cam.stream]);

  // Mikrofon atau pengenalan suara tidak jalan: pindah ke mode ketik supaya sesi tetap bisa jalan.
  useEffect(() => {
    if (mic.state === "denied" || mic.state === "unsupported" || stt.failed) setTypeMode(true);
  }, [mic.state, stt.failed]);

  // Berpindah antara suara dan ketikan membawa jawaban yang sudah ada.
  const wasListening = useRef(false);
  const heard = useRef("");
  if (listeningByVoice) heard.current = stt.text;
  const draftRef = useRef(draft);
  draftRef.current = draft;
  useEffect(() => {
    if (stage === "user" && listeningByVoice !== wasListening.current) {
      if (listeningByVoice) {
        if (draftRef.current.trim()) {
          typed.current = true;
          resetStt.current(draftRef.current.trim());
        }
      } else if (heard.current) {
        setDraft(heard.current);
      }
    }
    wasListening.current = listeningByVoice;
    if (stage !== "user") heard.current = "";
  }, [listeningByVoice, stage]);

  useEffect(() => {
    const iv = window.setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(iv);
  }, []);

  useEffect(() => {
    listEnd.current?.scrollIntoView({ block: "end" });
  }, [turns, panel]);

  const sendTyped = () => {
    const text = draft.trim();
    if (!text) {
      setAnswerError(t.room.answerEmpty);
      answerRef.current?.focus();
      return;
    }
    submit(text, "text");
  };

  const [finishing, setFinishing] = useState(false);
  const sendVoice = async () => {
    if (finishing) return;
    setFinishing(true);
    const text = await stt.finish(); // tunggu kata terakhir
    setFinishing(false);
    if (!text) {
      setAnswerError(t.room.answerEmpty);
      return;
    }
    if (typed.current) submit(text, "text");
    else submit(text, "voice", stt.spokenMs());
  };

  const endNow = async () => {
    setEnding("busy");
    try {
      await end();
    } catch {
      setEnding("failed");
    }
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
        <ol className="hidden items-center gap-1 lg:flex" aria-label={t.room.phaseLabel} data-testid="phase-stepper">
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
          <div className="relative min-h-0 flex-1 overflow-hidden rounded-2xl bg-gradient-to-b from-brand to-room">
            <GembulInterviewer persona={cfg.persona} state={avatarState} lipsync={lipsync} className="!absolute inset-0" />
            <div className={`absolute inset-0 rounded-2xl ring-4 ring-inset ${stage === "ai" ? "ring-lime/70" : "ring-transparent"}`} style={{ transition: "box-shadow 300ms" }} aria-hidden="true" />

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

            <span className="absolute bottom-4 left-4 hidden rounded-lg bg-black/50 sm:block px-3 py-1.5 text-sm font-semibold backdrop-blur">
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
                  lang={stage === "ai" ? "en" : undefined}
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
              className="absolute bottom-3 right-3 h-20 w-24 cursor-grab overflow-hidden rounded-2xl border border-white/15 bg-tile-2 shadow-xl active:cursor-grabbing sm:bottom-4 sm:right-4 sm:h-36 sm:w-52"
              data-testid="self-tile"
            >
              {camOn && cam.state === "granted" ? (
                <video ref={videoRef} autoPlay muted playsInline className="h-full w-full scale-x-[-1] object-cover" />
              ) : (
                <div className="flex h-full items-center justify-center">
                  <span
                    className="flex h-10 w-10 items-center justify-center rounded-full bg-brand font-display text-lg sm:h-14 sm:w-14 sm:text-xl font-bold text-white"
                    style={{ boxShadow: micOn ? `0 0 0 ${2 + mic.level * 14}px rgba(222,183,111,0.5)` : "none", transition: "box-shadow 80ms" }}
                  >
                    {t.room.you.slice(0, 1)}
                  </span>
                </div>
              )}
              <span className="absolute bottom-1 left-1.5 flex items-center gap-1 text-xs sm:bottom-1.5 sm:left-2 font-semibold">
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
                  <Loader2 className="h-9 w-9 animate-spin text-lime" aria-hidden="true" />
                  <p className="font-display text-xl font-bold">{stage === "connecting" ? fmt(t.room.connecting, { name }) : t.room.finishing}</p>
                  {stage === "connecting" && <p className="text-room-muted">{t.room.connectingSub}</p>}
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {/* Area menjawab */}
          <AnimatePresence>
            {stage === "offline" && (
              <motion.div
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, transition: { duration: 0.12 } }}
                className="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-tile p-4"
                role="alert"
                data-testid="room-offline"
              >
                <p className="max-w-xl text-[15px]">{t.room.offline}</p>
                <Button variant="lime" onClick={retry} data-testid="room-retry">{t.common.retry}</Button>
              </motion.div>
            )}
            {stage === "user" && (
              <motion.section
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: 8, transition: { duration: 0.12 } }}
                className="mt-3 rounded-2xl bg-tile p-4"
                aria-label={t.room.answerLabel}
                data-testid="answer-dock"
              >
                {currentQuestion && (
                  <p className="mb-3 text-[15px] font-medium" lang="en" data-testid="asked">{currentQuestion}</p>
                )}
                {listeningByVoice ? (
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
                    <div className="min-w-0 flex-1">
                      <p className="text-xs font-bold text-room-muted">{t.room.liveTranscript}</p>
                      <p className="mt-1 max-h-32 min-h-6 overflow-y-auto text-[15px]" aria-live="polite" data-testid="live-transcript">
                        {stt.finalText || stt.interim ? (
                          <>
                            {stt.finalText} <span className="text-room-muted">{stt.interim}</span>
                          </>
                        ) : (
                          <span className="text-room-muted">{t.room.waitingVoice}</span>
                        )}
                      </p>
                      {answerError && <p role="alert" className="mt-1 text-sm font-semibold text-[#f0a493]">{answerError}</p>}
                    </div>
                    <div className="flex gap-2">
                      <Button variant="ghost" size="sm" className="text-room-text hover:bg-white/10" onClick={() => setTypeMode(true)} data-testid="switch-type">
                        <Keyboard className="h-4 w-4" aria-hidden="true" /> {t.room.typeInstead}
                      </Button>
                      <Button variant="lime" onClick={sendVoice} disabled={finishing} data-testid="done-answering">
                        {t.room.done}
                      </Button>
                    </div>
                  </div>
                ) : (
                  <div>
                    <label htmlFor="answer" className="text-xs font-bold text-room-muted">{t.room.answerLabel}</label>
                    {!micOn && !typeMode && <p className="mt-1 text-sm text-room-muted">{t.room.micMuted}</p>}
                    <div className="mt-2 flex flex-col gap-3 sm:flex-row sm:items-end">
                      <textarea
                        id="answer"
                        ref={answerRef}
                        autoFocus
                        value={draft}
                        onChange={(e) => {
                          setDraft(e.target.value);
                          typed.current = true;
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
                        className="min-h-24 flex-1 resize-none rounded-2xl border border-room-line bg-room px-4 py-3 text-[15px] text-room-text placeholder:text-room-muted focus:border-lime focus:outline-none"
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
                    {answerError && <p id="answer-error" role="alert" className="mt-2 text-sm font-semibold text-[#f0a493]" data-testid="answer-error">{answerError}</p>}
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
              className="absolute inset-x-3 bottom-24 top-20 z-20 flex flex-col rounded-2xl bg-tile p-4 shadow-2xl lg:static lg:w-96"
              aria-label={t.room.transcript}
              data-testid="transcript-panel"
            >
              <h2 className="font-sans text-sm font-bold text-room-muted">{t.room.question}</h2>
              <p className="mt-2 rounded-2xl bg-room p-3 text-[15px]" lang="en">{currentQuestion ?? "..."}</p>
              <h2 className="mt-5 font-sans text-sm font-bold text-room-muted">{t.room.transcript}</h2>
              <div className="mt-2 min-h-0 flex-1 space-y-3 overflow-y-auto pr-1">
                {turns.length === 0 && <p className="text-room-muted">{t.room.transcriptEmpty}</p>}
                {turns.map((x) => (
                  <div key={x.seq} className={x.speaker === "ai" ? "" : "pl-6"}>
                    <p className={`text-xs font-bold ${x.speaker === "ai" ? "text-lime" : "text-[#b4d3d8]"}`}>{x.speaker === "ai" ? name : t.room.you}</p>
                    <p className="text-[15px] leading-relaxed" lang={x.speaker === "ai" ? "en" : undefined}>{x.text}</p>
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
        {ending === "failed" && <p role="alert" className="mt-3 font-medium text-[#f0a493]" data-testid="end-error">{t.common.offline}</p>}
        <div className="mt-6 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
          <Button variant="ghost" className="text-room-text hover:bg-white/10" onClick={() => setConfirmEnd(false)} data-testid="end-cancel">
            {t.room.endCancel}
          </Button>
          <Button variant="danger" onClick={endNow} disabled={ending === "busy"} data-testid="end-confirm">
            {t.room.endConfirm}
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
