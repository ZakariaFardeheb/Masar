import clsx from "clsx";
import { getLocale, getTranslations } from "next-intl/server";
import { PageHeader } from "@/components/layout/page-header";
import { Button, buttonClass } from "@/components/shared/button";
import { Icon } from "@/components/shared/icon";
import { Badge, Card } from "@/components/shared/primitives";
import { api } from "@/lib/api";
import { formatNumber } from "@/lib/format";
import { currentPlan } from "@/lib/plan";
import { requestUpgrade, resetDemoPlan } from "../actions";

/** S9 — plans and upgrade request (US-16). */
export default async function PlansPage() {
  const [t, locale, data, plan] = await Promise.all([
    getTranslations("plans"),
    getLocale(),
    api.plans(),
    currentPlan(),
  ]);

  return (
    <>
      <PageHeader title={t("title")} subtitle={t("subtitle")} />
      <div className="grid gap-5 *:min-w-0 lg:grid-cols-3">
        {data.plans.map((p) => {
          const premium = p.id === "premium";
          const current = p.id === plan;
          return (
            <article
              key={p.id}
              className={clsx(
                "flex flex-col gap-4 rounded-[30px] p-7",
                premium ? "bg-brand-gradient text-white shadow-glow" : "glass",
                current && !premium && "ring-2 ring-brand-400",
              )}
            >
              <div className="flex items-center justify-between gap-2">
                <h2 className={clsx("text-h2", !premium && "text-ink-900")}>{t(`names.${p.id}`)}</h2>
                {current ? (
                  <Badge tone={premium ? "success" : "brand"}>{t("yourPlan")}</Badge>
                ) : premium ? (
                  <span className="glass-on-color rounded-full px-3 py-[5px] text-label-s">
                    {t("agencyPath")}
                  </span>
                ) : null}
              </div>
              <p className="flex items-baseline gap-1.5">
                <span className="text-[36px] font-semibold leading-[44px] tracking-[-1px]">
                  {formatNumber(p.price_dzd, locale)} DZD
                </span>
                {p.one_time && (
                  <span className={clsx("text-label-s", !premium && "text-ink-500")}>{t("oneTime")}</span>
                )}
              </p>
              <ul className="flex flex-1 flex-col gap-3">
                {p.features.map((f) => (
                  <li
                    key={f}
                    className={clsx("flex items-center gap-2.5 text-body-m", !premium && "text-ink-700")}
                  >
                    <Icon name="check" size={18} className={premium ? "" : "text-success"} />
                    {t(`features.${f}` as never)}
                  </li>
                ))}
              </ul>
              {current ? (
                <Button href="/profile" variant={premium ? "white" : "secondary"} block>
                  {t("current")}
                </Button>
              ) : p.id === "free" ? (
                <span className={buttonClass("glass", "l", true)}>{t("included")}</span>
              ) : (
                <form action={requestUpgrade}>
                  <input type="hidden" name="plan" value={p.id} />
                  <button
                    type="submit"
                    className={clsx(buttonClass(premium ? "white" : "primary", "l", true), "whitespace-normal text-center")}
                  >
                    {data.demo_mode
                      ? t("requestDemo", { plan: t(`names.${p.id}`) })
                      : t("request", { plan: t(`names.${p.id}`) })}
                    <Icon name="arrow-right" size={18} />
                  </button>
                </form>
              )}
            </article>
          );
        })}
      </div>
      <Card className="mt-5 flex items-start gap-3 rounded-[20px]">
        <Icon name="info" size={18} className="mt-0.5 text-brand-600" />
        <p className="flex-1 text-body-s text-ink-700">{t("note")}</p>
        {plan === "premium" && (
          <form action={resetDemoPlan}>
            <button type="submit" className="text-label-s text-brand-600 underline-offset-4 hover:underline">
              {t("resetDemo")}
            </button>
          </form>
        )}
      </Card>
    </>
  );
}
