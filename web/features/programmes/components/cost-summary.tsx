"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Segmented } from "@/components/shared/form";
import { Icon } from "@/components/shared/icon";
import { Progress } from "@/components/shared/primitives";
import type { Scenario } from "@/lib/api-types";
import { formatMillions, formatNumber } from "@/lib/format";

/** Total card + scenario switch (S-32): the total animates when the scenario changes. */
export function CostSummary({
  totals,
  budget,
  status,
}: {
  totals: Record<Scenario, number>;
  budget: number;
  status: "ok" | "tight" | "over";
}) {
  const t = useTranslations("cost");
  const locale = useLocale();
  const [scenario, setScenario] = useState<Scenario>("standard");
  const total = totals[scenario];
  const share = Math.round((total / budget) * 100);
  const afford = total <= budget ? "ok" : total <= budget * 1.15 ? "tight" : "over";

  return (
    <>
      <section className="relative flex flex-col gap-4 overflow-hidden rounded-[28px] bg-brand-gradient p-7 text-white shadow-glow sm:flex-row sm:items-center">
        <div aria-hidden className="absolute -top-24 end-0 size-72 rounded-full bg-white/25 blur-[80px]" />
        <div className="relative flex flex-1 flex-col gap-2">
          <p className="eyebrow opacity-80">{t("totalLabel", { scenario: t(`scenarios.${scenario}`) })}</p>
          <p className="flex items-baseline gap-2.5">
            <span
              key={total}
              className="animate-fade-in text-[36px] font-semibold leading-[44px] tracking-[-1px] sm:text-display-l"
              dir="ltr"
            >
              {formatNumber(total, locale)}
            </span>
            <span className="text-h3">DZD</span>
          </p>
          <div className="flex items-center gap-2.5">
            <Progress value={Math.min(share, 100)} tone="white" className="w-full max-w-[300px]" />
            <span className="text-label-s">
              {t("ofBudget", { n: share, budget: formatMillions(budget, locale) })}
            </span>
          </div>
        </div>
        <span className="glass-on-color relative inline-flex w-fit items-center gap-1.5 rounded-full px-3.5 py-2 text-label-s">
          <Icon name={afford === "ok" ? "check" : "alert"} size={16} />
          {t(`afford.${afford}`)}
        </span>
      </section>
      <Segmented<Scenario>
        name={t("scenario")}
        value={scenario}
        onChange={setScenario}
        options={(["budget", "standard", "comfortable"] as const).map((s) => ({
          value: s,
          label: t(`scenarios.${s}`),
          hint: `${formatMillions(totals[s], locale)} M`,
        }))}
      />
      {status === "over" && <p className="text-body-s text-danger">{t("overAlert")}</p>}
    </>
  );
}
