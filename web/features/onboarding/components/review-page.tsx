import clsx from "clsx";
import { getLocale, getTranslations } from "next-intl/server";
import { Icon } from "@/components/shared/icon";
import { Badge, Progress, type Tone } from "@/components/shared/primitives";
import { api } from "@/lib/api";
import type { FieldStatus } from "@/lib/api-types";
import { WizardCard } from "./wizard-card";
import { redirect } from "@/i18n/routing";

const TONE: Record<FieldStatus, Tone> = {
  extracted: "success",
  confirmed: "success",
  to_confirm: "warning",
  missing: "danger",
};

/** S3 — review extracted fields with status and source excerpt (US-02 AC2, US-04). */
export default async function ReviewPage({ searchParams }: { searchParams: Promise<{ upload?: string }> }) {
  const { upload } = await searchParams;
  if (!upload) return redirect({ href: "/onboarding/upload", locale: await getLocale() });
  const [t, cv] = await Promise.all([getTranslations("onboarding.review"), api.cvUpload(upload)]);
  // Rule R1: completeness = confirmed required fields ÷ 10 required fields.
  const confirmed = Math.round(cv.completeness / 10);
  return (
    <WizardCard
      step={3}
      title={t("title")}
      subtitle={t("subtitle")}
      back="/onboarding/upload"
      next="/onboarding/questions"
      nextLabel={t("cta", { n: cv.missing.length })}
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:gap-5">
        <div>
          <p className="text-label-s text-ink-500">{t("completeness")}</p>
          <p className="text-num-l text-ink-900">{cv.completeness}%</p>
        </div>
        <Progress value={cv.completeness} className="flex-1" label={t("completeness")} />
        <Badge tone="brand">{t("confirmed", { n: confirmed, total: 10 })}</Badge>
      </div>
      <ul className="grid gap-3.5 sm:grid-cols-2">
        {cv.fields.map((f) => (
          <li
            key={f.field}
            className={clsx(
              "flex flex-col gap-2 rounded-[18px] border bg-white/70 px-4 py-3.5",
              f.status === "missing" ? "border-danger/35" : "border-surface-line",
            )}
          >
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="text-body-s text-ink-500">{t(`fields.${f.field}` as never)}</p>
                <p className={clsx("text-label-m", f.value === null ? "text-ink-400" : "text-ink-900")}>
                  {f.value ?? "—"}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <Badge tone={TONE[f.status]}>{t(`status.${f.status}` as never)}</Badge>
                <button
                  type="button"
                  aria-label={t("edit")}
                  className="rounded-lg p-1 text-ink-400 transition hover:bg-brand-50 hover:text-brand-600"
                >
                  <Icon name="pen" size={16} />
                </button>
              </div>
            </div>
            {f.excerpt && f.status === "to_confirm" && (
              <p className="flex items-center gap-1.5 rounded-lg bg-brand-50 px-2 py-1.5 text-caption text-ink-700">
                <Icon name="sparkle" size={14} className="text-brand-600" />
                {t("fromCv")} « {f.excerpt} »
              </p>
            )}
          </li>
        ))}
      </ul>
    </WizardCard>
  );
}
