import { getLocale, getTranslations } from "next-intl/server";
import { Link } from "@/i18n/routing";
import { Logo } from "@/components/shared/brand";
import { LanguageSwitcher } from "@/components/shared/language-switcher";
import { Button } from "@/components/shared/button";
import { Icon, type IconName } from "@/components/shared/icon";
import { Badge, GlowOrbs, Progress, ScoreRing } from "@/components/shared/primitives";
import { formatNumber } from "@/lib/format";

/** S1 — public home (Figma "02 · Landing"). */
export default async function LandingPage() {
  const t = await getTranslations("landing");
  const locale = await getLocale();
  const features: { icon: IconName; key: string; wide?: boolean; accent?: boolean }[] = [
    { icon: "sparkle", key: "profile", wide: true, accent: true },
    { icon: "chart", key: "chances" },
    { icon: "wallet", key: "cost" },
    { icon: "shield", key: "documents" },
    { icon: "pen", key: "letter" },
  ];
  const steps: { icon: IconName; key: string }[] = [
    { icon: "upload", key: "s1" },
    { icon: "compass", key: "s2" },
    { icon: "wallet", key: "s3" },
    { icon: "check", key: "s4" },
  ];
  const plans = [
    { id: "free", price: 0, feats: ["f1", "f2", "f3"] },
    { id: "standard", price: 2900, feats: ["f1", "f2", "f3", "f4"], hl: true },
    { id: "premium", price: 6900, feats: ["f1", "f2", "f3", "f4"] },
  ] as const;

  return (
    <div className="overflow-hidden">
      {/* ---------------- HERO ---------------- */}
      <section className="p-3 sm:p-5">
        <div className="relative overflow-hidden rounded-[32px] bg-hero-gradient px-5 pb-12 pt-5 sm:rounded-[40px] sm:px-16 sm:pb-14 sm:pt-6">
          <GlowOrbs variant="hero" />
          <div
            aria-hidden
            className="pointer-events-none absolute inset-0 opacity-[0.08] [background-image:linear-gradient(white_1px,transparent_1px),linear-gradient(90deg,white_1px,transparent_1px)] [background-size:100px_100px]"
          />
          <nav className="glass-on-color relative flex items-center justify-between rounded-full py-2.5 pe-2.5 ps-5">
            <Logo href="/" light />
            <div className="hidden items-center gap-8 lg:flex">
              {(["how", "features", "costs", "agencies", "plans"] as const).map((k) => (
                <a
                  key={k}
                  href={`#${k}`}
                  className="whitespace-nowrap text-label-s text-white/90 transition hover:text-white"
                >
                  {t(`nav.${k}`)}
                </a>
              ))}
            </div>
            <div className="flex items-center gap-2.5">
              <LanguageSwitcher onColor />
              <Button href="/sign-in" variant="white" size="m" arrow>
                {t("nav.start")}
              </Button>
            </div>
          </nav>

          <div className="relative grid items-center gap-10 pt-12 lg:grid-cols-[600px_1fr] lg:pt-16">
            <div className="flex flex-col gap-6 text-white">
              <span className="glass-on-color inline-flex w-fit items-center gap-2 rounded-full py-[7px] pe-3.5 ps-2 text-label-s">
                <span className="rounded-full bg-white px-2 py-0.5 text-caption text-brand-600">
                  {t("hero.new")}
                </span>
                {t("hero.pill")}
              </span>
              <h1 className="font-display text-[40px] font-semibold leading-[46px] tracking-[-1.5px] sm:text-display-xl">
                {t("hero.title")}
              </h1>
              <p className="text-body-l text-white/90">{t("hero.subtitle")}</p>
              <form
                action={`/${locale}/sign-in`}
                className="glass-on-color flex w-full max-w-[480px] items-center gap-2 rounded-full py-1.5 pe-1.5 ps-5"
              >
                <Icon name="mail" size={18} />
                <input
                  name="email"
                  type="email"
                  aria-label={t("hero.emailPlaceholder")}
                  placeholder={t("hero.emailPlaceholder")}
                  className="min-w-0 flex-1 bg-transparent text-body-m text-white outline-none placeholder:text-white/75"
                />
                <button
                  type="submit"
                  className="inline-flex items-center gap-2 rounded-full bg-white px-5 py-3 text-label-s text-brand-600 shadow-[0_0_24px_rgba(255,255,255,.35)] transition hover:bg-brand-50"
                >
                  {t("hero.cta")}
                  <Icon name="arrow-right" size={16} />
                </button>
              </form>
              <ul className="flex flex-wrap gap-x-5 gap-y-2">
                {(["t1", "t2", "t3"] as const).map((k) => (
                  <li key={k} className="flex items-center gap-1.5 text-label-s text-white/90">
                    <Icon name="check" size={16} />
                    {t(`hero.${k}`)}
                  </li>
                ))}
              </ul>
            </div>

            {/* Floating glass UI */}
            <div className="relative hidden h-[520px] lg:block" aria-hidden>
              <div className="glass absolute end-0 top-0 flex items-center gap-2 rounded-full px-4 py-2.5 text-label-s text-ink-900">
                <Icon name="sparkle" size={16} className="text-brand-600" />
                {t("hero.chipAi")}
              </div>
              <div className="glass absolute start-[200px] top-10 flex w-[360px] flex-col gap-3.5 rounded-[28px] p-[22px]">
                <div className="flex items-center justify-between">
                  <span className="text-label-s text-ink-500">{t("hero.bestMatch")}</span>
                  <Badge tone="success">{t("hero.highChance")}</Badge>
                </div>
                <div className="flex items-center gap-3.5">
                  <ScoreRing value={86} size={64} tone="success" />
                  <div>
                    <p className="text-label-m text-ink-900">Licence Mathématiques</p>
                    <p className="text-body-s text-ink-500">Université Lyon 1 · France</p>
                  </div>
                </div>
                {(
                  [
                    ["average", 90],
                    ["language", 60],
                    ["budget", 95],
                  ] as const
                ).map(([k, v]) => (
                  <div key={k} className="flex flex-col gap-1.5">
                    <div className="flex justify-between text-label-s">
                      <span className="text-ink-700">{t(`hero.${k}`)}</span>
                      <span className="text-ink-900">{v}%</span>
                    </div>
                    <Progress value={v} tone={v < 70 ? "warning" : "brand"} />
                  </div>
                ))}
              </div>
              <div className="glass absolute start-10 top-[330px] flex w-[270px] flex-col gap-2 rounded-[24px] px-5 py-[18px]">
                <span className="flex items-center gap-2 text-label-s text-ink-500">
                  <span className="rounded-[10px] bg-brand-50 p-[7px] text-brand-600">
                    <Icon name="wallet" size={16} />
                  </span>
                  {t("hero.firstYear")}
                </span>
                <p className="flex items-baseline gap-1.5">
                  <span className="text-num-l text-ink-900">{formatNumber(1624000, locale)}</span>
                  <span className="text-label-s text-ink-500">DZD</span>
                </p>
                <Badge tone="success" className="w-fit">
                  {t("hero.fits")}
                </Badge>
              </div>
              <div className="glass absolute start-[360px] top-[420px] flex items-center gap-3 rounded-[20px] py-3.5 pe-[18px] ps-3.5">
                <span className="flex h-12 w-[46px] flex-col items-center justify-center rounded-[14px] bg-brand-600 text-white shadow-glow">
                  <span className="text-num-m">15</span>
                  <span className="text-caption">JAN</span>
                </span>
                <span>
                  <p className="text-label-s text-ink-900">{t("hero.reminder")}</p>
                  <p className="text-caption text-ink-500">{t("hero.reminderSub")}</p>
                </span>
              </div>
            </div>
          </div>

          <div className="relative flex flex-wrap items-center justify-center gap-x-12 gap-y-4 pt-14 text-white">
            <span className="text-label-s text-white/75">{t("hero.strip")}</span>
            {(["FR", "DE", "BE", "IT", "ES"] as const).map((c) => (
              <span key={c} className="flex items-center gap-2.5">
                <span className="glass-on-color flex size-[34px] items-center justify-center rounded-full text-caption">
                  {c}
                </span>
                <span className="text-h3">{t(`countries.${c}`)}</span>
              </span>
            ))}
          </div>
        </div>
      </section>

      <div className="mx-auto flex max-w-[1200px] flex-col gap-[120px] px-4 py-[120px]">
        {/* ---------------- FEATURES ---------------- */}
        <section id="features" className="flex scroll-mt-10 flex-col items-center gap-12">
          <SectionHead
            badge={t("features.badge")}
            title={t.rich("features.title", { hl: (c) => <span className="text-brand-600">{c}</span> })}
            sub={t("features.sub")}
          />
          <div className="grid w-full gap-5 md:grid-cols-[690fr_490fr]">
            {features.map((f) => (
              <article
                key={f.key}
                id={f.key === "cost" ? "costs" : undefined}
                className={
                  f.accent
                    ? "flex min-h-[250px] flex-col gap-3.5 rounded-[28px] bg-brand-gradient p-7 text-white shadow-glow"
                    : "glass flex min-h-[250px] scroll-mt-10 flex-col gap-3.5 rounded-[28px] p-7"
                }
              >
                <span
                  className={
                    f.accent
                      ? "w-fit rounded-2xl bg-white/20 p-3"
                      : "w-fit rounded-2xl bg-brand-50 p-3 text-brand-600"
                  }
                >
                  <Icon name={f.icon} size={24} />
                </span>
                <h3 className={f.accent ? "text-h2 text-white" : "text-h2 text-ink-900"}>
                  {t(`features.${f.key}.title` as never)}
                </h3>
                <p className={f.accent ? "text-body-m text-white/90" : "text-body-m text-ink-500"}>
                  {t(`features.${f.key}.text` as never)}
                </p>
              </article>
            ))}
            <article className="glass flex flex-col items-start gap-8 rounded-[28px] p-7 md:col-span-2 md:flex-row md:items-center">
              <div className="flex flex-1 flex-col gap-3.5">
                <span className="w-fit rounded-2xl bg-brand-50 p-3 text-brand-600">
                  <Icon name="bell" size={24} />
                </span>
                <h3 className="text-h2 text-ink-900">{t("features.deadlines.title")}</h3>
                <p className="text-body-m text-ink-500">{t("features.deadlines.text")}</p>
              </div>
              <div className="flex flex-wrap gap-3.5">
                {(["d14", "d7", "d2"] as const).map((d, i) => (
                  <div
                    key={d}
                    className={
                      i === 0
                        ? "flex flex-col gap-1 rounded-[20px] bg-brand-600 px-[22px] py-4 text-white shadow-glow"
                        : "glass flex flex-col gap-1 rounded-[20px] px-[22px] py-4"
                    }
                  >
                    <span className="text-num-m">{t(`features.deadlines.${d}`)}</span>
                    <span
                      className={
                        i === 0
                          ? "flex items-center gap-1 text-caption"
                          : "flex items-center gap-1 text-caption text-ink-500"
                      }
                    >
                      <Icon name={i === 0 ? "check" : "mail"} size={14} />
                      {i === 0 ? t("features.deadlines.sent") : t("features.deadlines.scheduled")}
                    </span>
                  </div>
                ))}
              </div>
            </article>
          </div>
        </section>

        {/* ---------------- HOW IT WORKS ---------------- */}
        <section id="how" className="flex scroll-mt-10 flex-col gap-12">
          <SectionHead
            badge={t("how.badge")}
            title={t.rich("how.title", { hl: (c) => <span className="text-brand-600">{c}</span> })}
            sub={t("how.sub")}
          />
          <ol className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {steps.map((s, i) => (
              <li key={s.key} className="glass flex flex-col gap-3.5 rounded-[26px] p-[22px] pb-[26px]">
                <span
                  className={
                    i === 0
                      ? "w-fit rounded-full bg-brand-600 px-3 py-[5px] text-label-s text-white shadow-glow"
                      : "w-fit rounded-full bg-brand-600 px-3 py-[5px] text-label-s text-white"
                  }
                >
                  {t("how.step", { n: i + 1 })}
                </span>
                <h3 className="text-h3 text-ink-900">{t(`how.${s.key}.title` as never)}</h3>
                <p className="text-body-m text-ink-500">{t(`how.${s.key}.text` as never)}</p>
                <span className="mt-auto flex size-14 items-center justify-center rounded-[18px] border border-brand-100 bg-brand-50 text-brand-600">
                  <Icon name={s.icon} size={24} />
                </span>
              </li>
            ))}
          </ol>
        </section>

        {/* ---------------- TRUST BAND ---------------- */}
        <section
          id="agencies"
          className="relative flex scroll-mt-10 flex-col gap-12 overflow-hidden rounded-[40px] bg-ink-900 p-8 sm:p-14 lg:flex-row lg:items-center"
        >
          <div
            aria-hidden
            className="absolute -top-48 end-0 size-[500px] rounded-full bg-brand-600/50 blur-[150px]"
          />
          <div className="relative flex flex-1 flex-col gap-4 text-white">
            <span className="glass-on-color inline-flex w-fit items-center gap-1.5 rounded-full px-3 py-1.5 text-label-s">
              <Icon name="shield" size={14} />
              {t("trust.badge")}
            </span>
            <h2 className="text-display-l">{t("trust.title")}</h2>
            <p className="text-body-l text-white/75">{t("trust.text")}</p>
          </div>
          <div className="relative flex flex-col gap-3.5 lg:w-[420px]">
            {(["s1", "s2", "s3"] as const).map((s) => (
              <div
                key={s}
                className="glass-on-color flex items-center gap-4 rounded-[22px] px-[22px] py-[18px] text-white"
              >
                <span className="text-num-l">{t(`trust.${s}n` as never)}</span>
                <span className="text-body-m text-white/80">{t(`trust.${s}` as never)}</span>
              </div>
            ))}
          </div>
        </section>

        {/* ---------------- PLANS ---------------- */}
        <section id="plans" className="flex scroll-mt-10 flex-col gap-12">
          <SectionHead
            badge={t("plans.badge")}
            title={t.rich("plans.title", { hl: (c) => <span className="text-brand-600">{c}</span> })}
            sub={t("plans.sub")}
          />
          <div className="grid gap-5 lg:grid-cols-3">
            {plans.map((p) => {
              const hl = "hl" in p && p.hl;
              return (
                <article
                  key={p.id}
                  className={
                    hl
                      ? "flex flex-col gap-4 rounded-[30px] bg-brand-gradient p-7 text-white shadow-glow"
                      : "glass flex flex-col gap-4 rounded-[30px] p-7"
                  }
                >
                  <div className="flex items-center justify-between gap-3">
                    <h3 className={hl ? "text-h2 text-white" : "text-h2 text-ink-900"}>
                      {t(`plans.${p.id}.name`)}
                    </h3>
                    {hl ? (
                      <span className="glass-on-color rounded-full px-3 py-[5px] text-label-s">
                        {t(`plans.${p.id}.tag`)}
                      </span>
                    ) : (
                      <Badge tone="neutral">{t(`plans.${p.id}.tag`)}</Badge>
                    )}
                  </div>
                  <p className="flex items-baseline gap-1.5">
                    <span className="font-display text-[40px] font-semibold leading-[48px]">
                      {formatNumber(p.price, locale)} DZD
                    </span>
                    {p.price > 0 && (
                      <span className={hl ? "text-label-s" : "text-label-s text-ink-500"}>
                        {t("plans.oneTime")}
                      </span>
                    )}
                  </p>
                  <hr className={hl ? "border-white/30" : "border-surface-line"} />
                  <ul className="flex flex-1 flex-col gap-3">
                    {p.feats.map((f) => (
                      <li
                        key={f}
                        className={
                          hl
                            ? "flex items-center gap-2.5 text-body-m"
                            : "flex items-center gap-2.5 text-body-m text-ink-700"
                        }
                      >
                        <Icon name="check" size={18} className={hl ? "" : "text-success"} />
                        {t(`plans.${p.id}.${f}` as never)}
                      </li>
                    ))}
                  </ul>
                  <Button
                    href="/sign-in"
                    variant={hl ? "white" : p.id === "free" ? "secondary" : "glass"}
                    block
                    arrow
                  >
                    {t(`plans.${p.id}.cta`)}
                  </Button>
                </article>
              );
            })}
          </div>
          <p className="text-center text-body-s text-ink-400">{t("plans.note")}</p>
        </section>

        {/* ---------------- FINAL CTA ---------------- */}
        <section className="relative flex flex-col items-center gap-6 overflow-hidden rounded-[40px] bg-hero-gradient px-6 py-[72px] text-center text-white shadow-glow-soft">
          <div
            aria-hidden
            className="absolute -top-60 end-0 size-[600px] rounded-full bg-white/30 blur-[160px]"
          />
          <h2 className="relative max-w-[760px] text-display-l">{t("final.title")}</h2>
          <p className="relative text-body-l text-white/85">{t("final.sub")}</p>
          <div className="relative flex flex-wrap justify-center gap-3">
            <Button href="/sign-in" variant="white" arrow>
              {t("final.cta")}
            </Button>
            <a
              href="#how"
              className="glass-on-color inline-flex items-center rounded-full px-6 py-[15px] text-label-m transition hover:bg-white/25"
            >
              {t("final.secondary")}
            </a>
          </div>
        </section>
      </div>

      {/* ---------------- FOOTER ---------------- */}
      <footer className="mx-auto flex max-w-[1200px] flex-col justify-between gap-10 border-t border-surface-line px-4 pb-14 pt-10 md:flex-row">
        <div className="flex flex-col gap-3">
          <Logo href="/" />
          <p className="text-body-s text-ink-500">{t("footer.tagline")}</p>
          <p className="text-caption text-ink-400">{t("footer.copy")}</p>
        </div>
        <div className="grid grid-cols-2 gap-10 sm:grid-cols-3">
          <FooterCol
            title={t("footer.product")}
            links={[
              ["#features", t("nav.features")],
              ["#costs", t("nav.costs")],
              ["#agencies", t("nav.agencies")],
              ["#plans", t("nav.plans")],
            ]}
          />
          <FooterCol
            title={t("footer.company")}
            links={[
              ["#", t("footer.about")],
              ["#", t("footer.contact")],
              ["#", t("footer.privacy")],
            ]}
          />
          <div className="flex flex-col gap-2.5">
            <p className="text-label-s text-ink-900">{t("footer.language")}</p>
            <Link href="/" locale="fr" className="text-body-s text-ink-500 hover:text-ink-900">
              Français
            </Link>
            <Link href="/" locale="ar" className="text-body-s text-ink-500 hover:text-ink-900">
              العربية
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}

function SectionHead({ badge, title, sub }: { badge: string; title: React.ReactNode; sub: string }) {
  return (
    <div className="flex flex-col items-center gap-3.5 text-center">
      <Badge tone="neutral">{badge}</Badge>
      <h2 className="max-w-[780px] text-[32px] font-semibold leading-[40px] tracking-[-1px] text-ink-900 sm:text-display-l">
        {title}
      </h2>
      <p className="max-w-[640px] text-body-l text-ink-500">{sub}</p>
    </div>
  );
}

function FooterCol({ title, links }: { title: string; links: [string, string][] }) {
  return (
    <div className="flex flex-col gap-2.5">
      <p className="text-label-s text-ink-900">{title}</p>
      {links.map(([href, label]) => (
        <a key={label} href={href} className="text-body-s text-ink-500 hover:text-ink-900">
          {label}
        </a>
      ))}
    </div>
  );
}
