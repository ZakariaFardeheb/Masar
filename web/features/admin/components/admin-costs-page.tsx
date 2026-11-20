import { getLocale, getTranslations } from "next-intl/server";
import { DataTable, Td } from "./data-table";
import { COST_ORIGIN } from "./status";
import { CostEditDialog, SavedDialog, TrustedSourcesDialog } from "./admin-dialogs";
import { PageHeader } from "@/components/layout/page-header";
import { Icon } from "@/components/shared/icon";
import { Badge, Card, type Tone } from "@/components/shared/primitives";
import { api } from "@/lib/api";
import { formatDate, formatNumber } from "@/lib/format";

/** AD4 — city costs (AI research) and exchange rate (UC-A4, UC-A5, US-21, US-22, rule R4). */
export default async function AdminCostsPage() {
  const [t, locale, c] = await Promise.all([getTranslations("admin.costs"), getLocale(), api.admin.costs()]);
  const max = Math.max(...c.fx.history);
  const min = Math.min(...c.fx.history);
  const kpis: { n: number; key: "cities" | "queued" | "thin" | "jumps"; tone: Tone }[] = [
    { n: c.kpis.cities, key: "cities", tone: "success" },
    { n: c.kpis.queued, key: "queued", tone: "brand" },
    { n: c.kpis.thin, key: "thin", tone: "warning" },
    { n: c.kpis.jumps, key: "jumps", tone: "danger" },
  ];

  return (
    <>
      <PageHeader
        area="admin"
        title={t("title")}
        subtitle={t("subtitle")}
        actions={
          <>
            <TrustedSourcesDialog sources={c.trusted_sources} label={t("sources")} />
            <SavedDialog label={t("refreshAll")} variant="primary" />
          </>
        }
      />
      <div className="flex flex-col gap-5">
        <div className="flex flex-col gap-5 xl:flex-row xl:items-start">
          <section className="flex w-full flex-col gap-3 rounded-[24px] bg-brand-gradient p-[22px] text-white shadow-glow xl:w-[420px]">
            <p className="eyebrow opacity-80">{t("fx.label")}</p>
            <p className="flex items-baseline gap-2">
              <span className="text-display-l">{formatNumber(c.fx.rate_dzd, locale, 2)}</span>
              <span className="text-label-m">DZD</span>
            </p>
            <div className="flex h-12 items-end gap-2" aria-label={t("fx.history")}>
              {c.fx.history.map((v, i) => (
                <span
                  key={i}
                  className="flex-1 rounded-md bg-white transition-all duration-700 ease-smooth"
                  style={{
                    height: `${30 + ((v - min) / (max - min || 1)) * 70}%`,
                    opacity: 0.45 + ((v - min) / (max - min || 1)) * 0.5,
                  }}
                />
              ))}
            </div>
            <p className="text-body-s opacity-85">
              {t("fx.source", {
                time: formatDate(c.fx.fetched_at, locale, { hour: "2-digit", minute: "2-digit" }),
              })}
            </p>
            <SavedDialog
              label={
                <span className="inline-flex items-center gap-2">
                  <Icon name="pen" size={16} />
                  {t("fx.override")}
                </span>
              }
              variant="white"
            />
          </section>
          <div className="flex min-w-0 flex-1 flex-col gap-3.5">
            <div className="grid grid-cols-2 gap-3.5 lg:grid-cols-4">
              {kpis.map((k) => (
                <Card key={k.key} className="flex flex-col gap-1.5 rounded-[20px] p-4">
                  <span className="text-num-l text-ink-900">{k.n}</span>
                  <Badge tone={k.tone} className="w-fit">
                    {t(`kpi.${k.key}`)}
                  </Badge>
                </Card>
              ))}
            </div>
            {c.thin_alert && (
              <section
                role="alert"
                className="flex flex-col gap-3 rounded-[20px] border border-warning/30 bg-warning-bg px-[18px] py-3.5 sm:flex-row sm:items-center"
              >
                <Icon name="alert" size={20} className="text-warning" />
                <div className="flex-1">
                  <p className="text-label-s text-ink-900">
                    {t("thin.title", { city: c.thin_alert.city, n: c.thin_alert.offers })}
                  </p>
                  <p className="text-body-s text-ink-500">{t("thin.text")}</p>
                </div>
                <CostEditDialog city={c.thin_alert.city} label={t("thin.cta")} variant="secondary" />
              </section>
            )}
          </div>
        </div>

        <DataTable
          caption={t("title")}
          columns={[
            { label: t("cols.city") },
            { label: t("cols.housing") },
            { label: t("cols.range") },
            { label: t("cols.sources") },
            { label: t("cols.insurance") },
            { label: t("cols.origin") },
            { label: t("cols.refreshed") },
            { label: "" },
          ]}
        >
          {c.cities.map((city) => (
            <tr key={city.id} className="transition hover:bg-brand-50/40">
              <Td strong>
                {city.city} · {city.country}
              </Td>
              <Td>{city.housing_eur ? `${city.housing_eur} €` : "—"}</Td>
              <Td>{city.range_eur ? `${city.range_eur[0]}–${city.range_eur[1]} €` : "—"}</Td>
              <Td>{city.sample_size ?? "—"}</Td>
              <Td>{city.insurance_eur ? `${formatNumber(city.insurance_eur, locale)} €` : "—"}</Td>
              <Td>
                <Badge tone={COST_ORIGIN[city.origin]}>{t(`origin.${city.origin}`)}</Badge>
              </Td>
              <Td>
                {city.refreshed_at
                  ? formatDate(city.refreshed_at, locale, { day: "numeric", month: "short" })
                  : "—"}
              </Td>
              <Td className="text-end">
                <CostEditDialog city={city.city} label={t("edit")} />
              </Td>
            </tr>
          ))}
        </DataTable>
      </div>
    </>
  );
}
