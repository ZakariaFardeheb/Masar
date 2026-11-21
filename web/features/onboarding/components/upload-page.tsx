import { getTranslations } from "next-intl/server";
import { WizardCard } from "./wizard-card";
import { Dropzone } from "./dropzone";

/** S2 — CV or transcript upload + extraction progress (US-02, US-03, SD-1 part B). */
export default async function UploadPage() {
  const t = await getTranslations("onboarding.upload");
  return (
    <WizardCard
      step={2}
      title={t("title")}
      subtitle={t("subtitle")}
      back="/onboarding/about"
      next="/onboarding/upload"
      hideContinue
    >
      <Dropzone />
    </WizardCard>
  );
}
