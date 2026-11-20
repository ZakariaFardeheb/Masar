import { getTranslations } from "next-intl/server";
import { Icon } from "@/components/shared/icon";
import { api } from "@/lib/api";
import { WizardCard } from "./wizard-card";
import { BudgetQuestion } from "./budget-question";

/** S3 — one missing field at a time (US-04, GET /profile/questions). */
export default async function QuestionsPage() {
  const [t, q] = await Promise.all([getTranslations("onboarding.questions"), api.nextQuestion()]);
  return (
    <WizardCard
      step={4}
      title={t("title")}
      subtitle={t("subtitle")}
      back="/onboarding/review"
      next="/programmes"
      nextLabel={t("cta")}
    >
      <p className="flex items-center gap-2 text-label-s text-brand-600">
        <Icon name="sparkle" size={16} />
        {t("progress", { n: q.index, total: q.index + q.remaining - 1 })}
      </p>
      <BudgetQuestion options={q.options ?? []} />
    </WizardCard>
  );
}
