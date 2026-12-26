import { ArrowLeft, ArrowRight, Camera, Check, Lightbulb, Mic, Volume2 } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { GembulPortrait } from "../components/GembulInterviewer";
import { SiteHeader } from "../components/SiteChrome";
import { Button, Pill } from "../components/ui";
import { fmt, useI18n } from "../i18n";
import { api, errorKind } from "../lib/api";
import { INTERVIEW_TYPES, INTERVIEWERS, availableType, typeInfo } from "../lib/catalog";
import { LipSync } from "../lib/lipsync";
import { useMicLevel, voiceAnswerSupported } from "../lib/media";
import type { InterviewType, Level, Persona, Session } from "../lib/types";
import { speak, type Speech } from "../lib/voice";

const STEPS = 4;

function LevelMeter({ level, bars = 12 }: { level: number; bars?: number }) {
  return (
    <div className="flex h-8 items-end gap-1" aria-hidden="true">
      {Array.from({ length: bars }, (_, i) => {
        const on = level * bars * 1.4 > i;
        return <span key={i} className={`w-2 rounded-full ${on ? "bg-brand" : "bg-ink/10"}`} style={{ height: `${30 + (i / bars) * 70}%`, transition: "background-color 80ms" }} />;
      })}
    </div>
  );
}

/** Hasil membaca lowongan: apa yang akan diuji, dan kalimat lowongan yang menjadi alasannya. */
function PlanPreview({ session }: { session: Session }) {
  const { t } = useI18n();
  const { competencies, source, reason } = session.plan;
  if (source === "standard") {
    return (
      <div data-testid="plan-standard">
        <h1 id="step-title" className="text-4xl font-semibold">{t.setup.planStandardTitle}</h1>
        <p className="mt-3 max-w-xl text-lg text-ink-soft">{reason === "job_description_too_short" ? t.setup.planTooShort : t.setup.planUnavailable}</p>
      </div>
    );
  }
  return (
    <div data-testid="plan-job">
      <h1 id="step-title" className="text-4xl font-semibold">{t.setup.planTitle}</h1>
      <p className="mt-3 max-w-xl text-lg text-ink-soft">{t.setup.planLead}</p>
      <ol className="mt-8 divide-y divide-line border-y border-line">
        {competencies.map((c) => (
          <li key={c.id} className="grid gap-1 py-5 sm:grid-cols-[220px_1fr] sm:gap-6">
            <span className="text-lg font-semibold">{c.name}</span>
            <q className="text-ink-soft">{c.job_quote}</q>
          </li>
        ))}
      </ol>
    </div>
  );
}

export default function Setup() {
  const { t } = useI18n();
  const nav = useNavigate();
  const [params] = useSearchParams();

  const [step, setStep] = useState(0);
  const [dir, setDir] = useState(1);
  const [type, setType] = useState<InterviewType | null>(() => availableType(params.get("tipe")));
  const [role, setRole] = useState("");
  const [jd, setJd] = useState("");
  const [level, setLevel] = useState<Level>("junior");
  const [persona, setPersona] = useState<Persona>("friendly");
  const [camera, setCamera] = useState(false);
  const [consent, setConsent] = useState(false);
  const [micTest, setMicTest] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const mic = useMicLevel(micTest);
  const [cloudVoice, setCloudVoice] = useState(false);
  useEffect(() => {
    let gone = false;
    api.voice().then((v) => !gone && setCloudVoice(v.listen), () => undefined);
    return () => {
      gone = true;
    };
  }, []);
  const voiceOk = voiceAnswerSupported(cloudVoice);

  const lipsync = useMemo(() => new LipSync(), []);
  const [testing, setTesting] = useState(false);
  const sound = useRef<Speech | null>(null);
  useEffect(() => () => sound.current?.cancel(), []);

  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState("");
  /** Sudah dibuat di server, tapi rencananya masih dibaca user sebelum masuk. */
  const [created, setCreated] = useState<Session | null>(null);

  useEffect(() => {
    window.scrollTo({ top: 0 });
  }, [step, created]);

  const info = type ? typeInfo(type) : null;
  const interviewer = info ? INTERVIEWERS[info.interviewer] : INTERVIEWERS.bella;

  const validate = (s: number) => {
    const e: Record<string, string> = {};
    if (s === 0 && !type) e.type = t.setup.typeRequired;
    if (s === 1 && role.trim().length < 2) e.role = t.setup.roleError;
    if (s === 2 && !consent) e.consent = t.setup.consentError;
    setErrors(e);
    return Object.keys(e).length === 0;
  };

  const go = (to: number) => {
    if (busy || (to > step && !validate(step))) return;
    setErrors({});
    setFailed("");
    setDir(to > step ? 1 : -1);
    setStep(to);
    if (micTest && to !== 2) setMicTest(false);
  };

  const testSpeaker = () => {
    setTesting(true);
    sound.current = speak(
      "Hi, I'm Gembul. If you can hear me clearly, you're ready.",
      { voice: info?.interviewer ?? "bella", muted: false },
      { onWord: (_, w, d) => lipsync.speakWord(w, d), onEnd: () => setTesting(false) },
    );
  };

  const start = async () => {
    if (busy || !type || !validate(2)) return;
    setBusy(true);
    setFailed("");
    try {
      const session = await api.create({ type, role, jd, level, persona, camera });
      if (jd.trim()) setCreated(session);
      else nav(`/sesi/${session.id}`);
    } catch (e) {
      setFailed(errorKind(e) === "invalid" ? t.setup.createInvalid : t.common.offline);
    } finally {
      setBusy(false);
    }
  };

  const discardPlan = () => {
    // Sesi yang tidak jadi dipakai tidak perlu tertinggal di server. Gagal pun tidak mengganggu user.
    if (created) void api.remove(created.id).catch(() => undefined);
    setCreated(null);
  };

  const typeRefs = useRef<Partial<Record<InterviewType, HTMLButtonElement | null>>>({});
  const openTypes = INTERVIEW_TYPES.filter((it) => it.available).map((it) => it.id);
  const onTypeKey = (e: KeyboardEvent) => {
    const move = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (!move) return;
    e.preventDefault();
    const from = openTypes.indexOf(type ?? openTypes[0]);
    const to = openTypes[(from + move + openTypes.length) % openTypes.length];
    setType(to);
    setErrors({});
    typeRefs.current[to]?.focus();
  };

  const typeNames: Record<InterviewType, string> = {
    screening: t.types.screening,
    behavioral: t.types.behavioral,
    technical: t.types.technical,
    final: t.types.final,
  };
  const typeDesc: Record<InterviewType, string> = {
    screening: t.types.screeningD,
    behavioral: t.types.behavioralD,
    technical: t.types.technicalD,
    final: t.types.finalD,
  };

  return (
    <div className="min-h-screen">
      <SiteHeader />
      <main id="main" className="container-page max-w-3xl pb-24 pt-8">
        {/* Progres */}
        <div className="flex items-center justify-between gap-4">
          <p className="text-sm font-bold text-ink-soft" data-testid="setup-progress">
            {fmt(t.setup.stepOf, { n: step + 1, total: STEPS })}
          </p>
          <ol className="flex gap-2" aria-label={t.setup.progress}>
            {t.setup.steps.map((label, i) => (
              <li key={label} className="flex items-center gap-2">
                <span
                  className={`flex h-8 min-w-8 items-center justify-center rounded-full px-2 text-xs font-bold ${
                    i < step ? "bg-brand text-white" : i === step ? "bg-lime text-ink" : "bg-ink/8 text-ink-soft"
                  }`}
                  aria-current={i === step ? "step" : undefined}
                >
                  {i < step ? <Check className="h-4 w-4" aria-label={label} /> : i + 1}
                </span>
                <span className={`hidden text-sm font-semibold sm:inline ${i === step ? "" : "text-ink-soft"}`}>{label}</span>
              </li>
            ))}
          </ol>
        </div>
        <div className="mt-4 h-2 overflow-hidden rounded-full bg-ink/8">
          <motion.div className="h-full rounded-full bg-brand" initial={false} animate={{ width: `${((step + 1) / STEPS) * 100}%` }} transition={{ type: "spring", stiffness: 120, damping: 20 }} />
        </div>

        <div className="relative mt-10">
          <AnimatePresence mode="wait" custom={dir} initial={false}>
            <motion.section
              key={created ? "plan" : step}
              custom={dir}
              initial={{ opacity: 0, x: dir * 40 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: dir * -40, transition: { duration: 0.15 } }}
              transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
              aria-labelledby="step-title"
            >
              {created && <PlanPreview session={created} />}
              {step === 0 && (
                <div>
                  <h1 id="step-title" className="text-4xl font-semibold">{t.setup.typeTitle}</h1>
                  <p className="mt-2 text-ink-soft">{t.setup.typeLead}</p>
                  <div role="radiogroup" aria-label={t.setup.typeTitle} onKeyDown={onTypeKey} className="mt-8 grid gap-4 sm:grid-cols-2">
                    {INTERVIEW_TYPES.map((it) => {
                      const selected = type === it.id;
                      return (
                        <motion.button
                          key={it.id}
                          type="button"
                          role="radio"
                          ref={(el) => {
                            typeRefs.current[it.id] = el;
                          }}
                          tabIndex={it.id === (type ?? openTypes[0]) ? 0 : -1}
                          aria-checked={selected}
                          disabled={!it.available}
                          onClick={() => {
                            setType(it.id);
                            setErrors({});
                          }}
                          whileTap={it.available ? { scale: 0.98 } : undefined}
                          data-testid={`setup-type-${it.id}`}
                          className={`relative rounded-2xl border p-5 text-left ${
                            !it.available
                              ? "border-dashed border-ink/20 bg-white/50 opacity-70"
                              : selected
                                ? "border-brand bg-brand text-room-text"
                                : "border-ink/15 bg-white hover:border-ink/50"
                          }`}
                        >
                          <div className="flex items-start justify-between">
                            <h2 className="font-display text-xl font-bold">{typeNames[it.id]}</h2>
                            {selected ? (
                              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-lime text-ink"><Check className="h-4 w-4" aria-hidden="true" /></span>
                            ) : !it.available ? (
                              <Pill tone="muted">{t.types.soon}</Pill>
                            ) : null}
                          </div>
                          <p className={`mt-2 text-[15px] ${selected ? "text-room-text/85" : "text-ink-soft"}`}>{typeDesc[it.id]}</p>
                          <p className="mt-4 text-sm font-bold">
                            {it.minutes} {t.types.minutes}
                          </p>
                        </motion.button>
                      );
                    })}
                  </div>
                  {errors.type && <p role="alert" className="mt-4 font-semibold text-danger" data-testid="error-type">{errors.type}</p>}
                </div>
              )}

              {step === 1 && (
                <div>
                  <h1 id="step-title" className="text-4xl font-semibold">{t.setup.detailTitle}</h1>
                  <p className="mt-2 text-ink-soft">{t.setup.detailLead}</p>
                  <div className="mt-8 space-y-7">
                    <div>
                      <label htmlFor="role" className="font-bold">{t.setup.role}</label>
                      <input
                        id="role"
                        className="field mt-2"
                        value={role}
                        maxLength={80}
                        onChange={(e) => setRole(e.target.value)}
                        placeholder={t.setup.rolePh}
                        aria-invalid={!!errors.role}
                        aria-describedby={errors.role ? "role-error" : undefined}
                        autoComplete="organization-title"
                        data-testid="input-role"
                      />
                      {errors.role && <p id="role-error" role="alert" className="mt-2 text-sm font-semibold text-danger">{errors.role}</p>}
                    </div>
                    <div>
                      <label htmlFor="jd" className="font-bold">{t.setup.jd}</label>
                      <textarea
                        id="jd"
                        className="field mt-2 min-h-36 resize-y"
                        value={jd}
                        maxLength={6000}
                        onChange={(e) => setJd(e.target.value)}
                        placeholder={t.setup.jdPh}
                        aria-describedby="jd-help"
                        data-testid="input-jd"
                      />
                      <p id="jd-help" className="mt-1.5 text-sm text-ink-soft">{fmt(t.setup.jdHelp, { n: jd.length })}</p>
                    </div>
                    <fieldset>
                      <legend className="font-bold">{t.setup.level}</legend>
                      <div className="mt-2 flex flex-wrap gap-2">
                        {(["junior", "mid", "senior"] as Level[]).map((l) => (
                          <label key={l} className={`inline-flex min-h-11 items-center rounded-lg border px-4 font-semibold has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-brand ${level === l ? "border-ink bg-ink text-paper" : "border-ink/15 bg-white hover:border-ink/40"}`}>
                            <input type="radio" name="level" value={l} checked={level === l} onChange={() => setLevel(l)} className="sr-only" data-testid={`level-${l}`} />
                            {t.setup.levels[l]}
                          </label>
                        ))}
                      </div>
                    </fieldset>
                    <fieldset>
                      <legend className="font-bold">{t.setup.persona}</legend>
                      <div className="mt-2 grid gap-3 sm:grid-cols-2">
                        {(["friendly", "firm"] as Persona[]).map((p) => (
                          <label key={p} className={`flex gap-3 rounded-2xl border p-4 ${persona === p ? "border-ink bg-brand-tint" : "border-ink/15 bg-white hover:border-ink/40"}`}>
                            <input type="radio" name="persona" value={p} checked={persona === p} onChange={() => setPersona(p)} className="mt-1 h-5 w-5 accent-brand" data-testid={`persona-${p}`} />
                            <span>
                              <span className="block font-bold">{t.setup.personas[p]}</span>
                              <span className="block text-sm text-ink-soft">{t.setup.personaD[p]}</span>
                            </span>
                          </label>
                        ))}
                      </div>
                    </fieldset>
                    <fieldset>
                      <legend className="font-bold">{t.setup.lang}</legend>
                      <div className="mt-2 flex flex-wrap gap-2">
                        <label className="inline-flex min-h-11 items-center rounded-lg border border-line bg-ink px-4 font-semibold text-paper">
                          <input type="radio" name="lang" value="en" checked readOnly className="sr-only" />
                          {t.setup.langs.en}
                        </label>
                        <span className="inline-flex min-h-11 items-center gap-2 rounded-lg border border-dashed border-ink/20 px-4 font-semibold text-ink-soft" aria-disabled="true">
                          {t.setup.langs.id} <Pill tone="muted">{t.setup.soon}</Pill>
                        </span>
                      </div>
                    </fieldset>
                  </div>
                </div>
              )}

              {step === 2 && (
                <div>
                  <h1 id="step-title" className="text-4xl font-semibold">{t.setup.deviceTitle}</h1>
                  <p className="mt-2 text-ink-soft">{t.setup.deviceLead}</p>
                  <div className="mt-8 space-y-4">
                    <div className="rounded-2xl border border-line bg-white p-5">
                      <div className="flex flex-wrap items-center justify-between gap-4">
                        <div className="flex items-center gap-3">
                          <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-brand-tint text-brand"><Mic className="h-5 w-5" aria-hidden="true" /></span>
                          <h2 className="font-sans text-lg font-bold">{t.setup.mic}</h2>
                        </div>
                        <Button variant={micTest ? "outline" : "primary"} size="sm" onClick={() => setMicTest((v) => !v)} data-testid="mic-test">
                          {micTest ? t.setup.micStop : t.setup.micTest}
                        </Button>
                      </div>
                      {micTest && mic.state === "granted" && (
                        <div className="mt-4 flex items-center gap-4">
                          <LevelMeter level={mic.level} />
                          <p className="text-sm text-ink-soft">{t.setup.micHint}</p>
                        </div>
                      )}
                      {mic.state === "denied" && <p role="alert" className="mt-3 text-sm font-semibold text-warn">{t.setup.micDenied}</p>}
                      {mic.state === "unsupported" && <p role="alert" className="mt-3 text-sm font-semibold text-warn">{t.setup.micUnsupported}</p>}
                      {!voiceOk && <p className="mt-3 text-sm text-ink-soft" data-testid="voice-note">{t.setup.voiceNote}</p>}
                    </div>

                    <div className="rounded-2xl border border-line bg-white p-5">
                      <div className="flex items-center gap-3">
                        <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-coral-tint text-coral"><Camera className="h-5 w-5" aria-hidden="true" /></span>
                        <h2 className="font-sans text-lg font-bold">{t.setup.camera}</h2>
                      </div>
                      <label className="mt-4 flex items-center gap-3 font-semibold">
                        <input type="checkbox" checked={camera} onChange={(e) => setCamera(e.target.checked)} className="h-5 w-5 accent-brand" data-testid="camera-toggle" />
                        {t.setup.cameraOn}
                      </label>
                      <p className="mt-1 text-sm text-ink-soft">{t.setup.cameraHint}</p>
                    </div>

                    <div className="flex flex-wrap items-center gap-5 rounded-2xl border border-line bg-white p-5">
                      <div className="h-24 w-24 overflow-hidden rounded-2xl bg-brand-tint">
                        <GembulPortrait persona={persona} state={testing ? "speaking" : "idle"} lipsync={lipsync} className="h-full w-full" />
                      </div>
                      <div className="flex-1">
                        <div className="flex items-center gap-2">
                          <Volume2 className="h-5 w-5 text-brand" aria-hidden="true" />
                          <h2 className="font-sans text-lg font-bold">{t.setup.speaker}</h2>
                        </div>
                        <p className="text-sm text-ink-soft">{t.setup.speakerHint}</p>
                      </div>
                      <Button variant="outline" size="sm" onClick={testSpeaker} disabled={testing} data-testid="speaker-test">
                        {t.setup.speakerTest}
                      </Button>
                    </div>

                    <label className={`flex gap-3 rounded-2xl border p-5 ${errors.consent ? "border-danger bg-red-50" : "border-ink/15 bg-white"}`}>
                      <input
                        type="checkbox"
                        checked={consent}
                        onChange={(e) => {
                          setConsent(e.target.checked);
                          if (e.target.checked) setErrors({});
                        }}
                        className="mt-0.5 h-5 w-5 shrink-0 accent-brand"
                        aria-invalid={!!errors.consent}
                        aria-describedby={errors.consent ? "consent-error" : undefined}
                        data-testid="consent"
                      />
                      <span className="font-semibold">{t.setup.consent}</span>
                    </label>
                    {errors.consent && <p id="consent-error" role="alert" className="text-sm font-semibold text-danger" data-testid="error-consent">{errors.consent}</p>}
                  </div>
                </div>
              )}

              {!created && step === 3 && info && (
                <div>
                  <h1 id="step-title" className="text-4xl font-semibold">{t.setup.reviewTitle}</h1>
                  <p className="mt-2 text-ink-soft">{t.setup.reviewLead}</p>
                  <div className="mt-8 overflow-hidden rounded-2xl border border-line bg-white">
                    <div className="flex items-center gap-4 bg-room p-5 text-room-text">
                      <div className="h-20 w-20 overflow-hidden rounded-2xl bg-gradient-to-b from-brand to-brand-deep">
                        <GembulPortrait persona={persona} state="idle" className="h-full w-full" />
                      </div>
                      <div>
                        <p className="font-display text-2xl font-bold">{interviewer.name}</p>
                        <p className="text-room-muted">{t.common[interviewer.titleKey]}</p>
                      </div>
                    </div>
                    <dl className="divide-y divide-line">
                      {[
                        [t.setup.reviewType, typeNames[info.id], 0],
                        [t.setup.reviewRole, role, 1],
                        [t.setup.reviewPersona, t.setup.personas[persona], 1],
                        [t.setup.reviewDuration, `${info.minutes} ${t.types.minutes}`, -1],
                      ].map(([k, v, editStep]) => (
                        <div key={k as string} className="flex items-center justify-between gap-4 px-5 py-4">
                          <dt className="text-ink-soft">{k}</dt>
                          <dd className="flex items-center gap-3 text-right font-bold">
                            {v}
                            {(editStep as number) >= 0 && (
                              <button type="button" onClick={() => go(editStep as number)} className="min-h-10 rounded-full px-3 text-sm font-bold text-brand hover:bg-brand-tint" data-testid={`edit-${editStep}`}>
                                {t.setup.edit}
                              </button>
                            )}
                          </dd>
                        </div>
                      ))}
                    </dl>
                  </div>
                  <p className="mt-6 flex gap-3 rounded-2xl bg-lime/25 p-4 text-[15px]">
                    <Lightbulb className="mt-0.5 h-5 w-5 shrink-0 text-warn" aria-hidden="true" /> {t.setup.tips}
                  </p>
                </div>
              )}
            </motion.section>
          </AnimatePresence>
        </div>

        {failed && <p role="alert" className="mt-8 rounded-xl bg-coral-tint p-4 font-medium text-coral" data-testid="create-error">{failed}</p>}
        {busy && jd.trim() && <p role="status" className="mt-8 text-ink-soft" data-testid="planning">{t.setup.planning}</p>}
        <div className="mt-10 flex items-center justify-between gap-3 border-t border-line pt-6">
          {created ? (
            <Button variant="ghost" onClick={discardPlan} data-testid="plan-back">
              <ArrowLeft className="h-5 w-5" aria-hidden="true" /> {t.setup.back}
            </Button>
          ) : step > 0 ? (
            <Button variant="ghost" onClick={() => go(step - 1)} disabled={busy} data-testid="setup-back">
              <ArrowLeft className="h-5 w-5" aria-hidden="true" /> {t.setup.back}
            </Button>
          ) : (
            <span />
          )}
          {created ? (
            <Button variant="lime" size="lg" onClick={() => nav(`/sesi/${created.id}`)} data-testid="plan-enter">
              {t.setup.enter} <ArrowRight className="h-5 w-5" aria-hidden="true" />
            </Button>
          ) : step < STEPS - 1 ? (
            <Button onClick={() => go(step + 1)} data-testid="setup-next">
              {t.setup.next} <ArrowRight className="h-5 w-5" aria-hidden="true" />
            </Button>
          ) : (
            <Button variant="lime" size="lg" onClick={start} disabled={busy} data-testid="setup-enter">
              {busy ? t.setup.entering : jd.trim() ? t.setup.readJob : t.setup.enter} <ArrowRight className="h-5 w-5" aria-hidden="true" />
            </Button>
          )}
        </div>
      </main>
    </div>
  );
}
