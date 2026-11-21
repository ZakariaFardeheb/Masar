"use client";
import { useTranslations } from "next-intl";
import { useState } from "react";

type Option = string | boolean | { field: string; levels: string[] };

export function QuestionAnswer({
  field,
  type,
  options,
}: {
  field: string;
  type: string;
  options: Option[];
}) {
  const t = useTranslations("onboarding.questions");
  const [budget, setBudget] = useState(1_500_000);
  const languageOptions = options.find((option): option is { field: string; levels: string[] } => typeof option !== "string");

  if (field === "budget_dzd" && type === "number") {
    return (
      <div className="flex flex-col gap-4">
        <div className="rounded-[22px] bg-brand-50 px-5 py-5 text-center">
          <p className="text-num-xl text-ink-900">{budget.toLocaleString("fr-DZ")} DZD</p>
          <p className="mt-1 text-caption text-ink-500">par an</p>
        </div>
        <input
          name="answer"
          type="range"
          min={100_000}
          max={10_000_000}
          step={50_000}
          value={budget}
          onChange={(event) => setBudget(Number(event.target.value))}
          className="w-full accent-brand-600"
          aria-label={t("answer")}
        />
        <div className="flex justify-between text-caption text-ink-500">
          <span>100 000 DZD</span>
          <span>10 000 000 DZD</span>
        </div>
      </div>
    );
  }

  if (type === "language_level" && languageOptions) {
    return (
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="flex flex-col gap-2 text-label-s text-ink-700">
          {t("language")}
          <select name="language_field" required className="h-[52px] rounded-[14px] border border-surface-line bg-white px-4">
            {options.filter((option): option is { field: string; levels: string[] } => typeof option !== "string").map((option) => (
              <option key={option.field} value={option.field}>{option.field.replace("lang_", "").toUpperCase()}</option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-2 text-label-s text-ink-700">
          {t("languageLevel")}
          <select name="answer" required className="h-[52px] rounded-[14px] border border-surface-line bg-white px-4">
            {languageOptions.levels.map((level) => <option key={level} value={level}>{level}</option>)}
          </select>
        </label>
      </div>
    );
  }

  if (type === "multiselect" && options.length > 0) {
    return (
      <div className="flex flex-wrap gap-3">
        {options.filter((option): option is string => typeof option === "string").map((option) => (
          <label key={option} className="flex items-center gap-2 rounded-full border border-surface-line bg-white px-4 py-2.5 text-label-s text-ink-700">
            <input type="checkbox" name="answer" value={option} />
            {option}
          </label>
        ))}
      </div>
    );
  }

  if (type === "select" || type === "boolean") {
    return (
      <label className="flex flex-col gap-2 text-label-s text-ink-700">
        {t("answer")}
        <select name="answer" required className="h-[52px] rounded-[14px] border border-surface-line bg-white px-4">
          <option value="" disabled>{t("choose")}</option>
          {options.filter((option): option is string | boolean => typeof option === "string" || typeof option === "boolean").map((option) => (
            <option key={String(option)} value={String(option).toLowerCase()}>{String(option)}</option>
          ))}
        </select>
      </label>
    );
  }

  return (
    <label className="flex flex-col gap-2 text-label-s text-ink-700">
      {t("answer")}
      <input
        name="answer"
        type={type === "number" ? "number" : "text"}
        min={type === "number" ? (field === "bac_year" ? 0 : 0) : undefined}
        max={field === "bac_year" ? 2027 : undefined}
        step={field === "bac_avg" ? "0.01" : "1"}
        required
        className="h-[52px] rounded-[14px] border border-surface-line bg-white px-4"
      />
      {field === "target_fields" && <span className="text-caption text-ink-500">{t("separateWithCommas")}</span>}
    </label>
  );
}
