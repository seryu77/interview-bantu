import { useGSAP } from "@gsap/react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { SplitText } from "gsap/SplitText";
import { ArrowRight, AudioLines, ClipboardPaste, FileBarChart2, Mic, MicOff, Plus, ShieldCheck } from "lucide-react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router";
import Gembul from "../components/Gembul";
import proBicara from "../assets/gembul/pro-bicara.svg";
import proRamah from "../assets/gembul/pro-ramah.svg";
import proTegas from "../assets/gembul/pro-tegas.svg";
import { SiteFooter, SiteHeader } from "../components/SiteChrome";
import { ButtonLink, Pill } from "../components/ui";
import { useI18n } from "../i18n";
import { INTERVIEW_TYPES, INTERVIEWERS } from "../lib/catalog";

gsap.registerPlugin(useGSAP, ScrollTrigger, SplitText);

/** Hero: Gembul berjas mengucapkan pertanyaan contoh kata demi kata, mulut ikut bergerak. */
function HeroMascot() {
  const { t } = useI18n();
  const reduce = useReducedMotion();
  const words = useMemo(() => t.hero.caption.split(" "), [t.hero.caption]);
  const [shown, setShown] = useState(reduce ? words.length : 0);
  const [talking, setTalking] = useState(false);
  const [mouthOpen, setMouthOpen] = useState(false);

  // Ketik pertanyaan kata demi kata, jeda, lalu ulangi.
  useEffect(() => {
    if (reduce) return;
    let i = 0;
    let timer = 0;
    const step = () => {
      if (i < words.length) {
        i += 1;
        setShown(i);
        setTalking(true);
        timer = window.setTimeout(step, 260);
      } else {
        setTalking(false);
        timer = window.setTimeout(() => {
          i = 0;
          setShown(0);
          step();
        }, 4200);
      }
    };
    timer = window.setTimeout(step, 1400);
    return () => clearTimeout(timer);
  }, [words, reduce]);

  // Kepak mulut selama bicara.
  useEffect(() => {
    if (!talking) {
      setMouthOpen(false);
      return;
    }
    const iv = window.setInterval(() => setMouthOpen((o) => !o), 140);
    return () => clearInterval(iv);
  }, [talking]);

  const bars = [0.5, 0.9, 0.6, 1, 0.7, 0.4];

  return (
    <div className="hero-call relative mx-auto aspect-[1/1.05] w-full max-w-[520px]" data-testid="hero-mascot">
      <div className="absolute inset-x-4 bottom-4 top-24 rounded-[48%_52%_44%_56%] bg-brand-tint" aria-hidden="true" />
      <div className="absolute left-0 top-28 h-20 w-20 rotate-12 rounded-3xl bg-lime" aria-hidden="true" />
      <div className="absolute bottom-16 right-2 h-16 w-16 rounded-full bg-coral" aria-hidden="true" />
      <div className="absolute right-16 top-24 h-9 w-9 rounded-full bg-sun" aria-hidden="true" />

      {/* Gelembung pertanyaan */}
      <div className="absolute inset-x-6 top-0 z-20 sm:left-10 sm:right-0">
        <div className="relative rounded-3xl border-2 border-ink bg-white px-5 py-4 shadow-[0_6px_0_#15132b]">
          <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-ink-soft">
            <span className={`h-2 w-2 rounded-full ${talking ? "bg-coral" : "bg-ink/25"}`} aria-hidden="true" /> {t.hero.speaker}
          </p>
          <p className="mt-1.5 min-h-[3.2em] font-display text-lg font-bold leading-snug sm:text-xl" aria-live="off">
            {words.slice(0, shown).join(" ")}
            {talking && <span className="ml-0.5 inline-block h-5 w-[3px] translate-y-1 animate-pulse bg-brand" aria-hidden="true" />}
          </p>
          <span className="absolute -bottom-[14px] left-1/2 h-6 w-6 -translate-x-1/2 rotate-45 border-b-2 border-r-2 border-ink bg-white" aria-hidden="true" />
        </div>
      </div>

      {/* Gembul berjas */}
      <div className="absolute bottom-0 left-1/2 w-[80%] -translate-x-1/2">
        <motion.div
          animate={reduce ? undefined : { y: [0, -8, 0] }}
          transition={{ duration: 3.2, repeat: Infinity, ease: "easeInOut" }}
          className="relative aspect-square"
        >
          <img src={proRamah} alt={t.gembul.alt} className="absolute inset-0 h-full w-full" draggable={false} />
          <img src={proBicara} alt="" aria-hidden="true" className={`absolute inset-0 h-full w-full ${mouthOpen ? "opacity-100" : "opacity-0"}`} draggable={false} />
        </motion.div>
      </div>

      {/* Kartu kecil yang melayang */}
      <motion.div
        className="absolute bottom-24 left-0 z-20 rounded-2xl border-2 border-ink bg-white px-3.5 py-2.5 shadow-[0_4px_0_#15132b]"
        animate={reduce ? undefined : { y: [0, -6, 0], rotate: [-3, -1, -3] }}
        transition={{ duration: 3.6, repeat: Infinity, ease: "easeInOut" }}
        aria-hidden="true"
      >
        <p className="text-[11px] font-bold uppercase tracking-wider text-ink-soft">{t.hero.chipListening}</p>
        <div className="mt-1.5 flex h-6 items-end gap-1">
          {bars.map((h, i) => (
            <motion.span
              key={i}
              className="w-1.5 rounded-full bg-brand"
              style={{ height: `${h * 100}%`, originY: 1 }}
              animate={reduce ? undefined : { scaleY: [0.35, 1, 0.5, 0.9, 0.35] }}
              transition={{ duration: 1.1, repeat: Infinity, delay: i * 0.12, ease: "easeInOut" }}
            />
          ))}
        </div>
      </motion.div>
      <motion.div
        className="absolute bottom-44 right-0 z-20 rounded-2xl border-2 border-ink bg-white px-3.5 py-2.5 shadow-[0_4px_0_#15132b]"
        animate={reduce ? undefined : { y: [0, 7, 0], rotate: [3, 1, 3] }}
        transition={{ duration: 4, repeat: Infinity, ease: "easeInOut" }}
        aria-hidden="true"
      >
        <p className="text-[11px] font-bold uppercase tracking-wider text-ink-soft">{t.hero.chipScore}</p>
        <p className="font-display text-2xl font-extrabold text-brand">3,5<span className="text-sm text-ink-soft"> / 4</span></p>
        <div className="mt-1 h-2 w-24 overflow-hidden rounded-full bg-ink/10">
          <div className="h-full w-[87%] rounded-full bg-lime-deep" />
        </div>
      </motion.div>
    </div>
  );
}

export function OfficeBackdrop() {
  return (
    <svg viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" className="absolute inset-0 h-full w-full opacity-70" aria-hidden="true">
      <rect x="24" y="30" width="130" height="150" rx="6" fill="#3b4867" />
      <rect x="32" y="38" width="55" height="64" fill="#5d7aa8" opacity="0.6" />
      <rect x="92" y="38" width="55" height="64" fill="#5d7aa8" opacity="0.45" />
      <rect x="32" y="108" width="55" height="64" fill="#5d7aa8" opacity="0.4" />
      <rect x="92" y="108" width="55" height="64" fill="#5d7aa8" opacity="0.55" />
      <rect x="290" y="60" width="80" height="8" rx="2" fill="#4a5677" />
      <rect x="296" y="36" width="14" height="24" rx="2" fill="#d4f25a" opacity="0.7" />
      <rect x="314" y="30" width="12" height="30" rx="2" fill="#ff6b4a" opacity="0.7" />
      <rect x="330" y="40" width="16" height="20" rx="2" fill="#ffc93c" opacity="0.7" />
      <path d="M330 300 C328 240 340 210 352 196 C346 230 350 260 356 300 Z" fill="#2f6b4f" />
      <path d="M352 300 C360 236 380 214 392 206 C380 240 372 270 370 300 Z" fill="#3c8a63" />
      <rect x="336" y="262" width="34" height="38" rx="4" fill="#c9a27a" />
    </svg>
  );
}

const TYPE_ICON_BG = ["bg-brand-tint", "bg-lime", "bg-coral-tint", "bg-[#fff1c9]"];

export default function Landing() {
  const { t, lang } = useI18n();
  const root = useRef<HTMLDivElement>(null);

  useGSAP(
    () => {
      const mm = gsap.matchMedia();
      mm.add("(prefers-reduced-motion: no-preference)", () => {
        const split = SplitText.create(".hero-title", { type: "words", mask: "words" });
        const tl = gsap.timeline({ defaults: { ease: "power4.out" } });
        tl.from(split.words, { yPercent: 110, duration: 0.9, stagger: 0.045 })
          .from(".hero-fade", { y: 18, opacity: 0, duration: 0.6, stagger: 0.08 }, "-=0.55")
          .from(".hero-call", { y: 40, opacity: 0, rotate: 2, duration: 0.9, ease: "back.out(1.4)" }, "-=0.7");

        gsap.utils.toArray<HTMLElement>(".reveal-group").forEach((group) => {
          gsap.from(group.querySelectorAll(".reveal"), {
            y: 28,
            opacity: 0,
            scale: 0.97,
            duration: 0.6,
            stagger: 0.08,
            ease: "back.out(1.4)",
            scrollTrigger: { trigger: group, start: "top 82%", once: true },
          });
        });

        gsap.from(".score-bar", {
          scaleX: 0,
          transformOrigin: "left center",
          duration: 1,
          stagger: 0.12,
          ease: "power3.out",
          scrollTrigger: { trigger: ".score-demo", start: "top 80%", once: true },
        });

        gsap.to(".how-line", {
          scaleX: 1,
          ease: "none",
          scrollTrigger: { trigger: ".how-steps", start: "top 75%", end: "bottom 60%", scrub: 0.6 },
        });
        return () => split.revert();
      });
      return () => mm.revert();
    },
    { scope: root, dependencies: [lang], revertOnUpdate: true },
  );

  const typeCopy = {
    screening: [t.types.screening, t.types.screeningD],
    behavioral: [t.types.behavioral, t.types.behavioralD],
    technical: [t.types.technical, t.types.technicalD],
    final: [t.types.final, t.types.finalD],
  } as const;

  const steps = [
    { icon: ClipboardPaste, title: t.how.s1, body: t.how.s1d },
    { icon: Mic, title: t.how.s2, body: t.how.s2d },
    { icon: FileBarChart2, title: t.how.s3, body: t.how.s3d },
  ];

  const faqs = [
    [t.faq.q1, t.faq.a1],
    [t.faq.q2, t.faq.a2],
    [t.faq.q3, t.faq.a3],
    [t.faq.q4, t.faq.a4],
  ];
  const [openFaq, setOpenFaq] = useState<number | null>(0);

  return (
    <div ref={root}>
      <SiteHeader />
      <main id="main">
        {/* Hero */}
        <section className="grain relative overflow-hidden">
          <div className="container-page grid items-center gap-14 pb-20 pt-10 lg:grid-cols-[1.05fr_1fr] lg:pb-28 lg:pt-16">
            <div>
              <p className="hero-fade">
                <Pill tone="lime">
                  <AudioLines className="h-3.5 w-3.5" aria-hidden="true" /> {t.hero.eyebrow}
                </Pill>
              </p>
              {/* key={lang}: SplitText mengubah DOM judul, jadi elemen dibuat ulang saat bahasa berganti. */}
              <h1 key={lang} className="hero-title mt-5 text-[2.6rem] font-extrabold leading-[1.04] sm:text-6xl lg:text-[4.2rem]">{t.hero.title}</h1>
              <p className="hero-fade mt-6 max-w-xl text-lg text-ink-soft">{t.hero.lead}</p>
              <div className="hero-fade mt-8 flex flex-wrap items-center gap-3">
                <ButtonLink to="/mulai" variant="lime" size="lg" data-testid="hero-start">
                  {t.hero.cta} <ArrowRight className="h-5 w-5" aria-hidden="true" />
                </ButtonLink>
                <ButtonLink to="/laporan/contoh" variant="outline" size="lg" data-testid="hero-sample">
                  {t.hero.sample}
                </ButtonLink>
              </div>
              <p className="hero-fade mt-4 flex items-center gap-2 text-sm text-ink-soft">
                <ShieldCheck className="h-4 w-4 text-ok" aria-hidden="true" /> {t.hero.note}
              </p>
            </div>
            <HeroMascot />
          </div>
        </section>

        {/* Fakta singkat */}
        <section aria-label="Ringkasan" className="border-y-2 border-ink bg-ink text-paper">
          <div className="reveal-group container-page grid gap-6 py-8 sm:grid-cols-3">
            {[
              [t.facts.a, t.facts.aSub],
              [t.facts.b, t.facts.bSub],
              [t.facts.c, t.facts.cSub],
            ].map(([a, b]) => (
              <div key={a} className="reveal">
                <p className="font-display text-2xl font-bold text-lime">{a}</p>
                <p className="text-paper/75">{b}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Cara kerja */}
        <section id="cara-kerja" className="scroll-mt-20 py-24">
          <div className="container-page">
            <p className="font-bold text-brand">{t.how.eyebrow}</p>
            <h2 className="mt-2 max-w-2xl text-4xl font-extrabold sm:text-5xl">{t.how.title}</h2>
            <div className="how-steps reveal-group relative mt-14 grid gap-6 md:grid-cols-3">
              <div className="absolute left-0 right-0 top-9 hidden h-1 rounded bg-line md:block" aria-hidden="true">
                <div className="how-line h-full origin-left scale-x-0 rounded bg-brand" />
              </div>
              {steps.map((s, i) => (
                <article key={s.title} className="reveal relative rounded-3xl border-2 border-ink bg-white p-6 shadow-[0_6px_0_#15132b]">
                  <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand text-white">
                    <s.icon className="h-6 w-6" aria-hidden="true" />
                  </span>
                  <p className="mt-5 text-sm font-bold text-ink-soft">0{i + 1}</p>
                  <h3 className="mt-1 text-2xl font-bold">{s.title}</h3>
                  <p className="mt-2 text-ink-soft">{s.body}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        {/* Tipe interview */}
        <section id="tipe" className="scroll-mt-20 bg-brand-tint/60 py-24">
          <div className="container-page">
            <p className="font-bold text-brand">{t.types.eyebrow}</p>
            <h2 className="mt-2 max-w-2xl text-4xl font-extrabold sm:text-5xl">{t.types.title}</h2>
            <div className="reveal-group mt-12 grid gap-5 sm:grid-cols-2">
              {INTERVIEW_TYPES.map((it, i) => {
                const [name, desc] = typeCopy[it.id];
                const card = (
                  <>
                    <div className="flex items-start justify-between gap-4">
                      <div className={`h-14 w-14 overflow-hidden rounded-2xl ${TYPE_ICON_BG[i]}`}>
                        <img src={it.id === "final" ? proTegas : proRamah} alt="" className="h-full w-full" draggable={false} />
                      </div>
                      {it.available ? <Pill tone="lime">{t.types.available}</Pill> : <Pill tone="muted">{t.types.soon}</Pill>}
                    </div>
                    <h3 className="mt-5 text-2xl font-bold">{name}</h3>
                    <p className="mt-2 text-ink-soft">{desc}</p>
                    <p className="mt-5 text-sm font-semibold text-ink-soft">
                      {it.minutes} {t.types.minutes} · {t.types.with} {INTERVIEWERS[it.interviewer].name}
                    </p>
                  </>
                );
                return it.available ? (
                  <motion.div key={it.id} className="reveal" whileHover={{ y: -6, rotate: i % 2 ? 0.6 : -0.6 }} transition={{ type: "spring", stiffness: 300, damping: 18 }}>
                    <Link
                      to={`/mulai?tipe=${it.id}`}
                      data-testid={`type-card-${it.id}`}
                      className="block h-full rounded-3xl border-2 border-ink bg-white p-6 shadow-[0_6px_0_#15132b]"
                    >
                      {card}
                    </Link>
                  </motion.div>
                ) : (
                  <div key={it.id} className="reveal rounded-3xl border-2 border-dashed border-ink/25 bg-white/60 p-6" aria-disabled="true" data-testid={`type-card-${it.id}`}>
                    {card}
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        {/* Penilaian */}
        <section id="penilaian" className="scroll-mt-20 py-24">
          <div className="container-page grid items-center gap-14 lg:grid-cols-2">
            <div className="reveal-group">
              <p className="reveal font-bold text-brand">{t.scoring.eyebrow}</p>
              <h2 className="reveal mt-2 text-4xl font-extrabold sm:text-5xl">{t.scoring.title}</h2>
              <p className="reveal mt-5 text-lg text-ink-soft">{t.scoring.lead}</p>
              <ul className="mt-6 space-y-3">
                {[t.scoring.p1, t.scoring.p2, t.scoring.p3].map((p) => (
                  <li key={p} className="reveal flex gap-3">
                    <span className="mt-1 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-lime" aria-hidden="true">
                      <Plus className="h-4 w-4" />
                    </span>
                    <span className="font-semibold">{p}</span>
                  </li>
                ))}
              </ul>
            </div>
            <div className="score-demo rounded-3xl border-2 border-ink bg-white p-6 shadow-[0_8px_0_#15132b]">
              <div className="flex items-center justify-between">
                <p className="font-bold">{t.scoring.demoTitle}</p>
                <span className="font-display text-4xl font-extrabold text-brand">72</span>
              </div>
              <div className="mt-6 space-y-4">
                {[
                  ["A2", lang === "id" ? "Struktur (STAR)" : "Structure (STAR)", 3],
                  ["A3", lang === "id" ? "Bukti dan dampak" : "Evidence and impact", 3.5],
                  ["A9", lang === "id" ? "Kolaborasi" : "Collaboration", 2.5],
                  ["D2", lang === "id" ? "Kelancaran" : "Fluency", 2],
                ].map(([id, name, s]) => (
                  <div key={id as string}>
                    <div className="flex justify-between text-sm font-semibold">
                      <span>{name}</span>
                      <span>{s} / 4</span>
                    </div>
                    <div className="mt-1.5 h-3 overflow-hidden rounded-full bg-ink/8">
                      <div
                        className={`score-bar h-full rounded-full ${(s as number) >= 3 ? "bg-brand" : "bg-coral"}`}
                        style={{ width: `${((s as number) / 4) * 100}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
              <blockquote className="mt-6 rounded-2xl bg-brand-tint p-4 text-[15px] italic text-brand-deep">{t.scoring.quote}</blockquote>
            </div>
          </div>
        </section>

        {/* Privasi */}
        <section className="pb-24">
          <div className="container-page">
            <div className="reveal-group flex flex-col items-start gap-6 rounded-3xl bg-ink p-8 text-paper sm:flex-row sm:items-center sm:p-10">
              <span className="reveal flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl bg-lime text-ink">
                <MicOff className="h-8 w-8" aria-hidden="true" />
              </span>
              <div className="reveal flex-1">
                <h2 className="text-3xl font-bold">{t.privacy.title}</h2>
                <p className="mt-2 max-w-2xl text-paper/80">{t.privacy.body}</p>
              </div>
              <Link to="/privasi" className="reveal inline-flex min-h-11 items-center gap-2 font-bold text-lime underline-offset-4 hover:underline" data-testid="privacy-link">
                {t.privacy.link} <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            </div>
          </div>
        </section>

        {/* FAQ */}
        <section id="faq" className="scroll-mt-20 pb-24">
          <div className="container-page max-w-3xl">
            <h2 className="text-4xl font-extrabold">{t.faq.title}</h2>
            <div className="mt-8 divide-y-2 divide-ink/10 rounded-3xl border-2 border-ink bg-white">
              {faqs.map(([q, a], i) => {
                const open = openFaq === i;
                return (
                  <div key={q}>
                    <h3 className="font-sans text-base">
                      <button
                        type="button"
                        className="flex min-h-16 w-full items-center justify-between gap-4 px-6 py-4 text-left font-bold"
                        aria-expanded={open}
                        aria-controls={`faq-${i}`}
                        onClick={() => setOpenFaq(open ? null : i)}
                        data-testid={`faq-${i}`}
                      >
                        {q}
                        <motion.span animate={{ rotate: open ? 45 : 0 }} className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-brand-tint text-brand">
                          <Plus className="h-4 w-4" aria-hidden="true" />
                        </motion.span>
                      </button>
                    </h3>
                    <AnimatePresence initial={false}>
                      {open && (
                        <motion.div
                          id={`faq-${i}`}
                          initial={{ height: 0, opacity: 0 }}
                          animate={{ height: "auto", opacity: 1 }}
                          exit={{ height: 0, opacity: 0 }}
                          transition={{ duration: 0.25, ease: [0.22, 1, 0.36, 1] }}
                          className="overflow-hidden"
                        >
                          <p className="px-6 pb-5 text-ink-soft">{a}</p>
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        {/* CTA */}
        <section className="pb-24">
          <div className="container-page">
            <div className="relative overflow-hidden rounded-[32px] border-2 border-ink bg-lime p-10 text-center shadow-[0_10px_0_#15132b] sm:p-14">
              <Gembul mood="semangat" size={150} bubble={t.gembul.cta} bubbleSide="right" className="-mt-6 mb-1" testId="gembul-cta" />
              <h2 className="text-4xl font-extrabold sm:text-5xl">{t.cta.title}</h2>
              <p className="mx-auto mt-3 max-w-md text-lg">{t.cta.body}</p>
              <ButtonLink to="/mulai" size="lg" className="mt-8" data-testid="cta-start">
                {t.cta.button} <ArrowRight className="h-5 w-5" aria-hidden="true" />
              </ButtonLink>
            </div>
          </div>
        </section>
      </main>
      <SiteFooter />
    </div>
  );
}
