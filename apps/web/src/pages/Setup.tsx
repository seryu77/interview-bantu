import { ArrowLeft, ArrowRight, Camera, Check, Lightbulb, Mic, Volume2 } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useEffect, useMemo, useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import GembulInterviewer from "../components/GembulInterviewer";
import proRamah from "../assets/gembul/pro-ramah.svg";
import proTegas from "../assets/gembul/pro-tegas.svg";
import Gembul, { type GembulMood } from "../components/Gembul";
import { SiteHeader } from "../components/SiteChrome";
import { Button, Pill } from "../components/ui";
import { fmt, useI18n } from "../i18n";
import { INTERVIEW_TYPES, INTERVIEWERS, typeInfo } from "../lib/catalog";
import { LipSync } from "../lib/lipsync";
import { speechRecognitionSupported, useMicLevel } from "../lib/media";
import { createSession, newId } from "../lib/store";
import type { InterviewType, Level, Persona } from "../lib/types";
import { speak } from "../lib/voice";

const STEPS = 4;
const STEP_MOODS: GembulMood[] = ["santai", "cv", "mic", "semangat"];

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

export default function Setup() {
  const { t } = useI18n();
  const nav = useNavigate();
  const [params] = useSearchParams();
  const preset = params.get("tipe") as InterviewType | null;

  const [step, setStep] = useState(0);
  const [dir, setDir] = useState(1);
  const [type, setType] = useState<InterviewType | null>(preset && typeInfo(preset).available ? preset : null);
  const [role, setRole] = useState("");
  const [jd, setJd] = useState("");
  const [level, setLevel] = useState<Level>("junior");
  const [persona, setPersona] = useState<Persona>("friendly");
  const [camera, setCamera] = useState(false);
  const [consent, setConsent] = useState(false);
  const [micTest, setMicTest] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const mic = useMicLevel(micTest);
  const voiceOk = useMemo(speechRecognitionSupported, []);

  const lipsync = useMemo(() => new LipSync(), []);
  const [testing, setTesting] = useState(false);

  useEffect(() => {
    window.scrollTo({ top: 0 });
  }, [step]);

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
    if (to > step && !validate(step)) return;
    setErrors({});
    setDir(to > step ? 1 : -1);
    setStep(to);
    if (micTest && to !== 2) setMicTest(false);
  };

  const testSpeaker = () => {
    setTesting(true);
    speak(
      "Hi, I'm Gembul. If you can hear me clearly, you're ready.",
      { voice: info?.interviewer ?? "bella", muted: false },
      { onWord: (_, w, d) => lipsync.speakWord(w, d), onEnd: () => setTesting(false) },
    );
  };

  const start = () => {
    if (!type || !validate(2)) return;
    const id = newId();
    createSession({ id, type, role: role.trim(), jd: jd.trim(), level, persona, lang: "en", camera, createdAt: Date.now() });
    nav(`/sesi/${id}`);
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
      <main id="main" className="container-page max-w-5xl pb-24 pt-6">
        <div className="md:grid md:grid-cols-[minmax(0,1fr)_200px] md:gap-10">
        <div className="min-w-0">
        {/* Progres */}
        <div className="flex items-center justify-between gap-4">
          <p className="text-sm font-bold text-ink-soft" data-testid="setup-progress">
            {fmt(t.setup.stepOf, { n: step + 1, total: STEPS })}
          </p>
          <ol className="flex gap-2" aria-label="Progres">
            {t.setup.steps.map((label, i) => (
              <li key={label} className="flex items-center gap-2">
                <span
                  className={`flex h-8 min-w-8 items-center justify-center rounded-full px-2 text-xs font-bold ${
                    i < step ? "bg-brand text-white" : i === step ? "bg-lime text-ink ring-2 ring-ink" : "bg-ink/8 text-ink-soft"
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
              key={step}
              custom={dir}
              initial={{ opacity: 0, x: dir * 40 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: dir * -40, transition: { duration: 0.15 } }}
              transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
              aria-labelledby="step-title"
            >
              {step === 0 && (
                <div>
                  <h1 id="step-title" className="text-4xl font-extrabold">{t.setup.typeTitle}</h1>
                  <p className="mt-2 text-ink-soft">{t.setup.typeLead}</p>
                  <div role="radiogroup" aria-label={t.setup.typeTitle} className="mt-8 grid gap-4 sm:grid-cols-2">
                    {INTERVIEW_TYPES.map((it) => {
                      const selected = type === it.id;
                      return (
                        <motion.button
                          key={it.id}
                          type="button"
                          role="radio"
                          aria-checked={selected}
                          disabled={!it.available}
                          onClick={() => {
                            setType(it.id);
                            setErrors({});
                          }}
                          whileTap={it.available ? { scale: 0.98 } : undefined}
                          data-testid={`setup-type-${it.id}`}
                          className={`relative rounded-3xl border-2 p-5 text-left ${
                            !it.available
                              ? "border-dashed border-ink/20 bg-white/50 opacity-70"
                              : selected
                                ? "border-ink bg-lime shadow-[0_5px_0_#15132b]"
                                : "border-ink/15 bg-white hover:border-ink/50"
                          }`}
                        >
                          <div className="flex items-start justify-between">
                            <h2 className="font-display text-xl font-bold">{typeNames[it.id]}</h2>
                            {selected ? (
                              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-ink text-lime"><Check className="h-4 w-4" aria-hidden="true" /></span>
                            ) : !it.available ? (
                              <Pill tone="muted">{t.types.soon}</Pill>
                            ) : null}
                          </div>
                          <p className={`mt-2 text-[15px] ${selected ? "text-ink" : "text-ink-soft"}`}>{typeDesc[it.id]}</p>
                          <p className="mt-4 text-sm font-bold">
                            {it.minutes} {t.types.minutes} · {INTERVIEWERS[it.interviewer].name}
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
                  <h1 id="step-title" className="text-4xl font-extrabold">{t.setup.detailTitle}</h1>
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
                          <label key={l} className={`inline-flex min-h-11 items-center rounded-full border-2 px-4 font-semibold ${level === l ? "border-ink bg-ink text-paper" : "border-ink/15 bg-white hover:border-ink/40"}`}>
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
                          <label key={p} className={`flex gap-3 rounded-2xl border-2 p-4 ${persona === p ? "border-ink bg-brand-tint" : "border-ink/15 bg-white hover:border-ink/40"}`}>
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
                        <label className="inline-flex min-h-11 items-center rounded-full border-2 border-ink bg-ink px-4 font-semibold text-paper">
                          <input type="radio" name="lang" value="en" checked readOnly className="sr-only" />
                          {t.setup.langs.en}
                        </label>
                        <span className="inline-flex min-h-11 items-center gap-2 rounded-full border-2 border-dashed border-ink/20 px-4 font-semibold text-ink-soft" aria-disabled="true">
                          {t.setup.langs.id} <Pill tone="muted">{t.setup.soon}</Pill>
                        </span>
                      </div>
                    </fieldset>
                  </div>
                </div>
              )}

              {step === 2 && (
                <div>
                  <h1 id="step-title" className="text-4xl font-extrabold">{t.setup.deviceTitle}</h1>
                  <p className="mt-2 text-ink-soft">{t.setup.deviceLead}</p>
                  <div className="mt-8 space-y-4">
                    <div className="rounded-3xl border-2 border-ink/15 bg-white p-5">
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

                    <div className="rounded-3xl border-2 border-ink/15 bg-white p-5">
                      <div className="flex items-center gap-3">
                        <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-coral-tint text-[#a3361d]"><Camera className="h-5 w-5" aria-hidden="true" /></span>
                        <h2 className="font-sans text-lg font-bold">{t.setup.camera}</h2>
                      </div>
                      <label className="mt-4 flex items-center gap-3 font-semibold">
                        <input type="checkbox" checked={camera} onChange={(e) => setCamera(e.target.checked)} className="h-5 w-5 accent-brand" data-testid="camera-toggle" />
                        {t.setup.cameraOn}
                      </label>
                      <p className="mt-1 text-sm text-ink-soft">{t.setup.cameraHint}</p>
                    </div>

                    <div className="flex flex-wrap items-center gap-5 rounded-3xl border-2 border-ink/15 bg-white p-5">
                      <div className="h-24 w-24 overflow-hidden rounded-2xl bg-brand-tint">
                        <GembulInterviewer persona={persona} state={testing ? "speaking" : "idle"} lipsync={lipsync} className="h-full w-full" />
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

                    <label className={`flex gap-3 rounded-3xl border-2 p-5 ${errors.consent ? "border-danger bg-red-50" : "border-ink/15 bg-white"}`}>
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

              {step === 3 && info && (
                <div>
                  <h1 id="step-title" className="text-4xl font-extrabold">{t.setup.reviewTitle}</h1>
                  <p className="mt-2 text-ink-soft">{t.setup.reviewLead}</p>
                  <div className="mt-8 overflow-hidden rounded-3xl border-2 border-ink bg-white shadow-[0_6px_0_#15132b]">
                    <div className="flex items-center gap-4 bg-room p-5 text-room-text">
                      <div className="h-20 w-20 overflow-hidden rounded-2xl bg-gradient-to-b from-[#2a3550] to-[#1b2131]">
                        <img src={persona === "firm" ? proTegas : proRamah} alt="" className="h-full w-full" draggable={false} />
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
                  <p className="mt-6 flex gap-3 rounded-2xl bg-[#fff1c9] p-4 text-[15px]">
                    <Lightbulb className="mt-0.5 h-5 w-5 shrink-0 text-warn" aria-hidden="true" /> {t.setup.tips}
                  </p>
                </div>
              )}
            </motion.section>
          </AnimatePresence>
        </div>

        <div className="mt-10 flex items-center justify-between gap-3 border-t border-line pt-6">
          {step > 0 ? (
            <Button variant="ghost" onClick={() => go(step - 1)} data-testid="setup-back">
              <ArrowLeft className="h-5 w-5" aria-hidden="true" /> {t.setup.back}
            </Button>
          ) : (
            <span />
          )}
          {step < STEPS - 1 ? (
            <Button onClick={() => go(step + 1)} data-testid="setup-next">
              {t.setup.next} <ArrowRight className="h-5 w-5" aria-hidden="true" />
            </Button>
          ) : (
            <Button variant="lime" size="lg" onClick={start} data-testid="setup-enter">
              {t.setup.enter} <ArrowRight className="h-5 w-5" aria-hidden="true" />
            </Button>
          )}
        </div>
        </div>
        <aside className="hidden md:block" aria-label="Gembul">
          <div className="sticky top-28 pt-28">
            <Gembul mood={STEP_MOODS[step]} size={190} bubble={t.gembul.steps[step]} bubbleSide="top" testId="gembul-setup" />
          </div>
        </aside>
        </div>
      </main>
    </div>
  );
}
