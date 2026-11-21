import { getTranslations } from "next-intl/server";
import { cookies } from "next/headers";
import { redirect } from "@/i18n/routing";
import { getLocale } from "next-intl/server";
import { Badge } from "@/components/shared/primitives";
import { CheckRow, Field } from "@/components/shared/form";
import { api } from "@/lib/api";
import { WizardCard } from "./wizard-card";
import { saveAccount } from "../actions";

/** S2 — basics and consents (US-01 AC2–AC3, POST /me). */
export default async function AboutPage({ searchParams }: { searchParams?: Promise<{ error?: string }> }) {
  const jar = await cookies();
  if (!jar.get("masar_access_token")?.value) {
    redirect({
      href: { pathname: "/sign-in", query: { auth: "required", next: "/onboarding/about" } },
      locale: await getLocale(),
    });
  }
  const [t, me, query] = await Promise.all([
    getTranslations("onboarding.about"),
    api.me().catch(() => ({ full_name: "", date_of_birth: "", wilaya: "", commune: "" })),
    searchParams ?? Promise.resolve({ error: undefined as string | undefined }),
  ]);
  return (
    <WizardCard
      step={1}
      title={t("title")}
      subtitle={t("subtitle")}
      back="/sign-in"
      next="/onboarding/upload"
      action={saveAccount}
    >
      {query.error === "api_unavailable" && (
        <p role="alert" className="rounded-xl border border-danger/30 bg-danger-bg px-4 py-3 text-body-s text-danger">
          {t("apiUnavailable")}
        </p>
      )}
      {query.error === "database_unavailable" && (
        <p role="alert" className="rounded-xl border border-danger/30 bg-danger-bg px-4 py-3 text-body-s text-danger">
          {t("databaseUnavailable")}
        </p>
      )}
      {query.error === "invalid_profile" && (
        <p role="alert" className="rounded-xl border border-danger/30 bg-danger-bg px-4 py-3 text-body-s text-danger">
          {t("invalidProfile")}
        </p>
      )}
      <div className="grid gap-4 sm:grid-cols-2">
        <Field name="full_name" label={t("fullName")} icon="user" defaultValue={me.full_name} autoComplete="name" required />
        <Field name="date_of_birth" label={t("dob")} icon="calendar" type="date" defaultValue={me.date_of_birth} required />
        <Field name="wilaya" label={t("wilaya")} icon="map-pin" defaultValue={me.wilaya} required />
        <Field name="commune" label={t("commune")} icon="map-pin" defaultValue={me.commune} required />
      </div>
      <div className="flex flex-col gap-3 rounded-[18px] bg-brand-50/70 px-[18px] py-4">
        <CheckRow
          defaultChecked
          name="consents"
          value="data_processing"
          label={t("consentData")}
          trailing={<Badge tone="brand">{t("required")}</Badge>}
        />
        <CheckRow defaultChecked name="consents" value="cv_ai" label={t("consentAi")} />
      </div>
    </WizardCard>
  );
}
