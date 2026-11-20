"use client";

import clsx from "clsx";
import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Icon } from "@/components/shared/icon";
import { Toggle } from "@/components/shared/form";
import { formatNumber } from "@/lib/format";

const MIN = 500_000;
const MAX = 4_000_000;
const PRESETS: Record<string, number> = {
  lt1: 800_000,
  "1to2": 1_800_000,
  "2to3": 2_500_000,
  gt3: 3_400_000,
};

/** Budget in DZD (S-09): slider + quick picks + guarantor toggle. */
export function BudgetQuestion({ options }: { options: { value: string; label: string }[] }) {
  const t = useTranslations("onboarding.questions");
  const locale = useLocale();
  const [budget, setBudget] = useState(1_800_000);
  const pick = Object.entries(PRESETS).find(([, v]) => v === budget)?.[0];

  return (
    <>
      <div className="glass flex flex-col gap-4 rounded-[24px] border-brand-400 p-6 shadow-glow-soft">
        <p className="flex items-baseline gap-2.5">
          <output
            className="text-[36px] font-semibold leading-[44px] tracking-[-1px] text-ink-900 sm:text-display-l"
            dir="ltr"
          >
            {formatNumber(budget, locale)}
          </output>
          <span className="text-label-m text-ink-500">{t("unit")}</span>
        </p>
        <input
          type="range"
          min={MIN}
          max={MAX}
          step={50_000}
          value={budget}
          onChange={(e) => setBudget(Number(e.target.value))}
          aria-label={t("title")}
          className="w-full accent-brand-600"
        />
      </div>
      <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4" role="radiogroup" aria-label={t("quickPicks")}>
        {options.map((o) => (
          <button
            key={o.value}
            type="button"
            role="radio"
            aria-checked={pick === o.value}
            onClick={() => setBudget(PRESETS[o.value])}
            className={clsx(
              "rounded-full py-3 text-label-s transition duration-200 ease-smooth",
              pick === o.value
                ? "bg-brand-600 text-white shadow-glow"
                : "glass-light text-ink-700 hover:text-ink-900",
            )}
          >
            {o.label}
          </button>
        ))}
      </div>
      <div className="flex items-center gap-3 rounded-[18px] border border-surface-line bg-white/70 px-4 py-3.5">
        <Icon name="shield" size={20} className="text-ink-700" />
        <span className="flex-1">
          <span className="block text-label-s text-ink-900">{t("guarantor")}</span>
          <span className="block text-caption text-ink-500">{t("guarantorHint")}</span>
        </span>
        <Toggle checked label={t("guarantor")} />
      </div>
    </>
  );
}
