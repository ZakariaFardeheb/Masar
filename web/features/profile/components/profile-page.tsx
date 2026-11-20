import { getLocale, getTranslations } from "next-intl/server";
import { PageHeader } from "@/components/layout/page-header";
import { DataExportDialog, DeleteAccountDialog } from "./data-dialogs";
import { Button } from "@/components/shared/button";
import { Toggle } from "@/components/shared/form";
import { Icon } from "@/components/shared/icon";
import { Badge, Card } from "@/components/shared/primitives";
import { api } from "@/lib/api";
import { formatDate, formatNumber } from "@/lib/format";
import { currentPlan } from "@/lib/plan";

/** Profile, deadline-email mutes and data rights (S-12, S-13, US-05, US-13 AC2, UC-S13). */
export default async function ProfilePage() {
  const [t, locale, p, me, d, plan] = await Promise.all([
    getTranslations("profile"),
    getLocale(),
    api.profile(),
    api.me(),
    api.dashboard(),
    currentPlan(),
  ]);
  const rows: [string, string][] = [
    [t("fields.fullName"), p.full_name],
    [t("fields.dob"), formatDate(p.date_of_birth, locale)],
    [t("fields.place"), `${p.wilaya} · ${p.commune}`],
    [t("fields.bac"), `${p.bac_year} · ${p.bac_stream} · ${formatNumber(p.bac_avg, locale, 2)} / 20`],
    [t("fields.languages"), t("fields.languagesValue", { fr: p.lang_fr, en: p.lang_en })],
    [t("fields.budget"), t("fields.budgetValue", { amount: formatNumber(p.budget_dzd, locale) })],
    [t("fields.targets"), `${p.target_countries.join(", ")} · ${p.target_level}`],
  ];

  return (
    <>
      <PageHeader title={t("title")} subtitle={t("subtitle")} />
      <div className="flex flex-col gap-6 xl:flex-row xl:items-start">
        <div className="flex min-w-0 flex-1 flex-col gap-5">
          <Card className="px-[22px] py-2">
            <div className="flex flex-wrap items-center justify-between gap-3 py-3">
              <h2 className="text-h3 text-ink-900">{t("profileTitle")}</h2>
              <Button href="/onboarding/upload" variant="glass" size="m">
                {t("recheck")}
              </Button>
            </div>
            <dl>
              {rows.map(([k, v]) => (
                <div key={k} className="flex flex-wrap items-center gap-3 border-t border-surface-line py-3">
                  <dt className="w-44 text-body-s text-ink-500">{k}</dt>
                  <dd className="flex-1 text-label-s text-ink-900">{v}</dd>
                  <Badge tone="success">{t("confirmed")}</Badge>
                  <Icon name="pen" size={16} className="text-ink-400" />
                </div>
              ))}
            </dl>
          </Card>
          <Card className="px-[22px] py-2">
            <h2 className="py-3 text-h3 text-ink-900">{t("emailsTitle")}</h2>
            {d.deadlines.map((dl) => (
              <div
                key={dl.application_id}
                className="flex items-center gap-3 border-t border-surface-line py-3"
              >
                <Icon name="mail" size={16} className="text-ink-400" />
                <span className="flex-1 text-label-s text-ink-900">
                  {dl.institution} · {formatDate(dl.deadline, locale, { day: "numeric", month: "short" })}
                </span>
                <Toggle checked={!dl.muted} label={t("mute", { name: dl.institution })} />
              </div>
            ))}
          </Card>
        </div>

        <aside className="flex w-full flex-col gap-4 xl:w-[340px]">
          <section className="flex flex-col gap-2 rounded-[24px] bg-brand-gradient-soft p-5 text-white shadow-glow">
            <h2 className="text-h3">{t(`plan.${plan}`)}</h2>
            <p className="text-body-s opacity-85">
              {t("planSince", { date: formatDate(me.plan_activated_at ?? "2026-11-12", locale) })}
            </p>
            <Button href="/plans" variant="white" size="m" className="w-fit">
              {t("changePlan")}
            </Button>
          </section>
          <Card className="flex flex-col gap-3">
            <h2 className="flex items-center gap-2 text-h3 text-ink-900">
              <Icon name="shield" size={18} />
              {t("rightsTitle")}
            </h2>
            <p className="text-body-s text-ink-500">{p.cv_deleted ? t("cvDeleted") : t("cvKept")}</p>
            {(["data_processing", "cv_ai"] as const).map((c) => (
              <p key={c} className="flex items-center gap-2 text-label-s text-ink-700">
                <Icon name="check" size={16} className="text-success" />
                <span className="flex-1">{t(`consents.${c}`)}</span>
                <span className="text-caption text-ink-400">{t("granted")}</span>
              </p>
            ))}
            <DataExportDialog email={me.email} />
            <DeleteAccountDialog />
          </Card>
        </aside>
      </div>
    </>
  );
}
