import type { Locale } from "@/i18n/routing";
import { getLocale, getTranslations, setRequestLocale } from "next-intl/server";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/shared/button";
import { Icon } from "@/components/shared/icon";
import { Badge, Card, Progress, ScoreRing } from "@/components/shared/primitives";
import { api } from "@/lib/api";
import { formatDate, formatNumber } from "@/lib/format";
import { CostSummary } from "./cost-summary";

/** S5 — programme detail and first-year cost in DZD (US-08, rule R3, GET /programs/{id}/cost). */
export default async function ProgrammeCostPage({ params }: { params: Promise<{ locale: string; id: string }> }) {
  const { id, locale: routeLocale } = await params;
  setRequestLocale(routeLocale as Locale);
  const [t, locale, c] = await Promise.all([
    getTranslations("cost"),
    getLocale(),
    api.programCost(id),
  ]);
  return (
    <>
      <PageHeader
        title={c.title}
        subtitle={t("subtitle", {
          institution: c.institution,
          city: c.city,
          deadline: formatDate(c.deadline, locale),
          verified: formatDate(c.verified_at, locale, { day: "numeric", month: "short" }),
        })}
        actions={
          <Button href="/programmes" variant="glass" size="m">
            {t("back")}
          </Button>
        }
      />
      <div className="flex flex-col gap-6 xl:flex-row xl:items-start">
        <div className="flex min-w-0 flex-1 flex-col gap-5">
          <CostSummary totals={c.scenario_totals} budget={c.budget_dzd} status={c.affordability.status} />
          <Card className="px-[22px] py-2">
            <table className="w-full text-start">
              <caption className="sr-only">{t("breakdown")}</caption>
              <thead>
                <tr className="border-b border-surface-line text-caption uppercase text-ink-400">
                  <th className="py-2.5 text-start font-medium">{t("cols.item")}</th>
                  <th className="hidden py-2.5 text-end font-medium md:table-cell">{t("cols.source")}</th>
                  <th className="py-2.5 text-end font-medium">EUR</th>
                  <th className="py-2.5 text-end font-medium">DZD</th>
                </tr>
              </thead>
              <tbody>
                {c.items.map((it) => (
                  <tr key={it.category} className="border-b border-surface-line last:border-0">
                    <td className="py-3">
                      <span className="flex flex-wrap items-center gap-2 text-label-s text-ink-900">
                        {it.label}
                        {it.origin === "ai" && <Badge tone="brand">{t("aiEstimate")}</Badge>}
                      </span>
                      <span className="block text-caption text-ink-400 md:hidden">{it.source_label}</span>
                    </td>
                    <td className="hidden py-3 text-end text-body-s text-ink-500 md:table-cell">
                      {it.source_label}
                    </td>
                    <td className="py-3 text-end text-body-s text-ink-500">
                      {formatNumber(it.amount_eur, locale)} €
                    </td>
                    <td className="py-3 text-end text-label-s text-ink-900">
                      {formatNumber(it.amount_dzd, locale)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        </div>

        <aside className="flex w-full flex-col gap-5 xl:w-[360px]">
          <Card className="flex flex-col gap-3.5">
            <div className="flex items-center gap-3.5">
              <ScoreRing value={c.match.score} size={64} tone="success" />
              <div className="flex flex-col gap-1">
                <p className="text-label-m text-ink-900">{t("fit", { n: c.match.score })}</p>
                <Badge tone="success" className="w-fit">
                  {t(`chance.${c.match.chance}`)}
                </Badge>
              </div>
            </div>
            {c.match.components.map((m) => (
              <div key={m.key} className="flex flex-col gap-1.5">
                <div className="flex justify-between text-label-s">
                  <span className="text-ink-700">{t(`components.${m.key}` as never)}</span>
                  <span className="text-ink-900">{m.value}%</span>
                </div>
                <Progress value={m.value} tone={m.value < 70 ? "warning" : "brand"} />
              </div>
            ))}
          </Card>
          <Card className="flex flex-col gap-2">
            <p className="flex items-center gap-2 text-label-m text-ink-900">
              <Icon name="refresh" size={16} className="text-brand-600" />1 EUR ={" "}
              {formatNumber(c.fx.rate_dzd, locale, 1)} DZD
            </p>
            <p className="text-body-s text-ink-500">
              {t("fx", { time: formatDate(c.fx.fetched_at, locale, { hour: "2-digit", minute: "2-digit" }) })}
            </p>
          </Card>
          <Card className="flex flex-col gap-2">
            <p className="flex items-center gap-2 text-label-m text-ink-900">
              <Icon name="shield" size={16} />
              {t("proofTitle")}
            </p>
            <p className="text-body-s text-ink-500">
              {t("proofText", { amount: c.proof_of_funds.amount_eur_month, source: c.proof_of_funds.source })}
            </p>
          </Card>
          <Button href="/dashboard" arrow block>
            {t("follow")}
          </Button>
          <Button href="/file" variant="secondary" arrow block>
            {t("startFile")}
          </Button>
          <Button href="/compare" variant="ghost" size="m" block>
            {t("compare")}
          </Button>
        </aside>
      </div>
    </>
  );
}
