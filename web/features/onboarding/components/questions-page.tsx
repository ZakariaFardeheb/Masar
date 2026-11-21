import { getTranslations } from "next-intl/server";
import { Icon } from "@/components/shared/icon";
import { api } from "@/lib/api";
import { WizardCard } from "./wizard-card";
import { confirmProfile, saveQuestionAnswer } from "../actions";
import { QuestionAnswer } from "./question-answer";

/** S4 — budget and remaining profile preferences (US-04, GET /profile/questions). */
export default async function QuestionsPage({
  searchParams,
}: {
  searchParams?: Promise<{ from?: string; manual?: string }>;
}) {
  const params = await (searchParams ?? Promise.resolve({ from: undefined, manual: undefined }));
  if (params.from === "cv" || params.manual === "true") {
    const t = await getTranslations("onboarding.questions");
    return (
      <WizardCard
        step={4}
        title={t("title")}
        subtitle={t("subtitle")}
        back="/onboarding/upload"
        next="/onboarding/questions"
        nextLabel={t("cta")}
        action={saveQuestionAnswer}
      >
        <input type="hidden" name="field" value="budget_dzd" />
        <QuestionAnswer field="budget_dzd" type="number" options={[]} />
      </WizardCard>
    );
  }
  const [t, q] = await Promise.all([getTranslations("onboarding.questions"), api.nextQuestion()]);
  if (!q.field) {
    return (
      <WizardCard
        step={4}
        title={t("title")}
        subtitle={t("subtitle")}
        back="/onboarding/review"
        next="/dashboard"
        nextLabel={t("cta")}
        action={confirmProfile}
      >
        <p className="text-body-m text-ink-700">{t("cta")}</p>
      </WizardCard>
    );
  }
  const questionOptions = (q.options ?? []) as unknown as Array<string | { field: string; levels: string[] }>;
  return (
    <WizardCard
      step={4}
      title={t("title")}
      subtitle={t("subtitle")}
      back="/onboarding/review"
      next="/onboarding/questions"
      nextLabel={t("cta")}
      action={saveQuestionAnswer}
    >
      <p className="flex items-center gap-2 text-label-s text-brand-600">
        <Icon name="sparkle" size={16} />
        {t("progress", { n: q.index, total: q.index + q.remaining - 1 })}
      </p>
      <p className="text-body-m text-ink-700">{q.question}</p>
      <input type="hidden" name="field" value={q.field} />
      <QuestionAnswer field={q.field} type={q.type ?? "text"} options={questionOptions} />
    </WizardCard>
  );
}
