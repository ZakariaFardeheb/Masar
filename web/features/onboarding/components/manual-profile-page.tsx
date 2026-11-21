import { getTranslations } from "next-intl/server";
import { Field } from "@/components/shared/form";
import { WizardCard } from "./wizard-card";
import { saveManualProfile } from "../actions";

export default async function ManualProfilePage({
  searchParams,
}: {
  searchParams?: Promise<{ error?: string }>;
}) {
  const [t, query] = await Promise.all([
    getTranslations("onboarding.manual"),
    searchParams ?? Promise.resolve({ error: undefined as string | undefined }),
  ]);

  return (
    <WizardCard
      step={3}
      title={t("title")}
      subtitle={t("subtitle")}
      back="/onboarding/upload"
      next="/programmes"
      action={saveManualProfile}
    >
      {query.error && (
        <p role="alert" className="rounded-xl border border-danger/30 bg-danger-bg px-4 py-3 text-body-s text-danger">
          {t("invalidProfile")}
        </p>
      )}
      <div className="grid gap-4 sm:grid-cols-2">
        <Field name="bac_avg" label={t("bacAvg")} type="number" min={0} max={20} step={0.01} required />

        <label className="flex flex-col gap-2 text-label-s text-ink-700">
          {t("bacStream")}
          <select name="bac_stream" required defaultValue="" className="h-[52px] rounded-[14px] border border-surface-line bg-white px-4">
            <option value="" disabled>{t("choose")}</option>
            <option value="maths">{t("streams.maths")}</option>
            <option value="sciences">{t("streams.sciences")}</option>
            <option value="tech_maths">{t("streams.techMaths")}</option>
            <option value="gestion">{t("streams.gestion")}</option>
            <option value="lettres">{t("streams.lettres")}</option>
            <option value="langues">{t("streams.langues")}</option>
            <option value="other">{t("streams.other")}</option>
          </select>
        </label>

        <label className="flex flex-col gap-2 text-label-s text-ink-700">
          {t("level")}
          <select name="level" required defaultValue="" className="h-[52px] rounded-[14px] border border-surface-line bg-white px-4">
            <option value="" disabled>{t("choose")}</option>
            <option value="bac">Bac</option>
            <option value="L1">L1</option>
            <option value="L2">L2</option>
            <option value="L3">L3</option>
            <option value="M1">M1</option>
            <option value="M2">M2</option>
          </select>
        </label>

        <Field name="major" label={t("major")} required />
      </div>

      <fieldset className="grid gap-3">
        <legend className="text-label-s text-ink-700">{t("certificates")}</legend>
        <div className="grid gap-2 sm:grid-cols-2">
          {["DELF/DALF", "TCF/TEF", "IELTS/TOEFL", "Goethe/TestDaF", "TÖMER", "Autre"].map((certificate) => (
            <label key={certificate} className="flex items-center gap-2 rounded-[14px] border border-surface-line bg-white px-4 py-3 text-body-s text-ink-700">
              <input type="checkbox" name="certificates" value={certificate} />
              {certificate}
            </label>
          ))}
        </div>
      </fieldset>

      <fieldset className="grid gap-3">
        <legend className="text-label-s text-ink-700">{t("targetCountries")}</legend>
        <Field
          name="target_countries"
          label={t("targetCountriesHint")}
          required
          placeholder={t("targetCountriesPlaceholder")}
        />
      </fieldset>
    </WizardCard>
  );
}
