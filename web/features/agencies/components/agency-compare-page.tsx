import { getLocale, getTranslations } from "next-intl/server";
import { PageHeader } from "@/components/layout/page-header";
import { AgencyContactDialog } from "./contact-dialog";
import { Button } from "@/components/shared/button";
import { Icon } from "@/components/shared/icon";
import { Badge, ScoreRing } from "@/components/shared/primitives";
import { ApiError, api } from "@/lib/api";
import type { TrustSignal } from "@/lib/api-types";
import { redirect } from "@/i18n/routing";
import { formatNumber } from "@/lib/format";
import { currentPlan } from "@/lib/plan";

const SIGNALS: TrustSignal["signal"][] = [
  "rc_verified",
  "physical_office",
  "written_contract",
  "refund_policy",
];

/** S8 — compare up to 3 agencies (S-66, GET /agencies/compare). Premium only. */
export default async function AgencyComparePage() {
  const [t, locale, plan] = await Promise.all([getTranslations("agencies"), getLocale(), currentPlan()]);
  let items;
  try {
    items = (await api.agencies(plan)).items.slice(0, 3);
  } catch (e) {
    if (e instanceof ApiError && e.code === "PLAN_REQUIRED") redirect({ href: "/agencies", locale });
    throw e;
  }

  return (
    <>
      <PageHeader
        title={t("compareTitle")}
        subtitle={t("compareSubtitle")}
        actions={
          <Button href="/agencies" variant="glass" size="m">
            {t("backRanking")}
          </Button>
        }
      />
      <div className="glass overflow-x-auto rounded-[28px]">
        <table className="w-full min-w-[820px] border-collapse">
          <thead>
            <tr>
              <th className="w-[220px] bg-surface-bg/60 p-5 text-start align-bottom text-caption font-medium uppercase text-ink-400">
                {t("criteria")}
              </th>
              {items!.map((a, i) => (
                <th
                  key={a.agency_id}
                  className={i === 0 ? "bg-brand-50/50 p-5 text-start align-top" : "p-5 text-start align-top"}
                >
                  <p className="text-h3 text-ink-900">{a.name}</p>
                  {i === 0 && <Badge className="mt-2">{t("bestForYou")}</Badge>}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            <Row label={t("trust")}>
              {items!.map((a, i) => (
                <Cell key={a.agency_id} hl={i === 0}>
                  <ScoreRing
                    value={a.trust_score}
                    size={38}
                    tone={a.trust_score >= 80 ? "success" : "warning"}
                  />
                </Cell>
              ))}
            </Row>
            {SIGNALS.map((s) => (
              <Row key={s} label={t(`signalNames.${s}`)}>
                {items!.map((a, i) => {
                  const ok = a.trust_breakdown.find((b) => b.signal === s)?.status === "ok";
                  return (
                    <Cell key={a.agency_id} hl={i === 0}>
                      <span className="inline-flex items-center gap-1.5 text-ink-700">
                        <Icon
                          name={ok ? "check" : "alert"}
                          size={16}
                          className={ok ? "text-success" : "text-warning"}
                        />
                        {ok ? t("verified") : t("notVerified")}
                      </span>
                    </Cell>
                  );
                })}
              </Row>
            ))}
            <Row label={t("price")}>
              {items!.map((a, i) => (
                <Cell key={a.agency_id} hl={i === 0}>
                  <span className="text-label-m">{formatNumber(a.price.price_dzd, locale)} DZD</span>
                </Cell>
              ))}
            </Row>
            <Row label={t("median")}>
              {items!.map((a, i) => (
                <Cell key={a.agency_id} hl={i === 0}>
                  {a.price.vs_median_pct > 0 ? `+${a.price.vs_median_pct}` : a.price.vs_median_pct} %
                </Cell>
              ))}
            </Row>
            <Row label={t("successLabel")}>
              {items!.map((a, i) => (
                <Cell key={a.agency_id} hl={i === 0}>
                  {a.success.shown
                    ? t("success", { pct: Math.round(a.success.rate_adjusted * 100), n: a.success.students })
                    : t("successHidden", { n: a.success.students })}
                </Cell>
              ))}
            </Row>
            <Row label={t("distance")}>
              {items!.map((a, i) => (
                <Cell key={a.agency_id} hl={i === 0}>
                  {a.distance.km} km
                </Cell>
              ))}
            </Row>
            <Row label={t("warnings")}>
              {items!.map((a, i) => (
                <Cell key={a.agency_id} hl={i === 0}>
                  {a.warnings.length ? (
                    <Badge tone="warning">{a.warnings[0].label}</Badge>
                  ) : (
                    <Badge tone="success">{t("none")}</Badge>
                  )}
                </Cell>
              ))}
            </Row>
            <tr className="border-t border-surface-line">
              <td className="bg-surface-bg/60" />
              {items!.map((a, i) => (
                <td key={a.agency_id} className={i === 0 ? "bg-brand-50/50 p-5" : "p-5"}>
                  <AgencyContactDialog agency={a} label={t("contacts")} />
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>
    </>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <tr className="border-t border-surface-line">
      <th
        scope="row"
        className="h-[50px] bg-surface-bg/60 px-5 text-start text-label-s font-medium text-ink-700"
      >
        {label}
      </th>
      {children}
    </tr>
  );
}

function Cell({ hl, children }: { hl: boolean; children: React.ReactNode }) {
  return (
    <td className={hl ? "bg-brand-50/50 px-5 text-body-s text-ink-900" : "px-5 text-body-s text-ink-900"}>
      {children}
    </td>
  );
}
