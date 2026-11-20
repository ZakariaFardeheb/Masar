import { getLocale, getTranslations } from "next-intl/server";
import { Link } from "@/i18n/routing";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/shared/button";
import { Icon } from "@/components/shared/icon";
import { Badge, CountryChip, ScoreRing } from "@/components/shared/primitives";
import { api } from "@/lib/api";
import { formatDate, formatMillions, formatNumber } from "@/lib/format";

/** S5 — compare up to 3 programmes side by side (US-07, GET /compare). */
export default async function ComparePage() {
  const [t, locale, data] = await Promise.all([
    getTranslations("compare"),
    getLocale(),
    api.compare(["p-01", "p-02", "p-04"]),
  ]);
  const rows = [
    "score",
    "chance",
    "cost",
    "tuition",
    "required",
    "level",
    "minAvg",
    "deadline",
    "housing",
  ] as const;

  return (
    <>
      <PageHeader
        title={t("title")}
        subtitle={t("subtitle")}
        actions={
          <Button href="/programmes" variant="glass" size="m">
            {t("add")}
          </Button>
        }
      />
      <div className="glass overflow-x-auto rounded-[28px]">
        <table className="w-full min-w-[820px] border-collapse">
          <thead>
            <tr>
              <th className="w-[220px] bg-surface-bg/60 p-5 text-start align-bottom text-caption font-medium uppercase text-ink-400">
                {t("criteria")}
              </th>
              {data.items.map((p) => (
                <th
                  key={p.program_id}
                  className={p.best ? "bg-brand-50/50 p-5 text-start align-top" : "p-5 text-start align-top"}
                >
                  <div className="flex items-start justify-between">
                    <CountryChip code={p.country} size={40} />
                    <Link
                      href="/programmes"
                      aria-label={t("remove")}
                      className="rounded-full bg-white p-1.5 text-ink-400 hover:text-ink-900"
                    >
                      <Icon name="x" size={14} />
                    </Link>
                  </div>
                  <p className="mt-2.5 text-label-m text-ink-900">{p.title}</p>
                  <p className="text-body-s font-normal text-ink-500">
                    {p.institution} · {p.city}
                  </p>
                  {p.best && <Badge className="mt-2">{t("best")}</Badge>}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r} className="border-t border-surface-line">
                <th
                  scope="row"
                  className="h-[54px] bg-surface-bg/60 px-5 text-start text-label-s font-medium text-ink-700"
                >
                  {t(`rows.${r}`)}
                </th>
                {data.items.map((p) => (
                  <td
                    key={p.program_id}
                    className={
                      p.best
                        ? "bg-brand-50/50 px-5 text-body-s text-ink-900"
                        : "px-5 text-body-s text-ink-900"
                    }
                  >
                    {r === "score" && (
                      <ScoreRing value={p.score} size={38} tone={p.score >= 75 ? "success" : "warning"} />
                    )}
                    {r === "chance" && (
                      <Badge tone={p.chance === "high" ? "success" : "warning"}>
                        {t(`chance.${p.chance}`)}
                      </Badge>
                    )}
                    {r === "cost" && (
                      <span className="text-label-m">{formatMillions(p.cost_year_dzd, locale)} M DZD</span>
                    )}
                    {r === "tuition" && `${formatNumber(p.tuition_eur, locale)} €`}
                    {r === "required" && p.required_lang}
                    {r === "level" && (
                      <span className="inline-flex items-center gap-1.5 text-ink-700">
                        <Icon
                          name={p.lang_ok ? "check" : "alert"}
                          size={16}
                          className={p.lang_ok ? "text-success" : "text-warning"}
                        />
                        {p.student_lang} · {p.lang_ok ? t("meets") : t("below")}
                      </span>
                    )}
                    {r === "minAvg" && formatNumber(p.min_avg, locale, 1)}
                    {r === "deadline" && formatDate(p.deadline, locale, { day: "numeric", month: "short" })}
                    {r === "housing" && `${p.housing_month_eur} €`}
                  </td>
                ))}
              </tr>
            ))}
            <tr className="border-t border-surface-line">
              <td className="bg-surface-bg/60" />
              {data.items.map((p) => (
                <td key={p.program_id} className={p.best ? "bg-brand-50/50 p-5" : "p-5"}>
                  <div className="flex flex-col gap-2">
                    <Button href={`/programmes/${p.program_id}`} size="m" arrow block>
                      {t("viewCost")}
                    </Button>
                    <Button href="/dashboard" variant="glass" size="m" block>
                      {t("follow")}
                    </Button>
                  </div>
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>
      <p className="mt-5 flex items-start gap-2 text-body-s text-ink-500">
        <Icon name="info" size={16} className="mt-0.5 text-ink-400" />
        {t("note")}
      </p>
    </>
  );
}
