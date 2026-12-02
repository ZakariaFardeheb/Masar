import { getLocale, getTranslations } from "next-intl/server";
import { Link } from "@/i18n/routing";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/shared/button";
import { Icon, type IconName } from "@/components/shared/icon";
import {
  Badge,
  Card,
  CountryChip,
  IconTile,
  KV,
  Progress,
  ScoreRing,
  SectionTitle,
  type Tone,
} from "@/components/shared/primitives";
import { api, ApiError } from "@/lib/api";
import type { AppStatus, Me } from "@/lib/api-types";
import { dayAndMonth, formatMillions, formatNumber } from "@/lib/format";
import meMock from "@/mocks/me.json";
import { ApplicationsDialog } from "./applications-dialog";

const STATUS_TONE: Record<AppStatus, Tone> = {
  not_started: "neutral",
  preparing: "warning",
  submitted: "success",
  accepted: "success",
  refused: "danger",
};

/** S7 — dashboard: next step, readiness, deadlines, agency path (US-12, GET /dashboard). */
export default async function DashboardPage() {
  const [t, locale, d, me] = await Promise.all([
    getTranslations("dashboard"),
    getLocale(),
    api.dashboard(),
    api.me().catch((error: unknown): Me | ApiError => error instanceof ApiError
      ? error
      : new ApiError(503, "API_UNAVAILABLE", "The account service is unavailable.")),
  ]);
  const account: Me =
    me instanceof ApiError
      ? structuredClone(meMock) as Me
      : me;
  const first = account.full_name.split(" ")[0];
  const stats: { icon: IconName; value: string; label: string; href: string }[] = [
    { icon: "compass", value: String(d.stats.matches), label: t("stats.matches"), href: "/programmes" },
    {
      icon: "calendar",
      value: t("stats.daysValue", { n: d.stats.days_to_next_deadline }),
      label: t("stats.deadline"),
      href: "/file",
    },
    {
      icon: "wallet",
      value: `${formatMillions(d.stats.lowest_cost_dzd, locale)} M DZD`,
      label: t("stats.cost"),
      href: "/programmes/p-02",
    },
    {
      icon: "mail",
      value: t("stats.alertsValue", { n: d.stats.alerts_this_month }),
      label: t("stats.alerts"),
      href: "/profile",
    },
  ];

  return (
    <>
      <PageHeader
        title={t("greeting", { name: first })}
        subtitle={t("subtitle", { n: d.deadlines.length, days: d.stats.days_to_next_deadline })}
      />
      <div className="flex flex-col gap-5">
        <div className="grid gap-5 *:min-w-0 xl:grid-cols-[minmax(0,1fr)_330px]">
          <section className="relative flex items-center gap-6 overflow-hidden rounded-[28px] bg-brand-gradient px-6 py-7 text-white shadow-glow sm:px-8">
            <div
              aria-hidden
              className="absolute -top-28 end-0 size-80 rounded-full bg-white/25 blur-[90px]"
            />
            <div className="relative flex flex-1 flex-col gap-2.5">
              <p className="eyebrow opacity-80">{t("nextStep")}</p>
              <h2 className="text-h2">{d.next_step.label}</h2>
              <p className="text-body-m opacity-85">{d.next_step.detail}</p>
              <Button href={d.next_step.link} variant="white" size="m" arrow className="mt-1 w-fit">
                {t("openFile")}
              </Button>
            </div>
            <div className="relative hidden sm:block">
              <ScoreRing value={d.readiness} size={104} light label={`${d.readiness}%`} />
            </div>
          </section>
          <Card className="flex flex-col gap-3 rounded-[28px] p-[22px]">
            <div className="flex items-center gap-3">
              <ScoreRing value={100} size={52} tone="success" label="✓" />
              <div>
                <p className="text-label-m text-ink-900">{t("profile.title")}</p>
                <p className="text-caption text-ink-500">{t("profile.sub")}</p>
              </div>
            </div>
            <KV k={t("profile.bac")} v={<bdi>{d.profile_summary.bac}</bdi>} />
            <KV k={t("profile.languages")} v={<bdi>{d.profile_summary.languages}</bdi>} />
            <KV
              k={t("profile.budget")}
              v={<bdi>{`${formatNumber(d.profile_summary.budget_dzd, locale)} DZD`}</bdi>}
            />
            <Link href="/profile" className="inline-flex items-center gap-1.5 text-label-s text-brand-600">
              {t("profile.edit")}
              <Icon name="arrow-right" size={16} />
            </Link>
          </Card>
        </div>

        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {stats.map((s) => (
            <Link
              key={s.label}
              href={s.href}
              className="glass flex flex-col gap-2 rounded-[22px] p-[18px] transition duration-300 ease-smooth hover:-translate-y-0.5 hover:shadow-glow-soft"
            >
              <IconTile name={s.icon} />
              <bdi className="text-num-m text-ink-900">{s.value}</bdi>
              <span className="text-caption text-ink-500">{s.label}</span>
            </Link>
          ))}
        </div>

        <div className="grid gap-5 *:min-w-0 xl:grid-cols-[minmax(0,1fr)_380px]">
          <Card className="px-[22px] pb-2 pt-5">
            <SectionTitle
              action={
                d.applications.length > 3 ? <ApplicationsDialog applications={d.applications} locale={locale} /> : null
              }
            >
              {t("deadlines.title")}
            </SectionTitle>
            <ul className="mt-3">
              {d.applications.slice(0, 3).map((dl, i) => {
                const { day, month } = dl.deadline ? dayAndMonth(dl.deadline, locale) : { day: "—", month: "" };
                return (
                  <li key={dl.application_id} className="border-t border-surface-line first:border-t-0">
                    <Link
                      href={`/programmes/${dl.program_id}`}
                      className="flex items-center gap-4 py-3.5 transition hover:opacity-80"
                    >
                      <span
                        className={
                          i === 0
                            ? "flex h-14 w-[54px] shrink-0 flex-col items-center justify-center rounded-[14px] bg-brand-600 text-white shadow-glow"
                            : "flex h-14 w-[54px] shrink-0 flex-col items-center justify-center rounded-[14px] bg-brand-50 text-brand-600"
                        }
                      >
                        <span className="text-num-m">{day}</span>
                        <span className="text-caption">{month}</span>
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="block truncate text-label-m text-ink-900">{dl.institution}</span>
                        <span className="block truncate text-body-s text-ink-500">{dl.program}</span>
                      </span>
                      <span className="hidden w-40 flex-col gap-1.5 2xl:flex">
                        <span className="text-caption text-ink-500">
                          {t("deadlines.ready", { n: dl.file_ready })}
                        </span>
                        <Progress value={dl.file_ready} tone={dl.file_ready === 100 ? "success" : "brand"} />
                      </span>
                      <Badge tone={STATUS_TONE[dl.status]}>{t(`status.${dl.status}`)}</Badge>
                      <Icon name="chevron-right" size={18} className="text-ink-400" />
                    </Link>
                  </li>
                );
              })}
            </ul>
          </Card>

          <div className="flex flex-col gap-5">
            <Card className="flex flex-col gap-3">
              <SectionTitle
                action={
                  <Link href="/programmes" className="text-label-s text-brand-600">
                    {t("matches.all")}
                  </Link>
                }
              >
                {t("matches.title")}
              </SectionTitle>
              {d.top_matches.map((m) => (
                <Link
                  key={m.program_id}
                  href={`/programmes/${m.program_id}`}
                  className="flex items-center gap-3 transition hover:opacity-80"
                >
                  <CountryChip code={m.country} size={38} />
                  <span className="flex-1 text-label-s text-ink-900">{m.label}</span>
                  <ScoreRing value={m.score} size={40} tone={m.score >= 75 ? "success" : "warning"} />
                </Link>
              ))}
            </Card>
            <section className="relative flex flex-col gap-2.5 overflow-hidden rounded-[24px] bg-ink-900 p-5 text-white">
              <div
                aria-hidden
                className="absolute -top-20 end-0 size-56 rounded-full bg-brand-600/60 blur-[60px]"
              />
              <p className="relative flex items-center gap-2 text-label-m">
                <Icon name="building" size={18} />
                {t("agency.title")}
              </p>
              <p className="relative text-body-s opacity-75">{t("agency.text", { n: d.agencies_count })}</p>
              <Link
                href="/agencies"
                className="relative inline-flex w-fit items-center gap-1.5 rounded-full border border-white/30 bg-white/10 px-3.5 py-2 text-label-s transition hover:bg-white/20"
              >
                {t("agency.cta")}
                <Icon name="arrow-right" size={14} />
              </Link>
            </section>
          </div>
        </div>
      </div>
    </>
  );
}
