import { useGSAP } from "@gsap/react";
import gsap from "gsap";
import { ArrowRight, ChevronDown, Loader2, Printer, RotateCcw, Trash2 } from "lucide-react";
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { SiteFooter, SiteHeader } from "../components/SiteChrome";
import { Button, ButtonLink, Dialog, LoadError, Loading, Pill, btnClass } from "../components/ui";
import { fmt, useI18n, type UiLang } from "../i18n";
import { api, errorKind } from "../lib/api";
import { INTERVIEWERS, typeInfo } from "../lib/catalog";
import type { AnswerDetail, Dimension, Report as ReportData, Session, StarPart, Turn } from "../lib/types";

gsap.registerPlugin(useGSAP);

const STAR_BG: Record<StarPart, string> = { situation: "bg-star-s", task: "bg-star-t", action: "bg-star-a", result: "bg-star-r" };
const STAR_PARTS = Object.keys(STAR_BG) as StarPart[];
const MAX_QUOTES = 3;

const num = (n: number, lang: UiLang) => new Intl.NumberFormat(lang === "id" ? "id-ID" : "en-US", { maximumFractionDigits: 1 }).format(n);

interface Loaded {
  session: Session;
  turns: Turn[];
  report: ReportData;
}
type State =
  | { kind: "loading" | "evaluating" | "failed" | "notFound" | "notEnded" | "error" }
  | { kind: "ready"; data: Loaded };

async function loadSample(): Promise<Loaded> {
  return (await import("../data/sample.json")).default as unknown as Loaded;
}

/** Memuat laporan, dan menunggu selama server masih menilai. */
function useReport(id: string, isSample: boolean) {
  const [state, setState] = useState<State>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let alive = true;
    let timer = 0;
    let polls = 0;
    const check = async () => {
      try {
        if (isSample) {
          const data = await loadSample();
          if (alive) setState({ kind: "ready", data });
          return;
        }
        const r = await api.report(id);
        if (!alive) return;
        if (r.status === "evaluating") {
          setState({ kind: "evaluating" });
          timer = window.setTimeout(check, polls++ < 5 ? 1000 : 2500);
        } else if (r.status === "failed") {
          setState({ kind: "failed" });
        } else {
          const [session, turns] = await Promise.all([api.get(id), api.transcript(id)]);
          if (alive) setState({ kind: "ready", data: { session, turns, report: r.report } });
        }
      } catch (e) {
        if (!alive) return;
        const kind = errorKind(e);
        setState({ kind: kind === "notFound" ? "notFound" : kind === "conflict" ? "notEnded" : "error" });
      }
    };
    setState({ kind: "loading" });
    void check();
    return () => {
      alive = false;
      clearTimeout(timer);
    };
  }, [id, isSample, attempt]);

  const reload = useCallback(() => setAttempt((n) => n + 1), []);
  const reevaluate = useCallback(async () => {
    setState({ kind: "loading" });
    try {
      await api.evaluate(id);
    } catch {
      /* 409 berarti sudah dinilai di tempat lain. Muat ulang menampilkan keadaan sebenarnya. */
    }
    reload();
  }, [id, reload]);
  return { state, reload, reevaluate };
}

function ScoreRing({ score }: { score: number | null }) {
  const { t } = useI18n();
  const r = 74;
  const c = 2 * Math.PI * r;
  const offset = c * (1 - (score ?? 0) / 100);
  return (
    <div className="relative h-44 w-44 shrink-0">
      <svg viewBox="0 0 180 180" className="h-full w-full -rotate-90" aria-hidden="true">
        <circle cx="90" cy="90" r={r} fill="none" stroke="currentColor" strokeOpacity="0.14" strokeWidth="9" />
        {score !== null && (
          <circle className="score-arc" cx="90" cy="90" r={r} fill="none" stroke="var(--color-lime)" strokeWidth="9" strokeLinecap="round" strokeDasharray={c} strokeDashoffset={offset} data-offset={offset} data-full={c} />
        )}
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
        {score === null ? (
          <span className="max-w-24 font-medium">{t.report.noScore}</span>
        ) : (
          <>
            <span className="score-num text-6xl font-semibold tabular-nums tracking-tight" data-testid="report-score" data-value={score}>{score}</span>
            <span className="text-sm text-room-muted">/ 100</span>
          </>
        )}
      </div>
    </div>
  );
}

/** Buka tutup. Isinya selalu ada di halaman supaya ikut tercetak. */
function Collapse({ open, id, children }: { open: boolean; id: string; children: ReactNode }) {
  return (
    <div id={id} className={open ? "" : "hidden print:block"}>
      {children}
    </div>
  );
}

function DimensionRow({ d, answerNo, startOpen }: { d: Dimension; answerNo: (questionIndex: number) => number; startOpen: boolean }) {
  const { t, lang } = useI18n();
  const [open, setOpen] = useState(startOpen);
  const score = d.score ?? 0;
  const tone = score >= 3 ? "bg-brand" : score >= 2 ? "bg-sun" : "bg-coral";
  return (
    <li data-testid={`dim-${d.id}`}>
      <h3>
        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          aria-expanded={open}
          aria-controls={`dim-body-${d.id}`}
          className="grid min-h-16 w-full grid-cols-[1fr_auto_auto] items-center gap-x-4 gap-y-2 py-4 text-left sm:grid-cols-[240px_1fr_auto_auto]"
          data-testid={`toggle-${d.id}`}
        >
          <span className="text-lg font-semibold tracking-tight">{t.report.dimNames[d.id]}</span>
          <span className="order-last col-span-3 h-1.5 overflow-hidden rounded-full bg-ink/10 sm:order-none sm:col-span-1" aria-hidden="true">
            <span className={`dim-bar block h-full rounded-full ${tone}`} style={{ width: `${(score / 4) * 100}%` }} />
          </span>
          <span className="tabular-nums">
            <span className="text-lg font-semibold">{num(score, lang)}</span>
            <span className="text-ink-soft"> / 4</span>
          </span>
          <ChevronDown className={`no-print h-5 w-5 text-ink-soft transition-transform duration-200 ${open ? "rotate-180" : ""}`} aria-hidden="true" />
        </button>
      </h3>
      <Collapse open={open} id={`dim-body-${d.id}`}>
        <div className="space-y-4 pb-7 sm:pl-[256px]" data-testid={`evidence-${d.id}`}>
          {d.measurement && <p className="font-medium">{fmt(t.report.metric[d.measurement.metric], { n: num(d.measurement.value, lang) })}</p>}
          {d.rationale && <p lang="en">{d.rationale}</p>}
          {d.evidence.length > 0 && (
            <div>
              <p className="text-sm text-ink-soft">{t.report.evidence}</p>
              <ul className="mt-2 space-y-3">
                {d.evidence.slice(0, MAX_QUOTES).map((q) => (
                  <li key={`${q.question_index}-${q.start}`}>
                    <q lang="en" className="box-decoration-clone rounded-sm bg-lime/35 px-1 py-0.5 leading-relaxed">{q.text}</q>{" "}
                    <a href={`#jawaban-${answerNo(q.question_index)}`} className="no-print inline-block whitespace-nowrap py-1 text-sm font-medium text-brand underline underline-offset-4">
                      {fmt(t.report.seeAnswer, { n: answerNo(q.question_index) })}
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          )}
          <p>
            <span className="font-semibold">{t.report.nextStep}: </span>
            {d.next_step ? <span lang="en">{d.next_step}</span> : t.report.tipsFor[d.id]}
          </p>
        </div>
      </Collapse>
    </li>
  );
}

/** Jawaban asli, dengan bagian STAR yang ditemukan diberi warna. */
function ColoredAnswer({ a }: { a: AnswerDetail }) {
  const { t } = useI18n();
  const out: ReactNode[] = [];
  let at = 0;
  for (const s of [...a.star].sort((x, y) => x.start - y.start)) {
    if (s.start < at) continue; // tumpang tindih: bagian pertama yang dipakai
    out.push(a.text.slice(at, s.start));
    out.push(
      <mark key={s.start} title={t.report.star[s.label]} data-star={s.label} className={`box-decoration-clone rounded-sm px-1 py-0.5 text-ink ${STAR_BG[s.label]}`}>
        <span className="sr-only">{t.report.star[s.label]}: </span>
        {a.text.slice(s.start, s.end)}
      </mark>,
    );
    at = s.end;
  }
  out.push(a.text.slice(at));
  return <p lang="en" className="whitespace-pre-line text-[17px] leading-[1.85]">{out}</p>;
}

function AnswerCard({ a, n }: { a: AnswerDetail; n: number }) {
  const { t } = useI18n();
  const found = new Set(a.star.map((s) => s.label));
  const missing = a.phase === "core" ? STAR_PARTS.filter((p) => !found.has(p)) : [];
  return (
    <li id={`jawaban-${n}`} className="scroll-mt-24 rounded-2xl border border-line bg-card p-5 sm:p-7" data-testid="answer-card">
      <h3 lang="en" className="text-xl font-semibold leading-snug">
        <span className="text-ink-soft">{n}. </span>
        {a.question}
      </h3>
      <div className="mt-4">
        <ColoredAnswer a={a} />
      </div>
      {missing.length > 0 && (
        <p className="mt-4 font-medium text-coral" data-testid="star-missing">
          {fmt(t.report.missing, { parts: missing.map((p) => t.report.star[p]).join(", ") })}
        </p>
      )}
      {(a.improvement || a.rewrite) && (
        <dl className="mt-5 grid gap-5 border-t border-line pt-5 sm:grid-cols-2">
          {a.improvement && (
            <div>
              <dt className="font-semibold">{t.report.improvement}</dt>
              <dd lang="en" className="mt-1 text-ink-soft">{a.improvement}</dd>
            </div>
          )}
          {a.rewrite && (
            <div>
              <dt className="font-semibold">{t.report.rewrite}</dt>
              <dd lang="en" className="mt-1 whitespace-pre-line text-ink-soft">{a.rewrite}</dd>
            </div>
          )}
        </dl>
      )}
    </li>
  );
}

function Message({ title, body, testId, children }: { title: string; body?: string; testId: string; children?: ReactNode }) {
  return (
    <div className="min-h-screen">
      <SiteHeader />
      <main id="main" className="container-page flex min-h-[60vh] max-w-2xl flex-col items-start justify-center py-24">
        <h1 className="text-4xl font-semibold" data-testid={testId}>{title}</h1>
        {body && <p className="mt-3 text-lg text-ink-soft">{body}</p>}
        {children && <div className="mt-8">{children}</div>}
      </main>
    </div>
  );
}

export default function Report() {
  const { id = "" } = useParams();
  const { t } = useI18n();
  const isSample = id === "contoh";
  const { state, reload, reevaluate } = useReport(id, isSample);

  switch (state.kind) {
    case "loading":
      return <Loading label={t.common.loading} />;
    case "error":
      return <LoadError onRetry={reload} />;
    case "notFound":
      return (
        <Message title={t.report.notFound} testId="report-not-found">
          <Link to="/mulai" className={btnClass("primary")}>{t.room.newSession}</Link>
        </Message>
      );
    case "notEnded":
      return (
        <Message title={t.report.notEnded} testId="report-not-ended">
          <Link to={`/sesi/${id}`} className={btnClass("primary")}>{t.report.resume}</Link>
        </Message>
      );
    case "evaluating":
      return (
        <Message title={t.report.evaluating} body={t.report.evaluatingSub} testId="report-evaluating">
          <Loader2 className="h-7 w-7 animate-spin text-brand" aria-hidden="true" />
        </Message>
      );
    case "failed":
      return (
        <Message title={t.report.failedTitle} body={t.report.failedBody} testId="report-failed">
          <Button onClick={reevaluate} data-testid="report-retry">{t.report.reevaluate}</Button>
        </Message>
      );
    case "ready":
      return <ReportView {...state.data} isSample={isSample} onReevaluate={reevaluate} />;
  }
}

function ReportView({ session, turns, report, isSample, onReevaluate }: Loaded & { isSample: boolean; onReevaluate: () => void }) {
  const { t, lang } = useI18n();
  const nav = useNavigate();
  const [showTranscript, setShowTranscript] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleting, setDeleting] = useState<"idle" | "busy" | "failed">("idle");
  const root = useRef<HTMLDivElement>(null);

  // Hanya angka dan batang yang bergerak. Isi laporan langsung terbaca.
  useGSAP(
    () => {
      const mm = gsap.matchMedia();
      mm.add("(prefers-reduced-motion: no-preference)", () => {
        const arc = root.current?.querySelector<SVGCircleElement>(".score-arc");
        if (arc) gsap.fromTo(arc, { strokeDashoffset: Number(arc.dataset.full) }, { strokeDashoffset: Number(arc.dataset.offset), duration: 1.2, ease: "power3.out" });
        const el = root.current?.querySelector<HTMLElement>(".score-num");
        if (el && report.score !== null) {
          const o = { v: 0 };
          gsap.to(o, { v: report.score, duration: 1.2, ease: "power3.out", onUpdate: () => (el.textContent = String(Math.round(o.v))) });
        }
        gsap.from(".dim-bar", { scaleX: 0, transformOrigin: "left center", duration: 0.8, stagger: 0.04, ease: "power3.out" });
      });
      return () => mm.revert();
    },
    { scope: root, dependencies: [report] },
  );

  const name = INTERVIEWERS[typeInfo(session.type).interviewer].name;
  const date = new Date(session.created_at).toLocaleDateString(lang === "id" ? "id-ID" : "en-US", { day: "numeric", month: "long", year: "numeric" });
  const scored = report.dimensions.filter((d) => d.score !== null).sort((a, b) => a.score! - b.score! || b.weight - a.weight);
  const unscored = report.dimensions.filter((d) => d.score === null);
  const order = report.answer_details.map((a) => a.question_index);
  const answerNo = (q: number) => order.indexOf(q) + 1;
  const isRules = report.evaluator.startsWith("rules");
  const note = report.evaluator_fallback ? t.report.noteFallback : isRules ? t.report.noteRules : t.report.noteAi;

  const doDelete = async () => {
    setDeleting("busy");
    try {
      await api.remove(session.id);
    } catch (e) {
      if (errorKind(e) !== "notFound") return setDeleting("failed");
    }
    nav("/", { replace: true, state: { toast: t.report.deleted } });
  };

  return (
    <div ref={root} className="min-h-screen">
      <SiteHeader />
      <main id="main" className="container-page max-w-5xl pb-24 pt-10">
        <div className="flex flex-wrap items-center gap-2">
          {isSample && <Pill tone="lime">{t.report.sampleBadge}</Pill>}
          {session.ended_early && <Pill tone="coral">{t.report.endedEarly}</Pill>}
        </div>
        <h1 className="mt-3 text-4xl font-semibold sm:text-5xl">{t.report.title}</h1>
        <p className="mt-3 text-lg text-ink-soft" data-testid="report-subtitle">
          {t.types[session.type]} · {session.role} · {date}
        </p>

        {report.answers === 0 ? (
          <div className="mt-10 rounded-2xl border border-line bg-card p-8" data-testid="report-empty">
            <p className="max-w-xl text-xl font-medium">{t.report.empty}</p>
          </div>
        ) : (
          <>
            <section className="dark-room mt-8 grid gap-8 rounded-2xl bg-brand-deep p-6 text-room-text sm:p-10 lg:grid-cols-[auto_1fr] lg:gap-14" aria-label={t.report.score}>
              <div className="flex flex-col items-center gap-4 sm:flex-row lg:flex-col">
                <ScoreRing score={report.score} />
                {report.readiness && <p className="text-center text-xl font-semibold">{t.report.readiness[report.readiness]}</p>}
              </div>
              <div className="grid content-center gap-8 sm:grid-cols-2">
                <div>
                  <h2 className="text-xl font-semibold">{t.report.strengths}</h2>
                  <ul className="mt-3 space-y-2 text-room-muted">
                    {report.strengths.length ? report.strengths.map((d) => <li key={d}>{t.report.dimNames[d]}</li>) : <li>{t.report.none}</li>}
                  </ul>
                </div>
                <div>
                  <h2 className="text-xl font-semibold">{t.report.improve}</h2>
                  <ul className="mt-3 space-y-3">
                    {report.improve.length ? (
                      report.improve.map((d) => (
                        <li key={d}>
                          <span className="font-medium text-lime">{t.report.dimNames[d]}</span>
                          <span className="block text-room-muted">{t.report.tipsFor[d]}</span>
                        </li>
                      ))
                    ) : (
                      <li className="text-room-muted">{t.report.none}</li>
                    )}
                  </ul>
                </div>
                {report.signal && (
                  <p className="border-t border-white/15 pt-5 sm:col-span-2">
                    {t.report.signal}: <span className="font-semibold" data-testid="report-signal">{t.report.signals[report.signal]}</span>
                    <span className="block text-sm text-room-muted">{t.report.signalNote}</span>
                  </p>
                )}
              </div>
            </section>
            <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
              <p className="max-w-3xl text-[15px] text-ink-soft" data-testid="report-note">{note}</p>
              {report.evaluator_fallback && !isSample && (
                <Button variant="outline" size="sm" onClick={onReevaluate} className="no-print" data-testid="report-reevaluate">{t.report.reevaluate}</Button>
              )}
            </div>

            {session.plan.competencies.length > 0 && (
              <section className="mt-16" aria-labelledby="plan-title" data-testid="report-plan">
                <h2 id="plan-title" className="text-3xl font-semibold">{t.report.planTitle}</h2>
                <ul className="mt-5 grid gap-x-10 gap-y-5 sm:grid-cols-2">
                  {session.plan.competencies.map((c) => (
                    <li key={c.id} className="border-t border-line pt-4">
                      <span className="block text-lg font-semibold">{c.name}</span>
                      <q className="text-ink-soft">{c.job_quote}</q>
                    </li>
                  ))}
                </ul>
              </section>
            )}

            <section className="mt-16" aria-labelledby="dims-title">
              <h2 id="dims-title" className="text-3xl font-semibold">{t.report.dims}</h2>
              <p className="mt-2 text-ink-soft">{t.report.dimsLead}</p>
              <ul className="mt-6 divide-y divide-line border-y border-line">
                {scored.map((d, i) => (
                  <DimensionRow key={d.id} d={d} answerNo={answerNo} startOpen={i === 0} />
                ))}
              </ul>
              {unscored.length > 0 && (
                <div className="mt-8" data-testid="unscored">
                  <h3 className="text-lg font-semibold">{t.report.unscored}</h3>
                  <ul className="mt-2 grid gap-x-10 gap-y-1 text-ink-soft sm:grid-cols-2">
                    {unscored.map((d) => (
                      <li key={d.id}>
                        {t.report.dimNames[d.id]}: {t.report.na[d.na_reason ?? "not_observed"].toLowerCase()}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </section>

            <section className="mt-16" aria-labelledby="answers-title">
              <h2 id="answers-title" className="text-3xl font-semibold">{t.report.answersTitle}</h2>
              <p className="mt-2 max-w-2xl text-ink-soft">{t.report.answersLead}</p>
              <ul className="mt-4 flex flex-wrap gap-2">
                {STAR_PARTS.map((p) => (
                  <li key={p} className={`rounded-sm px-2.5 py-1 text-[15px] font-medium text-ink ${STAR_BG[p]}`}>{t.report.star[p]}</li>
                ))}
              </ul>
              <ol className="mt-6 space-y-5">
                {report.answer_details.map((a, i) => (
                  <AnswerCard key={a.question_index} a={a} n={i + 1} />
                ))}
              </ol>
            </section>

            <section className="mt-16" aria-labelledby="delivery-title">
              <h2 id="delivery-title" className="text-3xl font-semibold">{t.report.delivery}</h2>
              <dl className="mt-6 grid grid-cols-2 gap-x-8 gap-y-6 border-t border-line pt-6 lg:grid-cols-4">
                {(
                  [
                    [t.report.answers, report.answers],
                    [t.report.words, report.avg_words],
                    [t.report.fillers, report.fillers],
                    [t.report.wpm, report.wpm],
                  ] as [string, number | null][]
                ).map(([k, v]) => (
                  <div key={k} className="flex flex-col-reverse justify-end">
                    <dt className="text-ink-soft">{k}</dt>
                    <dd className={v === null ? "font-medium" : "text-4xl font-semibold tabular-nums tracking-tight"}>{v === null ? t.report.notMeasured : num(v, lang)}</dd>
                  </div>
                ))}
              </dl>
            </section>
          </>
        )}

        <section className="mt-16">
          <h2>
            <button
              type="button"
              onClick={() => setShowTranscript((v) => !v)}
              aria-expanded={showTranscript}
              aria-controls="transcript"
              className="flex min-h-14 w-full items-center justify-between border-y border-line text-lg font-semibold"
              data-testid="toggle-transcript"
            >
              {showTranscript ? t.report.hideTranscript : t.report.showTranscript}
              <ChevronDown className={`no-print h-5 w-5 transition-transform duration-200 ${showTranscript ? "rotate-180" : ""}`} aria-hidden="true" />
            </button>
          </h2>
          <Collapse open={showTranscript} id="transcript">
            <ol className="mt-6 max-w-3xl space-y-5" data-testid="transcript">
              {turns.map((x) => (
                <li key={x.seq} className={x.speaker === "user" ? "border-l-2 border-brand pl-4" : ""}>
                  <p className="text-sm font-semibold text-ink-soft">{x.speaker === "ai" ? name : t.room.you}</p>
                  <p lang="en">{x.text}</p>
                </li>
              ))}
            </ol>
          </Collapse>
        </section>

        <div className="no-print mt-12 flex flex-wrap gap-3">
          <ButtonLink to="/mulai" variant="lime" size="lg" data-testid="report-again">
            <RotateCcw className="h-5 w-5" aria-hidden="true" /> {t.report.again}
          </ButtonLink>
          <Button variant="outline" size="lg" onClick={() => window.print()} data-testid="report-print">
            <Printer className="h-5 w-5" aria-hidden="true" /> {t.report.print}
          </Button>
          {isSample ? (
            <ButtonLink to="/" variant="ghost" size="lg">
              {t.privacyPage.back} <ArrowRight className="h-5 w-5" aria-hidden="true" />
            </ButtonLink>
          ) : (
            <Button variant="ghost" size="lg" className="text-danger hover:bg-red-50" onClick={() => setConfirmDelete(true)} data-testid="report-delete">
              <Trash2 className="h-5 w-5" aria-hidden="true" /> {t.report.delete}
            </Button>
          )}
        </div>
      </main>
      <SiteFooter />

      <Dialog open={confirmDelete} onClose={() => setConfirmDelete(false)} title={t.report.deleteTitle} testId="delete-dialog">
        <p className="mt-2 text-ink-soft">{t.report.deleteBody}</p>
        {deleting === "failed" && <p role="alert" className="mt-3 font-medium text-danger" data-testid="delete-error">{t.report.deleteFailed}</p>}
        <div className="mt-6 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
          <Button variant="ghost" onClick={() => setConfirmDelete(false)} data-testid="delete-cancel">{t.report.cancel}</Button>
          <Button variant="danger" onClick={doDelete} disabled={deleting === "busy"} data-testid="delete-confirm">{t.report.deleteConfirm}</Button>
        </div>
      </Dialog>
    </div>
  );
}
