"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";

/** Matching weights (rule R2) — live sliders, the total must stay at 100. */
export function WeightSliders({ initial }: { initial: { key: string; value: number }[] }) {
  const t = useTranslations("admin.rules.weights");
  const [weights, setWeights] = useState(initial);
  const total = weights.reduce((s, w) => s + w.value, 0);
  return (
    <div className="flex flex-col gap-4">
      {weights.map((w, i) => (
        <label key={w.key} className="flex flex-col gap-2">
          <span className="flex justify-between text-label-s">
            <span className="text-ink-700">{t(w.key as never)}</span>
            <output className="text-ink-900">{w.value}</output>
          </span>
          <input
            type="range"
            min={0}
            max={50}
            value={w.value}
            onChange={(e) =>
              setWeights(weights.map((x, j) => (j === i ? { ...x, value: Number(e.target.value) } : x)))
            }
            className="w-full accent-brand-600"
          />
        </label>
      ))}
      {total !== 100 && <p className="text-body-s text-danger">{t("invalid", { n: total })}</p>}
    </div>
  );
}
