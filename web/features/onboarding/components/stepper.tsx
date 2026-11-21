"use client";

import clsx from "clsx";
import { useTranslations } from "next-intl";
import { usePathname } from "@/i18n/routing";
import { Icon } from "@/components/shared/icon";

export const STEPS = ["about", "upload", "manual", "questions"] as const;

export function WizardStepper() {
  const t = useTranslations("onboarding.steps");
  const pathname = usePathname();
  const current = Math.max(
    0,
    STEPS.findIndex((s) =>
      s === "manual"
        ? pathname.endsWith("/onboarding/manual")
        : pathname.endsWith(`/onboarding/${s}`)
    ),
  );
  return (
    <ol className="glass scrollbar-none order-last flex w-full items-center gap-1.5 overflow-x-auto rounded-full p-1.5 sm:order-none sm:w-auto">
      {STEPS.map((s, i) => {
        const on = i === current;
        const done = i < current;
        return (
          <li
            key={s}
            aria-current={on ? "step" : undefined}
            className={clsx(
              "flex shrink-0 items-center gap-2 rounded-full px-3.5 py-2 text-label-s transition duration-300 ease-smooth",
              on && "bg-orange-500 text-white shadow-[0_8px_24px_rgba(244,162,89,.38)]",
              !on && (done ? "text-ink-900" : "text-ink-500"),
            )}
          >
            <span
              className={clsx(
                "flex size-[22px] items-center justify-center rounded-full text-caption",
                on ? "bg-white/25" : done ? "bg-success text-white" : "bg-surface-bg",
              )}
            >
              {done ? <Icon name="check" size={12} /> : i + 1}
            </span>
            {t(s)}
          </li>
        );
      })}
    </ol>
  );
}
