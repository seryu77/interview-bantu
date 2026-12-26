import { ArrowRight, Plus } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useState } from "react";
import { Link } from "react-router";
import HeroFilm from "../components/HeroFilm";
import { SiteFooter, SiteHeader } from "../components/SiteChrome";
import { ButtonLink } from "../components/ui";
import { useI18n } from "../i18n";
import { INTERVIEW_TYPES } from "../lib/catalog";

const ease = [0.22, 1, 0.36, 1] as const;
const h2 = "text-[2.1rem] font-medium leading-[1.08] sm:text-5xl";

/** Kalimat lowongan yang ditandai terhubung ke pertanyaan yang akan muncul. */
function JobMap() {
  const { t, lang } = useI18n();
  const paths = ["M0 118C76 118 64 62 140 62", "M0 190C76 190 64 190 140 190", "M0 262C76 262 64 318 140 318"];
  return (
    <div className="mt-12 grid items-center gap-8 lg:grid-cols-[minmax(0,1.02fr)_120px_minmax(0,1fr)] lg:gap-0">
      <div className="flex flex-col justify-center rounded-xl bg-card p-7 shadow-soft sm:p-9 lg:h-[380px]" lang="en">
        <h3 className="text-xl font-semibold">Product Manager Intern</h3>
        <p className="text-ink-soft" lang={lang}>{t.how.sampleJob}</p>
        <div className="mt-5 space-y-4 text-[17px] leading-relaxed">
          <p>You will <mark className="job-mark">turn user feedback into features</mark> for our mobile app.</p>
          <p>You work with design and engineering and <mark className="job-mark">resolve disagreements early</mark>.</p>
          <p>You use data to <mark className="job-mark">show the impact of your work</mark>.</p>
        </div>
      </div>
      <motion.svg
        viewBox="0 0 140 380"
        preserveAspectRatio="none"
        className="hidden h-[380px] w-full text-sun lg:block"
        fill="none"
        stroke="currentColor"
        aria-hidden="true"
        initial={{ clipPath: "inset(0 100% 0 0)" }}
        whileInView={{ clipPath: "inset(0 0% 0 0)" }}
        viewport={{ once: true, amount: 0.5 }}
        transition={{ duration: 1, ease }}
      >
        {paths.map((d) => (
          <path key={d} d={d} strokeWidth="2" vectorEffect="non-scaling-stroke" />
        ))}
      </motion.svg>
      <ol className="grid gap-6 lg:h-[380px] lg:grid-rows-3 lg:gap-0 lg:pl-5">
        {t.how.map.map(([skill, q]) => (
          <li key={q} className="flex flex-col justify-center">
            <span className="text-ink-soft">{skill}</span>
            <span className="text-xl font-medium leading-snug sm:text-[1.4rem]" lang="en">{q}</span>
          </li>
        ))}
      </ol>
    </div>
  );
}

const STAR = [
  { id: "s", bg: "bg-star-s", line: "decoration-star-s", text: "Our first release had a lot of late tasks, around nine every sprint." },
  { id: "t", bg: "bg-star-t", line: "decoration-star-t", text: "I was responsible for getting the team back on schedule." },
  { id: "a", bg: "bg-star-a", line: "decoration-star-a", text: "I set up a shared tracker and a ten minute check-in every morning." },
  { id: "r", bg: "bg-star-r", line: "decoration-star-r", text: "We cut late tasks from nine to two in a month." },
] as const;

/** Contoh jawaban yang diwarnai per bagian STAR. Pilih bagian untuk membaca catatannya. */
function StarDemo() {
  const { t } = useI18n();
  const [on, setOn] = useState<(typeof STAR)[number]["id"]>("r");
  return (
    <div>
      <p className="text-2xl leading-[1.75] sm:text-[1.7rem]" lang="en">
        {STAR.map((s) => (
          <span key={s.id}>
            <span className={`box-decoration-clone rounded-[3px] px-1.5 py-1 decoration-[3px] underline-offset-[7px] ${on === s.id ? `${s.bg} text-ink` : `underline ${s.line}`}`} style={{ transition: "background-color 200ms, color 200ms" }}>
              {s.text}
            </span>{" "}
          </span>
        ))}
      </p>
      <div className="mt-8 flex flex-wrap gap-2" role="group" aria-label={t.scoring.partsLabel}>
        {STAR.map((s) => (
          <button
            key={s.id}
            type="button"
            aria-pressed={on === s.id}
            onClick={() => setOn(s.id)}
            className={`inline-flex min-h-11 items-center gap-2.5 rounded-lg px-4 font-medium ${on === s.id ? "bg-room-text text-ink" : "bg-white/10 hover:bg-white/20"}`}
            data-testid={`star-${s.id}`}
          >
            <span className={`h-3 w-3 rounded-[3px] ${s.bg}`} aria-hidden="true" />
            {t.scoring.parts[s.id][0]}
          </button>
        ))}
      </div>
      <p className="mt-5 min-h-[3.4em] max-w-xl text-lg text-room-text/85" aria-live="polite">{t.scoring.parts[on][1]}</p>
    </div>
  );
}

export default function Landing() {
  const { t } = useI18n();
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  const typeCopy = {
    screening: [t.types.screening, t.types.screeningD],
    behavioral: [t.types.behavioral, t.types.behavioralD],
    technical: [t.types.technical, t.types.technicalD],
    final: [t.types.final, t.types.finalD],
  } as const;
  const faqs = [
    [t.faq.q1, t.faq.a1],
    [t.faq.q2, t.faq.a2],
    [t.faq.q3, t.faq.a3],
    [t.faq.q4, t.faq.a4],
  ];

  return (
    <div>
      <SiteHeader overlay />
      <main id="main">
        <HeroFilm>
          <h1 className="max-w-[11.5em] text-[2.15rem] font-medium leading-[1.04] sm:text-5xl lg:text-[clamp(3rem,4.6vw,4.9rem)]">{t.hero.title}</h1>
          <div className="mt-5 max-sm:mt-auto">
            <p className="max-w-[34ch] text-lg leading-relaxed text-room-text/90 sm:text-xl">{t.hero.lead}</p>
            <div className="mt-6 flex flex-wrap items-center gap-x-6 gap-y-2 sm:mt-8">
              <ButtonLink to="/mulai" variant="lime" size="lg" data-testid="hero-start">{t.hero.cta}</ButtonLink>
              <Link to="/laporan/contoh" className="inline-flex min-h-11 items-center font-semibold underline decoration-room-text/50 underline-offset-[6px] hover:decoration-room-text" data-testid="hero-sample">
                {t.hero.sample}
              </Link>
            </div>
          </div>
        </HeroFilm>

        <section id="cara-kerja" className="scroll-mt-16 py-24 lg:py-32">
          <div className="container-page">
            <div className="grid gap-5 lg:grid-cols-[1.25fr_1fr] lg:items-end lg:gap-16">
              <h2 className={h2}>{t.how.title}</h2>
              <p className="max-w-[48ch] text-lg text-ink-soft">{t.how.lead}</p>
            </div>
            <JobMap />
          </div>
        </section>

        <section id="penilaian" className="dark-room scroll-mt-16 bg-brand-deep py-24 text-room-text lg:py-32">
          <div className="container-page grid gap-12 lg:grid-cols-[1fr_1.35fr] lg:gap-20">
            <div>
              <h2 className={h2}>{t.scoring.title}</h2>
              <p className="mt-6 max-w-[44ch] text-lg text-room-text/85">{t.scoring.lead}</p>
              <Link to="/laporan/contoh" className="mt-7 inline-flex min-h-11 items-center font-semibold underline decoration-room-text/50 underline-offset-[6px] hover:decoration-room-text">
                {t.hero.sample}
              </Link>
            </div>
            <StarDemo />
          </div>
        </section>

        <section id="tipe" className="scroll-mt-16 py-24 lg:py-32">
          <div className="container-page">
            <h2 className={`${h2} max-w-[16em]`}>{t.types.title}</h2>
            <div className="mt-12 grid gap-5 md:grid-cols-2">
              {INTERVIEW_TYPES.filter((it) => it.available).map((it) => (
                <Link
                  key={it.id}
                  to={`/mulai?tipe=${it.id}`}
                  data-testid={`type-card-${it.id}`}
                  className="group flex min-h-72 flex-col rounded-xl bg-card p-8 shadow-soft transition-colors duration-300 hover:bg-brand hover:text-room-text"
                >
                  <h3 className="text-3xl font-medium">{typeCopy[it.id][0]}</h3>
                  <p className="mt-3 max-w-[42ch] text-lg text-ink-soft group-hover:text-room-text/85">{typeCopy[it.id][1]}</p>
                  <span className="mt-auto flex items-center justify-between pt-8 text-lg font-medium">
                    {it.minutes} {t.types.minutes}
                    <ArrowRight className="h-6 w-6 transition-transform duration-300 group-hover:translate-x-1.5" aria-hidden="true" />
                  </span>
                </Link>
              ))}
            </div>
            <div className="mt-10 grid gap-x-5 gap-y-6 md:grid-cols-2">
              {INTERVIEW_TYPES.filter((it) => !it.available).map((it) => (
                <div key={it.id} className="px-8 text-ink-soft max-md:px-0" data-testid={`type-card-${it.id}`}>
                  <h3 className="text-lg font-medium text-ink">
                    {typeCopy[it.id][0]} <span className="font-normal text-ink-soft">({t.types.soon})</span>
                  </h3>
                  <p className="mt-1 max-w-[46ch]">{typeCopy[it.id][1]}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section id="faq" className="scroll-mt-16 pb-24 lg:pb-32">
          <div className="container-page grid gap-12 lg:grid-cols-[1fr_1.35fr] lg:gap-20">
            <div>
              <h2 className={h2}>{t.privacy.title}</h2>
              <p className="mt-5 max-w-[44ch] text-lg text-ink-soft">{t.privacy.body}</p>
              <Link to="/privasi" className="mt-6 inline-flex min-h-11 items-center font-semibold underline decoration-ink/40 underline-offset-[6px] hover:decoration-ink" data-testid="privacy-link">
                {t.privacy.link}
              </Link>
            </div>
            <div className="divide-y divide-line">
              {faqs.map(([q, a], i) => {
                const open = openFaq === i;
                return (
                  <div key={i}>
                    <h3 className="text-lg tracking-normal">
                      <button
                        type="button"
                        className="flex min-h-18 w-full items-center justify-between gap-4 py-4 text-left font-medium"
                        aria-expanded={open}
                        aria-controls={`faq-${i}`}
                        onClick={() => setOpenFaq(open ? null : i)}
                        data-testid={`faq-${i}`}
                      >
                        {q}
                        <motion.span initial={false} animate={{ rotate: open ? 45 : 0 }} className="shrink-0 text-ink-soft">
                          <Plus className="h-5 w-5" aria-hidden="true" />
                        </motion.span>
                      </button>
                    </h3>
                    <AnimatePresence initial={false}>
                      {open && (
                        <motion.div id={`faq-${i}`} initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ duration: 0.25, ease }} className="overflow-hidden">
                          <p className="max-w-[60ch] pb-6 text-ink-soft">{a}</p>
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        <section className="dark-room relative flex min-h-[560px] items-end overflow-hidden bg-room text-room-text">
          <img src="/hero/threshold.webp" alt="" loading="lazy" className="absolute inset-0 h-full w-full object-cover" draggable={false} />
          <div className="absolute inset-0 bg-gradient-to-t from-room via-room/45 to-transparent" aria-hidden="true" />
          <div className="container-page relative flex flex-col gap-6 pb-14 pt-64 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <h2 className={h2}>{t.cta.title}</h2>
              <p className="mt-3 text-lg text-room-text/90">{t.cta.body}</p>
            </div>
            <ButtonLink to="/mulai" variant="lime" size="lg" data-testid="cta-start">{t.cta.button}</ButtonLink>
          </div>
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}
