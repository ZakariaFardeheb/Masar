import { getLocale, getTranslations } from "next-intl/server";
import { DataTable, Td } from "./data-table";
import { JOB_TONE } from "./status";
import { SavedDialog } from "./admin-dialogs";
import { PageHeader } from "@/components/layout/page-header";
import { Badge, Card, Progress } from "@/components/shared/primitives";
import { api } from "@/lib/api";
import { formatDate, formatNumber } from "@/lib/format";

/** AD8 — AI spend, jobs and audit log (UC-A10, A-52 to A-54, NF-08/NF-09). */
export default async function AdminAuditPage() {
  const [t, locale, s, jobs, audit] = await Promise.all([
    getTranslations("admin.audit"),
    getLocale(),
    api.admin.stats(),
    api.admin.jobs(),
    api.admin.audit(),
  ]);
  return (
    <>
      <PageHeader
        area="admin"
        title={t("title")}
        subtitle={t("subtitle")}
        actions={<SavedDialog label={t("runDaily")} variant="primary" />}
      />
      <div className="flex flex-col gap-6">
        <div className="flex flex-col gap-5 xl:flex-row xl:items-start">
          <section className="flex w-full flex-col gap-2.5 rounded-[24px] bg-brand-gradient p-[22px] text-white shadow-glow xl:w-[380px]">
            <p className="eyebrow opacity-80">{t("ai.label")}</p>
            <p className="flex items-baseline gap-2">
              <span className="text-display-l">{formatNumber(s.ai_spend_today_dzd, locale)}</span>
              <span className="text-label-m">{t("ai.cap", { cap: formatNumber(s.ai_cap_dzd, locale) })}</span>
            </p>
            <Progress value={(s.ai_spend_today_dzd / s.ai_cap_dzd) * 100} tone="white" />
            <p className="text-body-s opacity-85">
              {t("ai.detail", {
                calls: s.ai_calls_today,
                cache: s.cache_hit_pct,
                left: formatNumber(s.ai_credit_left_dzd, locale),
              })}
            </p>
          </section>
          <Card className="flex min-w-0 flex-1 flex-col px-5 py-3">
            <h2 className="pb-2 text-h3 text-ink-900">{t("jobs")}</h2>
            {jobs.items.map((j) => (
              <div key={j.id} className="flex items-center gap-3 border-t border-surface-line py-[11px]">
                <div className="min-w-0 flex-1">
                  <p className="text-label-s text-ink-900">{j.label}</p>
                  <p className="text-caption text-ink-500">{j.detail}</p>
                </div>
                <Badge tone={JOB_TONE[j.status]}>{t(`status.${j.status}` as never)}</Badge>
              </div>
            ))}
          </Card>
        </div>
        <section className="flex flex-col gap-3">
          <h2 className="text-h3 text-ink-900">{t("log")}</h2>
          <DataTable
            caption={t("log")}
            minWidth={720}
            columns={[
              { label: t("cols.when") },
              { label: t("cols.who") },
              { label: t("cols.action") },
              { label: t("cols.target") },
            ]}
          >
            {audit.items.map((a) => (
              <tr key={a.at} className="transition hover:bg-brand-50/40">
                <Td strong>
                  {formatDate(a.at, locale, {
                    day: "numeric",
                    month: "short",
                    hour: "2-digit",
                    minute: "2-digit",
                  })}
                </Td>
                <Td>{a.who}</Td>
                <Td>{a.action}</Td>
                <Td>{a.target}</Td>
              </tr>
            ))}
          </DataTable>
        </section>
      </div>
    </>
  );
}
