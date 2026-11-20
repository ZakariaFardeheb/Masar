import { getTranslations } from "next-intl/server";
import { Badge } from "@/components/shared/primitives";
import { CheckRow, Field } from "@/components/shared/form";
import { api } from "@/lib/api";
import { WizardCard } from "./wizard-card";
import { LanguageChoice } from "./language-choice";

/** S2 — basics and consents (US-01 AC2–AC3, POST /me). */
export default async function AboutPage() {
  const [t, me] = await Promise.all([getTranslations("onboarding.about"), api.me()]);
  return (
    <WizardCard
      step={1}
      title={t("title")}
      subtitle={t("subtitle")}
      back="/sign-in/verify"
      next="/onboarding/upload"
    >
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label={t("fullName")} icon="user" defaultValue={me.full_name} autoComplete="name" />
        <Field label={t("dob")} icon="calendar" type="date" defaultValue={me.date_of_birth} />
        <Field label={t("wilaya")} icon="map-pin" defaultValue={`19 · ${me.wilaya}`} />
        <Field label={t("commune")} icon="map-pin" defaultValue={me.commune} />
      </div>
      <LanguageChoice />
      <div className="flex flex-col gap-3 rounded-[18px] bg-brand-50/70 px-[18px] py-4">
        <CheckRow
          defaultChecked
          label={t("consentData")}
          trailing={<Badge tone="brand">{t("required")}</Badge>}
        />
        <CheckRow defaultChecked label={t("consentAi")} />
      </div>
    </WizardCard>
  );
}
