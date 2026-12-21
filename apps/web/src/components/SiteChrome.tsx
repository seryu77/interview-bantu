import { Languages, Menu, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router";
import { useI18n } from "../i18n";
import { ButtonLink, Logo } from "./ui";

export function LangToggle({ dark = false }: { dark?: boolean }) {
  const { lang, setLang, t } = useI18n();
  return (
    <button
      type="button"
      onClick={() => setLang(lang === "id" ? "en" : "id")}
      aria-label={t.nav.switchLang}
      data-testid="lang-toggle"
      className={`inline-flex min-h-11 items-center gap-1.5 rounded-full px-3 text-sm font-bold ${
        dark ? "text-room-text hover:bg-white/10" : "text-ink hover:bg-ink/5"
      }`}
    >
      <Languages className="h-4 w-4" aria-hidden="true" />
      {lang === "id" ? "EN" : "ID"}
    </button>
  );
}

export function SiteHeader() {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const loc = useLocation();

  useEffect(() => setOpen(false), [loc.pathname, loc.hash]);
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const links = [
    { href: "/#cara-kerja", label: t.nav.how, id: "how" },
    { href: "/#tipe", label: t.nav.types, id: "types" },
    { href: "/#penilaian", label: t.nav.scoring, id: "scoring" },
    { href: "/#faq", label: t.nav.faq, id: "faq" },
  ];

  return (
    <header
      className={`sticky top-0 z-40 border-b ${scrolled ? "border-line bg-paper/90 backdrop-blur-md" : "border-transparent bg-paper"}`}
      style={{ transition: "background-color 200ms, border-color 200ms" }}
    >
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-3 focus:z-50 focus:rounded-lg focus:bg-white focus:px-4 focus:py-2">
        {t.common.skip}
      </a>
      <div className="container-page flex h-18 items-center justify-between gap-4 py-3">
        <Link to="/" aria-label={t.nav.home} data-testid="nav-logo">
          <Logo />
        </Link>
        <nav aria-label="Utama" className="hidden items-center gap-1 md:flex">
          {links.map((l) => (
            <a key={l.id} href={l.href} data-testid={`nav-${l.id}`} className="rounded-full px-3.5 py-2 text-[15px] font-semibold text-ink-soft hover:bg-ink/5 hover:text-ink">
              {l.label}
            </a>
          ))}
        </nav>
        <div className="flex items-center gap-1">
          <LangToggle />
          {/* Di halaman wizard tombol ini tidak berguna (temuan tes eksplorasi), jadi disembunyikan. */}
          {!loc.pathname.startsWith("/mulai") && (
            <span className="hidden sm:block">
              <ButtonLink to="/mulai" size="sm" data-testid="nav-start">
                {t.nav.start}
              </ButtonLink>
            </span>
          )}
          <button
            type="button"
            className="inline-flex h-11 w-11 items-center justify-center rounded-full hover:bg-ink/5 md:hidden"
            aria-label={open ? t.nav.close : t.nav.menu}
            aria-expanded={open}
            aria-controls="mobile-nav"
            onClick={() => setOpen((o) => !o)}
            data-testid="nav-menu"
          >
            {open ? <X aria-hidden="true" /> : <Menu aria-hidden="true" />}
          </button>
        </div>
      </div>
      <AnimatePresence>
        {open && (
          <motion.nav
            id="mobile-nav"
            aria-label="Menu"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="overflow-hidden border-t border-line bg-paper md:hidden"
          >
            <div className="container-page flex flex-col gap-1 py-4">
              {links.map((l) => (
                <a key={l.id} href={l.href} className="rounded-xl px-3 py-3 font-semibold hover:bg-ink/5">
                  {l.label}
                </a>
              ))}
              {!loc.pathname.startsWith("/mulai") && (
                <ButtonLink to="/mulai" className="mt-2">
                  {t.nav.start}
                </ButtonLink>
              )}
            </div>
          </motion.nav>
        )}
      </AnimatePresence>
    </header>
  );
}

export function SiteFooter() {
  const { t } = useI18n();
  return (
    <footer className="border-t border-line bg-paper">
      <div className="container-page grid gap-10 py-12 md:grid-cols-[1.4fr_1fr_1fr]">
        <div>
          <Logo />
          <p className="mt-3 max-w-xs text-ink-soft">{t.footer.tagline}</p>
        </div>
        <div>
          <h2 className="font-sans text-sm font-bold uppercase tracking-wider text-ink-soft">{t.footer.product}</h2>
          <ul className="mt-3 space-y-2">
            <li><a href="/#cara-kerja" className="font-semibold hover:text-brand">{t.nav.how}</a></li>
            <li><a href="/#tipe" className="font-semibold hover:text-brand">{t.nav.types}</a></li>
            <li><Link to="/mulai" className="font-semibold hover:text-brand">{t.nav.start}</Link></li>
          </ul>
        </div>
        <div>
          <h2 className="font-sans text-sm font-bold uppercase tracking-wider text-ink-soft">{t.footer.legal}</h2>
          <ul className="mt-3 space-y-2">
            <li><Link to="/privasi" className="font-semibold hover:text-brand" data-testid="footer-privacy">{t.footer.privacy}</Link></li>
            <li><Link to="/laporan/contoh" className="font-semibold hover:text-brand">{t.hero.sample}</Link></li>
            <li><a href="/#faq" className="font-semibold hover:text-brand">{t.nav.faq}</a></li>
          </ul>
        </div>
      </div>
      <div className="border-t border-line">
        <p className="container-page py-5 text-sm text-ink-soft">© 2026 InterviewBantu. {t.footer.rights}</p>
      </div>
    </footer>
  );
}
