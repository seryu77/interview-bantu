import { ArrowLeft } from "lucide-react";
import { SiteFooter, SiteHeader } from "../components/SiteChrome";
import { ButtonLink } from "../components/ui";
import { useI18n } from "../i18n";

export function Privacy() {
  const { t } = useI18n();
  return (
    <div className="min-h-screen">
      <SiteHeader />
      <main id="main" className="container-page max-w-3xl pb-24 pt-10">
        <p className="text-ink-soft">{t.privacyPage.updated}</p>
        <h1 className="mt-2 text-5xl font-semibold">{t.privacyPage.title}</h1>
        <dl className="mt-10 divide-y divide-line">
          {t.privacyPage.items.map(([k, v]) => (
            <div key={k} className="grid gap-1 py-6 sm:grid-cols-[180px_1fr]">
              <dt className="font-display text-xl font-bold">{k}</dt>
              <dd className="text-ink-soft">{v}</dd>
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
      <main id="main" className="container-page flex min-h-[70vh] flex-col items-start justify-center py-28">
        <h1 className="mt-4 text-4xl font-semibold" data-testid="not-found">{t.notFound.title}</h1>
        <p className="mt-3 text-lg text-ink-soft">{t.notFound.body}</p>
        <ButtonLink to="/" variant="lime" size="lg" className="mt-8" data-testid="not-found-home">{t.notFound.home}</ButtonLink>
      </main>
    </div>
  );
}
