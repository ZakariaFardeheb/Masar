import { getTranslations } from "next-intl/server";
import { Link } from "@/i18n/routing";
import { Icon, type IconName } from "@/components/shared/icon";
import { Progress } from "@/components/shared/primitives";
import { api } from "@/lib/api";
import { WizardCard } from "./wizard-card";
import { Dropzone } from "./dropzone";

/** S2 — CV or transcript upload + extraction progress (US-02, US-03, SD-1 part B). */
export default async function UploadPage() {
  const [t, cv] = await Promise.all([getTranslations("onboarding.upload"), api.cvUpload("a71f-0001")]);
  const alternatives: { icon: IconName; key: "transcript" | "manual" }[] = [
    { icon: "file", key: "transcript" },
    { icon: "pen", key: "manual" },
  ];
  return (
    <WizardCard
      step={2}
      title={t("title")}
      subtitle={t("subtitle")}
      back="/onboarding/about"
      next="/onboarding/review"
    >
      <div className="flex flex-col gap-5 md:flex-row md:items-start">
        <Dropzone />
        <div className="flex w-full flex-col gap-3 md:w-[340px]">
          <div className="glass flex flex-col gap-3 rounded-[22px] p-4">
            <div className="flex items-center gap-3">
              <span className="rounded-xl bg-brand-50 p-[9px] text-brand-600">
                <Icon name="file" size={20} />
              </span>
              <div className="min-w-0 flex-1">
                <p className="truncate text-label-s text-ink-900">{cv.file_name}</p>
                <p className="text-caption text-ink-400">{t("uploaded", { size: cv.size_mb })}</p>
              </div>
            </div>
            <Progress value={cv.progress} label={t("reading")} />
            <p className="flex items-center gap-1.5 text-label-s text-brand-600">
              <Icon name="sparkle" size={16} />
              {t("reading")} {cv.progress}%
            </p>
          </div>
          {alternatives.map((a) => (
            <Link
              key={a.key}
              href="/onboarding/review"
              className="glass-light flex items-center gap-3 rounded-[18px] px-4 py-3.5 transition hover:bg-white/90"
            >
              <Icon name={a.icon} size={20} className="text-ink-700" />
              <span className="flex-1">
                <span className="block text-label-s text-ink-900">{t(`${a.key}.title`)}</span>
                <span className="block text-caption text-ink-500">{t(`${a.key}.text`)}</span>
              </span>
              <Icon name="chevron-right" size={18} className="text-ink-400" />
            </Link>
          ))}
        </div>
      </div>
    </WizardCard>
  );
}
