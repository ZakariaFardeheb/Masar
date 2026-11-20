import { getLocale, getTranslations } from "next-intl/server";
import { DataTable, Td } from "./data-table";
import { SavedDialog } from "./admin-dialogs";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/shared/button";
import { Icon } from "@/components/shared/icon";
import { Card } from "@/components/shared/primitives";
import { api } from "@/lib/api";
import { formatDate, formatNumber } from "@/lib/format";
import { WeightSliders } from "./weight-sliders";

/** AD5 — document checklists and matching configuration (UC-A6, UC-A7, US-23). */
export default async function AdminRulesPage() {
  const [t, locale, r] = await Promise.all([getTranslations("admin.rules"), getLocale(), api.admin.rules()]);
  return (
    <>
      <PageHeader
        area="admin"
        title={t("title")}
        subtitle={t("subtitle")}
        actions={
          <Button href="/admin/audit" variant="glass" size="m">
            {t("log")}
          </Button>
        }
      />
      <div className="flex flex-col gap-6 xl:flex-row xl:items-start">
        <section className="flex min-w-0 flex-1 flex-col gap-3">
          <h2 className="text-h3 text-ink-900">{t("checklists")}</h2>
          <DataTable
            caption={t("checklists")}
            minWidth={640}
            columns={[
              { label: t("cols.country") },
              { label: t("cols.procedure") },
              { label: t("cols.level") },
              { label: t("cols.documents") },
              { label: t("cols.updated") },
              { label: "" },
            ]}
          >
            {r.doc_requirements.map((d) => (
              <tr key={d.id} className="transition hover:bg-brand-50/40">
                <Td strong>{d.country}</Td>
                <Td>{d.procedure}</Td>
                <Td>{d.level}</Td>
                <Td>{t("docs", { n: d.documents })}</Td>
                <Td>{formatDate(d.updated_at, locale, { day: "numeric", month: "short" })}</Td>
                <Td className="text-end">
                  <SavedDialog label={t("edit")} />
                </Td>
              </tr>
            ))}
          </DataTable>
          <SavedDialog label={t("add")} variant="secondary" />
        </section>

        <Card
          as="section"
          id="matching"
          className="flex w-full scroll-mt-6 flex-col gap-[18px] p-[22px] xl:w-[460px]"
        >
          <h2 className="text-h3 text-ink-900">{t("weightsTitle")}</h2>
          <WeightSliders initial={r.config.weights} />
          <div className="grid grid-cols-3 gap-3">
            {(
              [
                ["high", r.config.thresholds.high],
                ["medium", r.config.thresholds.medium],
                ["margin", formatNumber(r.config.agency_margin, locale, 2)],
              ] as const
            ).map(([k, v]) => (
              <div key={k} className="flex flex-col gap-1 rounded-[14px] bg-surface-bg/80 px-3 py-2.5">
                <span className="text-caption text-ink-500">{t(`thresholds.${k}`)}</span>
                <span className="text-num-m text-ink-900">{v}</span>
              </div>
            ))}
          </div>
          <p className="flex items-center gap-2 text-label-s text-success">
            <Icon name="check" size={16} />
            {t("sum")}
          </p>
          <SavedDialog label={t("save")} variant="primary" size="l" />
        </Card>
      </div>
    </>
  );
}
