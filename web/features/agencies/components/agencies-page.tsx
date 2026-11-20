import { getTranslations } from "next-intl/server";
import { PageHeader } from "@/components/layout/page-header";
import { AgencyContactDialog } from "./contact-dialog";
import { Button } from "@/components/shared/button";
import { ChipGroup } from "@/components/shared/form";
import { Icon } from "@/components/shared/icon";
import { Badge, Card, Progress, ScoreRing } from "@/components/shared/primitives";
import { ApiError, api } from "@/lib/api";
import type { Agencies } from "@/lib/api-types";
import { currentPlan } from "@/lib/plan";

/** S8 — trusted agency recommender: locked preview (Free/Standard) or ranked list (Premium) — US-14, US-15, SD-8. */
export default async function AgenciesPage() {
  const [t, plan] = await Promise.all([getTranslations("agencies"), currentPlan()]);
  let data: Agencies | null = null;
  let lockedCount = 0;
  try {
    data = await api.agencies(plan, { country: "FR", service: "full_file" });
  } catch (e) {
    if (e instanceof ApiError && e.code === "PLAN_REQUIRED")
      lockedCount = Number(e.details.agencies_count ?? 0);
    else throw e;
  }

  if (!data) return <Locked count={lockedCount} />;

  return (
    <>
      <PageHeader title={t("title")} subtitle={t("subtitlePremium")} />
      <div className="mb-5">
        <ChipGroup
          name={t("filters")}
          defaultValue="fr"
          options={[
            { value: "fr", label: t("chips.france") },
            { value: "full", label: t("chips.fullFile") },
            { value: "near", label: t("chips.near") },
            { value: "low", label: t("chips.lowTrust", { n: data.hidden_low_trust }) },
          ]}
        />
      </div>
      <div className="flex flex-col gap-6 xl:flex-row xl:items-start">
        <div className="flex min-w-0 flex-1 flex-col gap-4">
          {data.items.map((a, i) => (
            <article
              key={a.agency_id}
              className={
                i === 0
                  ? "glass flex flex-col gap-3.5 rounded-[24px] p-5 ring-1 ring-brand-400"
                  : "glass flex flex-col gap-3.5 rounded-[24px] p-5"
              }
            >
              <div className="flex flex-wrap items-center gap-4">
                <ScoreRing
                  value={a.trust_score}
                  size={60}
                  tone={a.trust_score >= 80 ? "success" : "warning"}
                />
                <div className="min-w-0 flex-1">
                  <h2 className="flex items-center gap-2 text-h3 text-ink-900">
                    {a.name}
                    {a.warnings.length === 0 && <Icon name="shield" size={18} className="text-success" />}
                  </h2>
                  <p className="text-body-s text-ink-500">{t("rank", { n: i + 1, score: a.trust_score })}</p>
                </div>
                <div className="flex gap-2">
                  <Button href="/agencies/compare" variant="glass" size="m">
                    {t("compare")}
                  </Button>
                  <AgencyContactDialog agency={a} label={t("contacts")} />
                </div>
              </div>
              <ul className="flex flex-wrap gap-1.5" aria-label={t("signals")}>
                {a.trust_breakdown.map((s) => (
                  <li
                    key={s.signal}
                    className={
                      s.status === "ok"
                        ? "inline-flex items-center gap-1 rounded-full bg-success-bg px-2.5 py-[5px] text-caption text-success"
                        : "inline-flex items-center gap-1 rounded-full bg-warning-bg px-2.5 py-[5px] text-caption text-warning"
                    }
                  >
                    <Icon name={s.status === "ok" ? "check" : "alert"} size={12} />
                    {t(`signalNames.${s.signal}`)}
                  </li>
                ))}
              </ul>
              <div className="grid gap-3 sm:grid-cols-3">
                <Metric
                  icon="wallet"
                  value={t("vsMedian", {
                    n: a.price.vs_median_pct > 0 ? `+${a.price.vs_median_pct}` : a.price.vs_median_pct,
                  })}
                  label={t("price")}
                />
                <Metric
                  icon="map-pin"
                  value={`${a.distance.km} km · ${a.distance.place}`}
                  label={t("distance")}
                />
                <Metric
                  icon="chart"
                  value={
                    a.success.shown
                      ? t("success", {
                          pct: Math.round(a.success.rate_adjusted * 100),
                          n: a.success.students,
                        })
                      : t("successHidden", { n: a.success.students })
                  }
                  label={t("successLabel")}
                />
              </div>
              {a.warnings.map((w) => (
                <p
                  key={w.code}
                  className="flex items-center gap-2 rounded-[14px] bg-warning-bg px-3 py-2.5 text-label-s text-warning"
                >
                  <Icon name="alert" size={16} />
                  {t("warning", { label: w.label })}
                </p>
              ))}
            </article>
          ))}
        </div>
        <Card as="aside" className="flex w-full flex-col gap-2.5 xl:w-[320px]">
          <h2 className="text-h3 text-ink-900">{t("how")}</h2>
          {(Object.entries(data.weights) as [keyof typeof data.weights, number][]).map(([k, v]) => (
            <div key={k} className="flex flex-col gap-1.5">
              <div className="flex justify-between text-label-s">
                <span className="text-ink-700">{t(`weights.${k}`)}</span>
                <span className="text-ink-900">{v}%</span>
              </div>
              <Progress value={v * 2.5} />
            </div>
          ))}
          <p className="text-body-s text-ink-500">{t("howNote")}</p>
        </Card>
      </div>
    </>
  );
}

function Metric({
  icon,
  value,
  label,
}: {
  icon: "wallet" | "map-pin" | "chart";
  value: string;
  label: string;
}) {
  return (
    <div className="flex flex-col gap-1 rounded-[14px] bg-surface-bg/80 p-3">
      <Icon name={icon} size={16} className="text-brand-600" />
      <span className="text-label-s text-ink-900">{value}</span>
      <span className="text-caption text-ink-500">{label}</span>
    </div>
  );
}

async function Locked({ count }: { count: number }) {
  const t = await getTranslations("agencies");
  return (
    <>
      <PageHeader title={t("title")} subtitle={t("subtitle")} />
      <div className="relative">
        <div
          aria-hidden
          className="pointer-events-none flex select-none flex-col gap-3.5 opacity-60 blur-[10px]"
        >
          {["Horizon Études", "Atlas Campus", "Nour Conseil", "Sahel Orientation"].map((n, i) => (
            <div key={n} className="glass flex items-center gap-4 rounded-[22px] px-5 py-[18px]">
              <ScoreRing value={86 - i * 6} size={52} tone="success" />
              <div className="flex-1">
                <p className="text-label-m text-ink-900">{n}</p>
                <p className="text-body-s text-ink-500">Sétif · France</p>
              </div>
              <Badge tone="success">✓</Badge>
            </div>
          ))}
        </div>
        <div className="absolute inset-0 flex items-start justify-center pt-8">
          <div className="glass flex w-full max-w-[480px] animate-dialog-in flex-col items-center gap-3.5 rounded-[32px] px-9 py-8 text-center">
            <span className="rounded-[22px] bg-brand-gradient-soft p-4 text-white shadow-glow">
              <Icon name="lock" size={28} />
            </span>
            <h2 className="text-h1 text-ink-900">{t("locked.title", { n: count })}</h2>
            <p className="text-body-m text-ink-500">{t("locked.text")}</p>
            <Button href="/plans" arrow block>
              {t("locked.cta")}
            </Button>
            <p className="text-caption text-brand-600">{t("locked.hint")}</p>
          </div>
        </div>
      </div>
    </>
  );
}
