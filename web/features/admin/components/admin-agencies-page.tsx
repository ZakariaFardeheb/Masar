import { getLocale, getTranslations } from "next-intl/server";
import { DataTable, Td } from "./data-table";
import { SavedDialog } from "./admin-dialogs";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/shared/button";
import { Icon } from "@/components/shared/icon";
import { Badge, Card } from "@/components/shared/primitives";
import { api } from "@/lib/api";
import { formatNumber } from "@/lib/format";

/** AD6 — agencies, trust signals and AI red-flag confirmation (UC-A8, US-24, rules R5/A-44). */
export default async function AdminAgenciesPage() {
  const [t, locale, data] = await Promise.all([
    getTranslations("admin.agencies"),
    getLocale(),
    api.admin.agencies(),
  ]);
  return (
    <>
      <PageHeader
        area="admin"
        title={t("title")}
        subtitle={t("subtitle")}
        actions={
          <>
            <Button href="/admin/audit" variant="glass" size="m">
              {t("scan")}
            </Button>
            <SavedDialog label={t("add")} variant="primary" />
          </>
        }
      />
      <div className="flex flex-col gap-6 xl:flex-row xl:items-start">
        <div className="min-w-0 flex-1">
          <DataTable
            caption={t("title")}
            minWidth={760}
            columns={[
              { label: t("cols.agency") },
              { label: t("cols.wilaya") },
              { label: t("cols.trust") },
              { label: t("cols.signals") },
              { label: t("cols.outcomes") },
              { label: t("cols.price") },
              { label: t("cols.flags") },
              { label: "" },
            ]}
          >
            {data.items.map((a) => (
              <tr key={a.agency_id} className="transition hover:bg-brand-50/40">
                <Td strong>{a.name}</Td>
                <Td>{a.wilaya}</Td>
                <Td>{a.trust_score}</Td>
                <Td>{a.signals_ok} / 7</Td>
                <Td>{a.outcomes}</Td>
                <Td>{formatNumber(a.full_file_dzd, locale)} DZD</Td>
                <Td>
                  <Badge tone={a.flags.tone}>{a.flags.label}</Badge>
                </Td>
                <Td className="text-end">
                  <SavedDialog label={t("edit")} />
                </Td>
              </tr>
            ))}
          </DataTable>
        </div>
        <Card as="aside" className="flex w-full flex-col gap-3.5 p-[22px] xl:w-[380px]">
          <h2 className="flex items-center gap-2 text-h3 text-ink-900">
            <Icon name="sparkle" size={18} className="text-brand-600" />
            {t("flags.title")}
          </h2>
          <p className="text-body-s text-ink-500">{t("flags.text")}</p>
          {data.red_flags.map((f) => (
            <div key={f.id} className="flex flex-col gap-2 rounded-[18px] bg-warning-bg/70 p-3.5">
              <div className="flex items-center justify-between gap-2">
                <span className="text-label-s text-ink-900">{f.agency}</span>
                <Badge tone="warning">{f.reason}</Badge>
              </div>
              <p className="text-body-s italic text-ink-700">{f.quote}</p>
              <div className="flex gap-2">
                <SavedDialog label={t("flags.confirm")} variant="primary" />
                <SavedDialog label={t("flags.dismiss")} variant="glass" />
              </div>
            </div>
          ))}
        </Card>
      </div>
    </>
  );
}
