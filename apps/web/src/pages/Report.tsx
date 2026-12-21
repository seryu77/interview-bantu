import { useGSAP } from "@gsap/react";
import gsap from "gsap";
import { AlertTriangle, ArrowRight, ChevronDown, Info, Printer, Quote, RotateCcw, ThumbsUp, Trash2, TrendingUp } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import Gembul from "../components/Gembul";
import { SiteFooter, SiteHeader } from "../components/SiteChrome";
import { Button, ButtonLink, Dialog, Pill, btnClass } from "../components/ui";
import { useI18n } from "../i18n";
import { INTERVIEWERS, typeInfo } from "../lib/catalog";
import { evaluate } from "../lib/evaluate";
import { SAMPLE } from "../lib/sample";
import { deleteSession, getSession } from "../lib/store";

gsap.registerPlugin(useGSAP);

function ScoreRing({ score }: { score: number }) {
  const r = 70;
  const c = 2 * Math.PI * r;
  return (
    <div className="relative h-44 w-44">
      <svg viewBox="0 0 180 180" className="h-full w-full -rotate-90" aria-hidden="true">
        <circle cx="90" cy="90" r={r} fill="none" stroke="rgba(21,19,43,0.08)" strokeWidth="16" />
        <circle className="score-arc" cx="90" cy="90" r={r} fill="none" stroke="#3a55f5" strokeWidth="16" strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - score / 100)} data-offset={c * (1 - score / 100)} data-full={c} />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="score-num font-display text-5xl font-extrabold" data-testid="report-score" data-value={score}>
          {score}
        </span>
        <span className="text-sm font-semibold text-ink-soft">/ 100</span>
      </div>
    </div>
  );
}

export default function Report() {
  const { id = "" } = useParams();
  const { t, lang } = useI18n();
  const nav = useNavigate();
  const isSample = id === "contoh";
  const [record] = useState(() => (isSample ? SAMPLE : getSession(id)));
  const report = useMemo(() => (record ? evaluate(record) : null), [record]);
  const [showTranscript, setShowTranscript] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const root = useRef<HTMLDivElement>(null);

  useGSAP(
    () => {
      if (!report) return;
      const mm = gsap.matchMedia();
      mm.add("(prefers-reduced-motion: no-preference)", () => {
        const arc = root.current?.querySelector<SVGCircleElement>(".score-arc");
        if (arc) gsap.fromTo(arc, { strokeDashoffset: Number(arc.dataset.full) }, { strokeDashoffset: Number(arc.dataset.offset), duration: 1.4, ease: "power3.out" });
        const num = root.current?.querySelector<HTMLElement>(".score-num");
        if (num) {
          const o = { v: 0 };
          gsap.to(o, { v: report.score, duration: 1.4, ease: "power3.out", onUpdate: () => (num.textContent = String(Math.round(o.v))) });
        }
        gsap.from(".dim-bar", { scaleX: 0, transformOrigin: "left center", duration: 0.9, stagger: 0.06, ease: "power3.out", delay: 0.3 });
        gsap.from(".rep-card", { y: 24, opacity: 0, duration: 0.5, stagger: 0.07, ease: "back.out(1.3)" });
      });
      return () => mm.revert();
    },
    { scope: root, dependencies: [report] },
  );

  if (!record || !report) {
    return (
      <div className="min-h-screen">
        <SiteHeader />
        <main id="main" className="container-page flex flex-col items-center py-24 text-center">
          <h1 className="text-3xl font-extrabold" data-testid="report-not-found">{t.report.notFound}</h1>
          <Link to="/mulai" className={`${btnClass("primary")} mt-8`}>{t.room.newSession}</Link>
        </main>
      </div>
    );
  }

  const cfg = record.config;
  const gembulMood: keyof typeof t.gembul.report =
    report.answers === 0 ? "lesu" : report.score >= 80 ? "bangga" : report.score >= 60 ? "semangat" : report.score >= 40 ? "papan" : "lesu";
  const info = typeInfo(cfg.type);
  const date = new Date(cfg.createdAt).toLocaleDateString(lang === "id" ? "id-ID" : "en-US", { day: "numeric", month: "long", year: "numeric" });
  const doDelete = () => {
    deleteSession(id);
    nav("/", { replace: true, state: { toast: t.report.deleted } });
  };

  return (
    <div ref={root} className="min-h-screen">
      <SiteHeader />
      <main id="main" className="container-page max-w-5xl pb-24 pt-8">
        <div className="flex items-end justify-between gap-6">
        <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2">
          {isSample && <Pill tone="lime">{t.report.sampleBadge}</Pill>}
          {record.endedEarly && <Pill tone="coral">{t.report.endedEarly}</Pill>}
          <Pill tone="muted">{date}</Pill>
        </div>
        <h1 className="mt-3 text-4xl font-extrabold sm:text-5xl">{t.report.title}</h1>
        <p className="mt-2 text-lg text-ink-soft" data-testid="report-subtitle">
          {t.types[cfg.type]} · {cfg.role} · {INTERVIEWERS[info.interviewer].name}
        </p>
        </div>
        <Gembul mood={gembulMood} size={150} bubble={t.gembul.report[gembulMood]} bubbleSide="left" className="hidden sm:inline-block" testId="gembul-report" />
        </div>

        <p className="mt-5 flex gap-3 rounded-2xl bg-brand-tint p-4 text-[15px] text-brand-deep">
          <Info className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" /> {t.report.demoNote}
        </p>

        {report.answers === 0 ? (
          <div className="rep-card mt-8 rounded-3xl border-2 border-ink bg-white p-8 text-center shadow-[0_6px_0_#15132b]" data-testid="report-empty">
            <p className="text-lg font-semibold">{t.report.empty}</p>
            <ButtonLink to="/mulai" className="mt-6" variant="lime">{t.report.again}</ButtonLink>
          </div>
        ) : (
          <>
            {/* Ringkasan skor */}
            <section className="mt-8 grid gap-5 md:grid-cols-[auto_1fr]">
              <div className="rep-card flex flex-col items-center gap-3 rounded-3xl border-2 border-ink bg-white p-6 shadow-[0_6px_0_#15132b]">
                <p className="font-bold">{t.report.score}</p>
                <ScoreRing score={report.score} />
                <Pill tone={report.score >= 60 ? "lime" : "coral"}>{t.report.readiness[report.readiness]}</Pill>
              </div>
              <div className="grid gap-5 sm:grid-cols-2">
                <div className="rep-card rounded-3xl border-2 border-ink/15 bg-white p-6">
                  <p className="flex items-center gap-2 font-bold"><ThumbsUp className="h-5 w-5 text-ok" aria-hidden="true" /> {t.report.strengths}</p>
                  <ul className="mt-3 space-y-2">
                    {report.strengths.length ? report.strengths.map((d) => <li key={d} className="font-semibold">{t.report.dimNames[d]}</li>) : <li className="text-ink-soft">{t.report.none}</li>}
                  </ul>
                </div>
                <div className="rep-card rounded-3xl border-2 border-ink/15 bg-white p-6">
                  <p className="flex items-center gap-2 font-bold"><TrendingUp className="h-5 w-5 text-coral" aria-hidden="true" /> {t.report.improve}</p>
                  <ul className="mt-3 space-y-3">
                    {report.improve.length ? (
                      report.improve.map((d) => (
                        <li key={d}>
                          <span className="font-semibold">{t.report.dimNames[d]}</span>
                          <span className="block text-sm text-ink-soft">{t.report.tipsFor[d]}</span>
                        </li>
                      ))
                    ) : (
                      <li className="text-ink-soft">{t.report.none}</li>
                    )}
                  </ul>
                </div>
                <div className="rep-card rounded-3xl border-2 border-ink/15 bg-white p-6 sm:col-span-2">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <p className="font-bold">{t.report.signal}</p>
                    <span className="font-display text-2xl font-extrabold" data-testid="report-signal">{t.report.signals[report.signal]}</span>
                  </div>
                  <p className="mt-1 flex items-center gap-2 text-sm text-ink-soft"><AlertTriangle className="h-4 w-4" aria-hidden="true" /> {t.report.signalNote}</p>
                </div>
              </div>
            </section>

            {/* Per dimensi */}
            <section className="mt-12" aria-labelledby="dims-title">
              <h2 id="dims-title" className="text-3xl font-extrabold">{t.report.dims}</h2>
              <div className="mt-6 grid gap-4 md:grid-cols-2">
                {report.dims.map((d) => (
                  <article key={d.id} className="rep-card rounded-3xl border-2 border-ink/15 bg-white p-5" data-testid={`dim-${d.id}`}>
                    <div className="flex items-baseline justify-between gap-3">
                      <h3 className="font-sans text-lg font-bold">
                        <span className="mr-2 text-sm text-ink-soft">{d.id}</span>
                        {t.report.dimNames[d.id]}
                      </h3>
                      <span className="font-display text-xl font-extrabold">{d.score.toString().replace(".", ",")}<span className="text-sm text-ink-soft"> / 4</span></span>
                    </div>
                    <div className="mt-2 h-2.5 overflow-hidden rounded-full bg-ink/8">
                      <div className={`dim-bar h-full rounded-full ${d.score >= 3 ? "bg-brand" : d.score >= 2 ? "bg-sun" : "bg-coral"}`} style={{ width: `${(d.score / 4) * 100}%` }} />
                    </div>
                    <p className="mt-1.5 text-xs font-semibold text-ink-soft">{t.report.weight} {d.weight}</p>
                    {d.evidence ? (
                      <blockquote className="mt-3 flex gap-2 rounded-2xl bg-paper p-3 text-[15px] italic">
                        <Quote className="h-4 w-4 shrink-0 text-brand" aria-hidden="true" /> {d.evidence}
                      </blockquote>
                    ) : (
                      <p className="mt-3 text-sm text-ink-soft">{t.report.noEvidence}</p>
                    )}
                  </article>
                ))}
              </div>
            </section>

            {/* Delivery */}
            <section className="mt-12" aria-labelledby="delivery-title">
              <h2 id="delivery-title" className="text-3xl font-extrabold">{t.report.delivery}</h2>
              <dl className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {[
                  [t.report.answers, String(report.answers)],
                  [t.report.words, String(report.avgWords)],
                  [t.report.fillers, String(report.fillers)],
                  [t.report.wpm, report.wpm ? String(report.wpm) : t.report.notMeasured],
                ].map(([k, v]) => (
                  <div key={k} className="rep-card rounded-3xl bg-ink p-5 text-paper">
                    <dt className="text-sm text-paper/70">{k}</dt>
                    <dd className={`mt-1 font-display font-extrabold text-lime ${v.length > 6 ? "text-base" : "text-4xl"}`}>{v}</dd>
                  </div>
                ))}
              </dl>
            </section>
          </>
        )}

        {/* Transkrip */}
        <section className="mt-12">
          <button
            type="button"
            onClick={() => setShowTranscript((v) => !v)}
            aria-expanded={showTranscript}
            aria-controls="transcript"
            className="flex min-h-12 w-full items-center justify-between rounded-2xl border-2 border-ink/15 bg-white px-5 font-bold hover:border-ink/40"
            data-testid="toggle-transcript"
          >
            {showTranscript ? t.report.hideTranscript : t.report.showTranscript}
            <motion.span animate={{ rotate: showTranscript ? 180 : 0 }}><ChevronDown className="h-5 w-5" aria-hidden="true" /></motion.span>
          </button>
          <AnimatePresence initial={false}>
            {showTranscript && (
              <motion.div id="transcript" initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} className="overflow-hidden">
                <ol className="mt-4 space-y-4 rounded-3xl bg-white p-6" data-testid="transcript">
                  {record.turns.map((x, i) => (
                    <li key={i} className={x.speaker === "user" ? "border-l-4 border-brand pl-4" : ""}>
                      <p className={`text-xs font-bold ${x.speaker === "ai" ? "text-ink-soft" : "text-brand"}`}>{x.speaker === "ai" ? INTERVIEWERS[info.interviewer].name : t.room.you}</p>
                      <p>{x.text}</p>
                    </li>
                  ))}
                </ol>
              </motion.div>
            )}
          </AnimatePresence>
        </section>

        {/* Aksi */}
        <div className="no-print mt-10 flex flex-wrap gap-3">
          <ButtonLink to="/mulai" variant="lime" size="lg" data-testid="report-again">
            <RotateCcw className="h-5 w-5" aria-hidden="true" /> {t.report.again}
          </ButtonLink>
          <Button variant="outline" size="lg" onClick={() => window.print()} data-testid="report-print">
            <Printer className="h-5 w-5" aria-hidden="true" /> {t.report.print}
          </Button>
          {!isSample && (
            <Button variant="ghost" size="lg" className="text-danger hover:bg-red-50" onClick={() => setConfirmDelete(true)} data-testid="report-delete">
              <Trash2 className="h-5 w-5" aria-hidden="true" /> {t.report.delete}
            </Button>
          )}
          {isSample && (
            <ButtonLink to="/" variant="ghost" size="lg">
              {t.privacyPage.back} <ArrowRight className="h-5 w-5" aria-hidden="true" />
            </ButtonLink>
          )}
        </div>
      </main>
      <SiteFooter />

      <Dialog open={confirmDelete} onClose={() => setConfirmDelete(false)} title={t.report.deleteTitle} testId="delete-dialog">
        <p className="mt-2 text-ink-soft">{t.report.deleteBody}</p>
        <div className="mt-6 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
          <Button variant="ghost" onClick={() => setConfirmDelete(false)} data-testid="delete-cancel">{t.report.cancel}</Button>
          <Button variant="danger" onClick={doDelete} data-testid="delete-confirm">{t.report.deleteConfirm}</Button>
        </div>
      </Dialog>
    </div>
  );
}
