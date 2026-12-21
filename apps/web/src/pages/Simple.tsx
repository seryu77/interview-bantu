import { ArrowLeft } from "lucide-react";
import Gembul from "../components/Gembul";
import { SiteFooter, SiteHeader } from "../components/SiteChrome";
import { ButtonLink } from "../components/ui";
import { useI18n } from "../i18n";

export function Privacy() {
  const { t } = useI18n();
  return (
    <div className="min-h-screen">
      <SiteHeader />
      <main id="main" className="container-page max-w-3xl pb-24 pt-10">
        <p className="font-bold text-brand">{t.privacyPage.updated}</p>
        <h1 className="mt-2 text-5xl font-extrabold">{t.privacyPage.title}</h1>
        <dl className="mt-10 space-y-4">
          {t.privacyPage.items.map(([k, v]) => (
            <div key={k} className="rounded-3xl border-2 border-ink/15 bg-white p-6">
              <dt className="font-display text-xl font-bold">{k}</dt>
              <dd className="mt-1 text-ink-soft">{v}</dd>
            </div>
          ))}
        </dl>
        <ButtonLink to="/" variant="outline" className="mt-10" data-testid="privacy-back">
          <ArrowLeft className="h-5 w-5" aria-hidden="true" /> {t.privacyPage.back}
        </ButtonLink>
      </main>
      <SiteFooter />
    </div>
  );
}

export function NotFound() {
  const { t } = useI18n();
  return (
    <div className="min-h-screen">
      <SiteHeader />
      <main id="main" className="container-page flex flex-col items-center py-28 text-center">
        <Gembul mood="kaget" size={170} bubble={t.gembul.notFound} bubbleSide="right" testId="gembul-404" />
        <p className="font-display text-[7rem] font-extrabold leading-none text-brand">404</p>
        <h1 className="mt-4 text-4xl font-extrabold" data-testid="not-found">{t.notFound.title}</h1>
        <p className="mt-3 text-lg text-ink-soft">{t.notFound.body}</p>
        <ButtonLink to="/" variant="lime" size="lg" className="mt-8" data-testid="not-found-home">{t.notFound.home}</ButtonLink>
      </main>
    </div>
  );
}
