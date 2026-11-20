"use client";

import clsx from "clsx";
import { useState } from "react";
import { useTranslations } from "next-intl";
import { Link } from "@/i18n/routing";
import { Button } from "@/components/shared/button";
import { CheckRow } from "@/components/shared/form";
import { Icon } from "@/components/shared/icon";
import { Badge, CheckMark, CountryChip, Progress, ScoreRing } from "@/components/shared/primitives";
import type { MatchItem } from "@/lib/api-types";

export function ProgrammeCard({
  p,
  cost,
  deadline,
  expanded: initiallyExpanded,
  selected: initiallySelected,
}: {
  p: MatchItem;
  cost: string;
  deadline: string;
  expanded: boolean;
  selected: boolean;
}) {
  const t = useTranslations("programmes");
  const [expanded, setExpanded] = useState(initiallyExpanded);
  const [selected, setSelected] = useState(initiallySelected);
  const high = p.chance === "high";
  return (
    <article
      className={clsx(
        "glass flex min-w-0 flex-col gap-3.5 rounded-[24px] p-[18px] transition duration-300 ease-smooth hover:shadow-glow-soft",
        selected && "border-brand-400 ring-1 ring-brand-400",
      )}
    >
      <div className="flex items-center gap-3">
        <CountryChip code={p.country} />
        <div className="min-w-0 flex-1">
          <h3 className="truncate text-label-m text-ink-900">{p.title}</h3>
          <p className="truncate text-body-s text-ink-500">
            {p.institution} · {p.city}
          </p>
        </div>
        <ScoreRing value={p.score} size={52} tone={p.score >= 75 ? "success" : "warning"} />
      </div>
      <div className="flex flex-wrap items-center gap-2.5 text-label-s text-ink-700">
        <Badge tone={high ? "success" : p.chance === "medium" ? "warning" : "danger"}>
          {t(`chance.${p.chance}`)}
        </Badge>
        <span className="inline-flex items-center gap-1">
          <Icon name="wallet" size={14} className="text-ink-400" />
          <bdi>{t("perYear", { cost })}</bdi>
        </span>
        <span className="inline-flex items-center gap-1">
          <Icon name="calendar" size={14} className="text-ink-400" />
          {deadline}
        </span>
      </div>
      <button
        type="button"
        onClick={() => setExpanded(!expanded)}
        aria-expanded={expanded}
        className="inline-flex w-fit items-center gap-1.5 text-label-s text-brand-600"
      >
        <Icon name="sparkle" size={14} />
        {t("why")}
      </button>
      <div
        className={clsx(
          "grid transition-[grid-template-rows,opacity] duration-300 ease-smooth",
          expanded ? "grid-rows-[1fr] opacity-100" : "grid-rows-[0fr] opacity-0",
        )}
      >
        <ul className="flex flex-col gap-1.5 overflow-hidden rounded-[14px] bg-brand-50/80 px-3 text-body-s text-ink-700 [&:not(:empty)]:py-2.5">
          {p.reasons.plus.map((r) => (
            <li key={r} className="flex items-start gap-1.5">
              <Icon name="check" size={14} className="mt-0.5 text-success" />
              {r}
            </li>
          ))}
          {p.reasons.minus.map((r) => (
            <li key={r} className="flex items-start gap-1.5">
              <Icon name="alert" size={14} className="mt-0.5 text-warning" />
              {r}
            </li>
          ))}
        </ul>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => setSelected(!selected)}
          aria-pressed={selected}
          className={clsx(
            "inline-flex items-center gap-2 rounded-full border px-3.5 py-[9px] text-label-s transition",
            selected
              ? "border-brand-200 bg-brand-50 text-brand-600"
              : "border-surface-line bg-surface-bg text-ink-700",
          )}
        >
          <CheckMark checked={selected} size={16} />
          {t("compare")}
        </button>
        <span className="flex-1" />
        <Button href={`/programmes/${p.program_id}`} size="m" arrow>
          {t("details")}
        </Button>
      </div>
    </article>
  );
}

export function FilterPanel() {
  const t = useTranslations("programmes.filters");
  const groups = [
    {
      key: "country",
      items: [
        ["FR", true, "12"],
        ["DE", true, "7"],
        ["BE", true, "5"],
      ],
    },
    {
      key: "language",
      items: [
        ["fr", true],
        ["en", true],
        ["de", false],
      ],
    },
    {
      key: "chance",
      items: [
        ["high", true],
        ["medium", true],
        ["low", false],
      ],
    },
  ] as const;
  return (
    <aside className="glass hidden w-full shrink-0 flex-col gap-[18px] rounded-[24px] p-5 lg:sticky lg:top-6 lg:flex lg:w-[260px]">
      <p className="flex items-center gap-2 text-h3 text-ink-900">
        <Icon name="sliders" size={18} />
        {t("title")}
      </p>
      {groups.map((g) => (
        <fieldset key={g.key} className="flex flex-col gap-2.5">
          <legend className="eyebrow mb-2.5 text-ink-400">{t(g.key)}</legend>
          {g.items.map(([label, on, n]) => (
            <CheckRow
              key={label}
              size={18}
              defaultChecked={on}
              label={t(`${g.key}Options.${label}` as never)}
              trailing={n ? <span className="text-caption text-ink-400">{n}</span> : undefined}
            />
          ))}
        </fieldset>
      ))}
      <div className="flex flex-col gap-2.5">
        <p className="eyebrow text-ink-400">{t("maxCost")}</p>
        <Progress value={75} />
        <div className="flex justify-between text-caption text-ink-400">
          <span>0</span>
          <span className="text-label-s text-ink-900">2,0 M DZD</span>
        </div>
      </div>
    </aside>
  );
}

export function CompareTray() {
  const t = useTranslations("programmes");
  return (
    <div className="pointer-events-none sticky bottom-6 z-20 mt-6 flex justify-center">
      <div className="pointer-events-auto flex animate-dialog-in items-center gap-4 rounded-[22px] bg-ink-900 py-3 pe-3 ps-[18px] text-white shadow-glow-soft">
        <span className="text-label-s">{t("tray.selected", { n: 2 })}</span>
        <span className="hidden rounded-full bg-white/10 px-2.5 py-1 text-caption sm:inline">
          Lyon 1 · TU Dresden
        </span>
        <Link
          href="/compare"
          className="inline-flex items-center gap-1.5 rounded-full bg-brand-600 px-4 py-[9px] text-label-s shadow-glow transition hover:bg-brand-500"
        >
          {t("tray.cta")}
          <Icon name="arrow-right" size={14} />
        </Link>
      </div>
    </div>
  );
}
