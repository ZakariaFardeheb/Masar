import { getLocale, getTranslations } from "next-intl/server";
import { PageHeader } from "@/components/layout/page-header";
import { ChipGroup } from "@/components/shared/form";
import { Card } from "@/components/shared/primitives";
import { api } from "@/lib/api";
import { formatDate, formatMillions } from "@/lib/format";
import { CompareTray, FilterPanel, ProgrammeCard } from "./programme-ui";

/** S4 — ranked programmes with chance band, "Why?" and filters (US-06, US-07, GET /matches). */
export default async function ProgrammesPage() {
  const [t, locale, m] = await Promise.all([
    getTranslations("programmes"),
    getLocale(),
    api.matches({ sort: "score" }),
  ]);
  return (
    <>
      <PageHeader title={t("title")} subtitle={t("subtitle", { n: m.total })} />
      <div className="flex flex-col gap-6 lg:flex-row lg:items-start">
        <FilterPanel />
        <div className="flex min-w-0 flex-1 flex-col gap-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <ChipGroup
              name={t("country")}
              defaultValue="all"
              options={[
                { value: "all", label: t("all") },
                { value: "FR", label: t("countries.FR") },
                { value: "DE", label: t("countries.DE") },
                { value: "BE", label: t("countries.BE") },
              ]}
            />
            <Card className="rounded-xl px-3 py-2 text-label-s text-ink-700">{t("sortScore")}</Card>
          </div>
          {m.locked_count > 0 && (
            <Card className="text-body-s text-ink-700">{t("locked", { n: m.locked_count })}</Card>
          )}
          <div className="grid gap-4 2xl:grid-cols-2">
            {m.items.map((p, i) => (
              <ProgrammeCard
                key={p.program_id}
                p={p}
                cost={`${formatMillions(p.cost_year_dzd, locale)} M DZD`}
                deadline={formatDate(p.deadline, locale, { day: "numeric", month: "short" })}
                expanded={i === 0}
                selected={i < 2}
              />
            ))}
          </div>
        </div>
      </div>
      <CompareTray />
    </>
  );
}
