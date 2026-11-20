import { getLocale, getTranslations } from "next-intl/server";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/shared/button";
import { Icon, type IconName } from "@/components/shared/icon";
import { Badge, Card, ScoreRing, type Tone } from "@/components/shared/primitives";
import {
  DocPreviewDialog,
  TranslationInfoDialog,
  UploadDocumentDialog,
} from "./document-dialogs";
import { api } from "@/lib/api";
import type { DocStatus } from "@/lib/api-types";
import { formatDate } from "@/lib/format";

const STATUS: Record<DocStatus, { tone: Tone; icon: IconName }> = {
  issue: { tone: "danger", icon: "alert" },
  accepted: { tone: "success", icon: "check" },
  reviewed: { tone: "brand", icon: "pen" },
  missing: { tone: "neutral", icon: "upload" },
  reminder: { tone: "warning", icon: "info" },
  checking: { tone: "brand", icon: "refresh" },
};
const TILE: Record<Tone, string> = {
  danger: "bg-danger-bg text-danger",
  success: "bg-success-bg text-success",
  brand: "bg-brand-50 text-brand-600",
  neutral: "bg-surface-bg text-ink-500",
  warning: "bg-warning-bg text-warning",
};

/** S6 — application file: checklist, document checks, vault (US-10, GET /checklist, SD-3). */
export default async function FilePage() {
  const [t, locale, c] = await Promise.all([getTranslations("file"), getLocale(), api.checklist("p-01")]);
  const mismatch = c.items.flatMap((i) => i.issues).find((i) => i.code === "NAME_MISMATCH");

  return (
    <>
      <PageHeader
        title={t("title")}
        subtitle={t("subtitle", {
          program: c.program,
          deadline: formatDate(c.deadline, locale),
          days: c.days_left,
        })}
        actions={
          <Button href="/programmes" variant="glass" size="m">
            {t("changeProgramme")}
          </Button>
        }
      />
      <div className="flex flex-col gap-6 xl:flex-row xl:items-start">
        <div className="flex min-w-0 flex-1 flex-col gap-5">
          {mismatch && (
            <section
              role="alert"
              className="flex flex-col gap-4 rounded-[22px] border border-danger/30 bg-danger-bg px-5 py-[18px] sm:flex-row sm:items-center"
            >
              <span className="w-fit rounded-[14px] bg-white p-2.5 text-danger">
                <Icon name="alert" size={22} />
              </span>
              <div className="flex-1">
                <p className="text-label-m text-danger">{t("mismatchTitle")}</p>
                <p className="text-body-s text-ink-900">
                  {mismatch.message} {mismatch.fix}
                </p>
              </div>
              <UploadDocumentDialog label={t("uploadCorrected")} />
            </section>
          )}
          <Card className="px-[22px] py-2">
            <div className="flex items-center justify-between gap-3 py-3">
              <h2 className="text-h3 text-ink-900">{t("checklistTitle", { procedure: c.procedure })}</h2>
              <Badge>{t("accepted", { n: c.accepted, total: c.total })}</Badge>
            </div>
            <ul>
              {c.items.map((it) => {
                const s = STATUS[it.status];
                return (
                  <li
                    key={it.doc_type}
                    className="flex flex-wrap items-center gap-3.5 border-t border-surface-line py-[13px] sm:flex-nowrap"
                  >
                    <span className={`rounded-xl p-2 ${TILE[s.tone]}`}>
                      <Icon name={s.icon} size={18} />
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block text-label-s text-ink-900">{it.label}</span>
                      <span className="block text-body-s text-ink-500">{it.detail}</span>
                    </span>
                    <Badge tone={s.tone}>{t(`status.${it.status}`)}</Badge>
                    {it.status === "issue" || it.status === "missing" ? (
                      <UploadDocumentDialog
                        label={it.status === "issue" ? t("replace") : t("upload")}
                        variant="secondary"
                      />
                    ) : it.status === "reviewed" ? (
                      <Button href="/file/letter" variant="ghost" size="m">
                        {t("openReview")}
                      </Button>
                    ) : it.status === "reminder" ? (
                      <TranslationInfoDialog label={t("learnMore")} />
                    ) : (
                      <DocPreviewDialog
                        label={t("view")}
                        fields={[
                          [t("preview.name"), "BELKACEM Amine"],
                          [t("preview.birth"), "14/03/2007"],
                          [t("preview.bac"), "2025 · Mathématiques"],
                        ]}
                      />
                    )}
                  </li>
                );
              })}
            </ul>
          </Card>
        </div>

        <aside className="flex w-full flex-col gap-5 xl:w-[340px]">
          <Card className="flex flex-col items-center gap-3.5 rounded-[24px] p-[22px] text-center">
            <ScoreRing value={c.readiness} size={120} label={`${c.readiness}%`} />
            <p className="text-label-m text-ink-900">{t("readiness")}</p>
            <p className="text-body-s text-ink-500">{t("readinessHint")}</p>
          </Card>
          <Card className="flex flex-col gap-2.5">
            <p className="flex items-center gap-2 text-label-m text-ink-900">
              <Icon name="lock" size={16} />
              {t("vault")}
            </p>
            {c.vault.map((f) => (
              <p key={f.name} className="flex items-center gap-2 text-body-s text-ink-700">
                <Icon name="file" size={16} className="text-ink-400" />
                <span className="flex-1 truncate" dir="ltr">
                  {f.name}
                </span>
                <span className="text-caption text-ink-400">{t("private")}</span>
              </p>
            ))}
            <p className="text-caption text-ink-500">{t("vaultNote")}</p>
          </Card>
          <Button href="/file/letter" arrow block>
            {t("reviewLetter")}
          </Button>
        </aside>
      </div>
    </>
  );
}
