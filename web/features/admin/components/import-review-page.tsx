import type { Locale } from "@/i18n/routing";
import clsx from "clsx";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { Link } from "@/i18n/routing";
import { DataTable, Td } from "./data-table";
import { SavedDialog } from "./admin-dialogs";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/shared/button";
import { Icon } from "@/components/shared/icon";
import { Badge, Card, CheckMark } from "@/components/shared/primitives";
import { api } from "@/lib/api";
import type { ImportRow } from "@/lib/api-types";

const ACTION_TONE: Record<ImportRow["action"], "brand" | "success" | "neutral"> = {
  new: "brand",
  update: "success",
  skip: "neutral",
};

/** AD2 — weekly offers import: review grid → publish selected rows (UC-A2, US-18, SD-6). */
export default async function ImportReviewPage({ params }: { params: Promise<{ locale: string; id: string }> }) {
  const { id, locale: routeLocale } = await params;
  setRequestLocale(routeLocale as Locale);
  const [t, imp] = await Promise.all([getTranslations("admin.import"), api.admin.importDetail(id)]);
  const selected = imp.rows.filter((r) => r.selected).length;
  const steps = ["upload", "extract", "review", "publish"] as const;

  return (
    <>
      <nav aria-label={t("breadcrumb")} className="mb-2 flex items-center gap-1.5 text-label-s text-ink-500">
        <Link href="/admin" className="hover:text-ink-900">
          {t("crumb")}
        </Link>
        <Icon name="chevron-right" size={14} />
        <span className="text-ink-900">{imp.file_name}</span>
      </nav>
      <PageHeader
        area="admin"
        title={t("title")}
        subtitle={t("subtitle")}
        actions={<SavedDialog label={t("rerun")} variant="glass" />}
      />

      <div className="flex flex-col gap-5">
        <Card className="flex items-center gap-3 overflow-x-auto rounded-[20px] px-5 py-3.5">
          {steps.map((s, i) => {
            const done = i < 2;
            const active = i === 2;
            return (
              <div key={s} className="flex flex-1 items-center gap-3">
                <span
                  className={clsx(
                    "flex size-7 shrink-0 items-center justify-center rounded-full text-label-s",
                    done && "bg-success text-white",
                    active && "bg-brand-600 text-white shadow-glow",
                    !done && !active && "border border-ink-200 bg-surface-bg text-ink-400",
                  )}
                >
                  {done ? <Icon name="check" size={14} /> : i + 1}
                </span>
                <span
                  className={clsx(
                    "whitespace-nowrap text-label-s",
                    !done && !active ? "text-ink-400" : "text-ink-900",
                  )}
                >
                  {t(`steps.${s}`)}
                </span>
                {i < steps.length - 1 && (
                  <span
                    className={clsx("h-0.5 min-w-6 flex-1 rounded", done ? "bg-success" : "bg-ink-200")}
                  />
                )}
              </div>
            );
          })}
        </Card>

        <div className="flex flex-wrap gap-2.5">
          <Badge tone="neutral">{t("summary.rows", { n: imp.rows_found })}</Badge>
          <Badge tone="brand">{t("summary.new", { n: imp.summary.new })}</Badge>
          <Badge tone="success">{t("summary.update", { n: imp.summary.update })}</Badge>
          <Badge tone="danger">{t("summary.errors", { n: imp.summary.errors })}</Badge>
          <Badge tone="neutral">
            {t("summary.accuracy", { type: imp.file_type.toUpperCase(), n: imp.summary.field_accuracy_pct })}
          </Badge>
        </div>

        <DataTable
          caption={t("title")}
          minWidth={1080}
          columns={[
            { label: "", className: "w-10" },
            { label: t("cols.action") },
            { label: t("cols.institution") },
            { label: t("cols.programme") },
            { label: t("cols.level") },
            { label: t("cols.lang") },
            { label: t("cols.minAvg") },
            { label: t("cols.tuition") },
            { label: t("cols.deadline") },
            { label: t("cols.source") },
            { label: t("cols.validation") },
          ]}
        >
          {imp.rows.map((r) => {
            const err = r.errors.length > 0;
            return (
              <tr key={r.row_id} className={err ? "bg-danger-bg/50" : "transition hover:bg-brand-50/40"}>
                <Td>
                  <CheckMark checked={r.selected} size={18} />
                </Td>
                <Td>
                  <Badge tone={ACTION_TONE[r.action]}>{t(`actions.${r.action}`)}</Badge>
                </Td>
                <Td>{r.values.institution}</Td>
                <Td strong>{r.values.title}</Td>
                <Td>{r.values.level}</Td>
                <Td>{r.values.language}</Td>
                <Td>
                  <span
                    className={clsx(
                      "inline-block min-w-[64px] rounded-lg px-1.5 py-0.5",
                      r.errors.includes("min_avg") && "border-[1.5px] border-danger bg-white text-danger",
                    )}
                  >
                    {r.values.min_avg ?? "—"}
                  </span>
                </Td>
                <Td>
                  <span
                    className={clsx(
                      "inline-block min-w-[64px] rounded-lg px-1.5 py-0.5",
                      r.edited_fields.includes("tuition_eur") &&
                        "border-[1.5px] border-brand-500 bg-brand-50 shadow-glow-soft",
                    )}
                  >
                    {r.values.tuition_eur}
                  </span>
                </Td>
                <Td>{r.values.deadline}</Td>
                <Td>
                  <a
                    href={r.values.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-brand-600 hover:underline"
                  >
                    {t("row", { n: r.row_index })}
                  </a>
                </Td>
                <Td>
                  <Badge tone={r.validation.tone}>{r.validation.label}</Badge>
                </Td>
              </tr>
            );
          })}
        </DataTable>

        <Card className="sticky bottom-4 flex flex-col gap-4 rounded-[22px] sm:flex-row sm:items-center">
          <span className="w-fit rounded-xl bg-brand-50 p-2.5 text-brand-600">
            <Icon name="sparkle" size={18} />
          </span>
          <div className="flex-1">
            <p className="text-label-m text-ink-900">
              {t("publishBar.title", { n: selected, ready: imp.summary.new + imp.summary.update })}
            </p>
            <p className="text-body-s text-ink-500">
              {t("publishBar.text", { cities: imp.new_cities.join(", ") })}
            </p>
          </div>
          <SavedDialog label={t("publishBar.draft")} />
          <Button href="/admin/programmes" arrow>
            {t("publishBar.publish")}
          </Button>
        </Card>
      </div>
    </>
  );
}
