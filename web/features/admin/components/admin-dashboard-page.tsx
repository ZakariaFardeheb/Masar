import { connection } from "next/server";
import { getLocale, getTranslations } from "next-intl/server";
import { Link } from "@/i18n/routing";
import { DataTable, Td } from "./data-table";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/shared/button";
import { Icon, type IconName } from "@/components/shared/icon";
import { Badge, Card, IconTile, Progress, type Tone } from "@/components/shared/primitives";
import { JOB_TONE, PROGRAM_STATUS } from "./status";
import { api } from "@/lib/api";
import { formatDate, formatNumber } from "@/lib/format";

/** AD1 — dashboard: KPIs, weekly view, FX, readiness, jobs (UC-A1, UC-A10, US-17, US-20, US-25). */
export default async function AdminDashboardPage() {
  await connection(); // the header shows today's date, so this page renders at request time
  const [t, locale, s, setup, jobs, programs, costs] = await Promise.all([
    getTranslations("admin.dashboard"),
    getLocale(),
    api.admin.stats(),
    api.admin.setup(),
    api.admin.jobs(),
    api.admin.programs(),
    api.admin.costs(),
  ]);
  const ready = setup.items.filter((i) => i.ready).length;
  const kpis: {
    icon: IconName;
    label: string;
    value: string;
    badge: string;
    tone: Tone;
    bar?: number;
    href: string;
  }[] = [
    {
      icon: "user",
      label: t("kpi.signups"),
      value: formatNumber(s.signups, locale),
      badge: t("kpi.signupsWeek", { n: s.signups_week }),
      tone: "success",
      href: "/admin/students",
    },
    {
      icon: "check",
      label: t("kpi.completion"),
      value: `${s.completion_pct} %`,
      badge: t("kpi.completionTarget"),
      tone: "success",
      href: "/admin/students",
    },
    {
      icon: "sparkle",
      label: t("kpi.extraction"),
      value: `${s.extraction_success_pct} %`,
      badge: t("kpi.extractionSample"),
      tone: "brand",
      href: "/admin/audit",
    },
    {
      icon: "refresh",
      label: t("kpi.freshness"),
      value: `${s.freshness_pct} %`,
      badge: t("kpi.freshnessHint"),
      tone: "success",
      href: "/admin/programmes",
    },
    {
      icon: "wallet",
      label: t("kpi.ai"),
      value: formatNumber(s.ai_spend_today_dzd, locale),
      badge: t("kpi.aiCap", { cap: formatNumber(s.ai_cap_dzd, locale) }),
      tone: "neutral",
      bar: (s.ai_spend_today_dzd / s.ai_cap_dzd) * 100,
      href: "/admin/audit",
    },
  ];
  const weekly = programs.items
    .filter((p) => p.status !== "archived" && p.status !== "draft" && p.status !== "draft_error")
    .slice(0, 6);

  return (
    <>
      <PageHeader
        area="admin"
        title={t("greeting")}
        subtitle={t("subtitle", {
          date: formatDate(new Date().toISOString(), locale, {
            weekday: "long",
            day: "numeric",
            month: "long",
            year: "numeric",
          }),
        })}
        actions={
          <Button href="/admin/imports/im-47" size="m" arrow>
            {t("import")}
          </Button>
        }
      />
      <div className="flex flex-col gap-6">
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
          {kpis.map((k) => (
            <Link
              key={k.label}
              href={k.href}
              className="glass flex flex-col gap-2.5 rounded-[22px] p-[18px] transition duration-300 hover:shadow-glow-soft"
            >
              <span className="flex items-center gap-2 text-label-s text-ink-500">
                <IconTile name={k.icon} />
                {k.label}
              </span>
              <span className="text-num-l text-ink-900">{k.value}</span>
              {k.bar !== undefined && <Progress value={k.bar} />}
              <Badge tone={k.tone} className="w-fit">
                {k.badge}
              </Badge>
            </Link>
          ))}
        </div>

        <div className="flex flex-col gap-5 xl:flex-row xl:items-start">
          <div className="flex min-w-0 flex-1 flex-col gap-3">
            <div className="flex flex-wrap items-end justify-between gap-3">
              <div>
                <h2 className="text-h3 text-ink-900">{t("weekly.title")}</h2>
                <p className="text-body-s text-ink-500">{t("weekly.sub")}</p>
              </div>
              <Button href="/admin/programmes" variant="secondary" size="m" arrow>
                {t("weekly.catalogue")}
              </Button>
            </div>
            <DataTable
              caption={t("weekly.title")}
              minWidth={720}
              columns={[
                { label: t("weekly.cols.programme") },
                { label: t("weekly.cols.country") },
                { label: t("weekly.cols.deadline") },
                { label: t("weekly.cols.verified") },
                { label: t("weekly.cols.status") },
              ]}
            >
              {weekly.map((p) => (
                <tr key={p.program_id} className="transition hover:bg-brand-50/40">
                  <Td strong>
                    {p.title} — {p.institution}
                  </Td>
                  <Td>{t(`countries.${p.country}` as never)}</Td>
                  <Td>
                    {t("weekly.deadlineValue", {
                      date: formatDate(p.deadline, locale, { day: "numeric", month: "short" }),
                      n: p.deadline_days,
                    })}
                  </Td>
                  <Td>{formatDate(p.verified_at, locale, { day: "numeric", month: "short" })}</Td>
                  <Td>
                    <Badge tone={PROGRAM_STATUS[p.status]}>{t(`status.${p.status}`)}</Badge>
                  </Td>
                </tr>
              ))}
            </DataTable>
          </div>

          <aside className="flex w-full flex-col gap-5 xl:w-[360px]">
            <Link
              href="/admin/costs"
              className="flex flex-col gap-2.5 rounded-[24px] bg-brand-gradient p-[22px] text-white shadow-glow transition hover:brightness-105"
            >
              <p className="eyebrow opacity-80">{t("fx.label")}</p>
              <p className="flex items-baseline gap-2">
                <span className="text-display-l">{formatNumber(costs.fx.rate_dzd, locale, 2)}</span>
                <span className="text-label-m">DZD</span>
              </p>
              <p className="text-body-s opacity-85">
                {t("fx.source", {
                  time: formatDate(costs.fx.fetched_at, locale, { hour: "2-digit", minute: "2-digit" }),
                })}
              </p>
              <span className="glass-on-color inline-flex w-fit items-center gap-1.5 rounded-full px-3.5 py-2 text-label-s">
                <Icon name="pen" size={14} />
                {t("fx.override")}
              </span>
            </Link>
            <Card className="flex flex-col gap-2.5">
              <div className="flex items-center justify-between">
                <h2 className="text-h3 text-ink-900">{t("readiness.title")}</h2>
                <Badge tone={ready === setup.items.length ? "success" : "warning"}>
                  {t("readiness.count", { n: ready, total: setup.items.length })}
                </Badge>
              </div>
              {setup.items.map((i) => (
                <p
                  key={i.key}
                  className={
                    i.ready
                      ? "flex items-center gap-2.5 text-body-s text-ink-700"
                      : "flex items-center gap-2.5 text-body-s text-warning"
                  }
                >
                  <span
                    className={
                      i.ready
                        ? "rounded-full bg-success-bg p-[3px] text-success"
                        : "rounded-full bg-warning-bg p-[3px] text-warning"
                    }
                  >
                    <Icon name={i.ready ? "check" : "alert"} size={12} />
                  </span>
                  {i.label}
                </p>
              ))}
            </Card>
            <Card className="flex flex-col gap-2.5">
              <div className="flex items-center justify-between">
                <h2 className="text-h3 text-ink-900">{t("jobs.title")}</h2>
                <Link href="/admin/audit" className="text-label-s text-brand-600">
                  {t("jobs.all")}
                </Link>
              </div>
              {jobs.items.slice(0, 3).map((j) => (
                <div key={j.id} className="flex items-center gap-2.5">
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-label-s text-ink-900">{j.label}</p>
                    <p className="truncate text-caption text-ink-500">{j.detail}</p>
                  </div>
                  <Badge tone={JOB_TONE[j.status]}>{t(`jobs.status.${j.status}` as never)}</Badge>
                </div>
              ))}
            </Card>
          </aside>
        </div>
      </div>
    </>
  );
}
