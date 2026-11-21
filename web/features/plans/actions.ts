"use server";

import { getLocale } from "next-intl/server";
import { redirect } from "@/i18n/routing";
import { apiRequest } from "@/lib/api";

/**
 * POST /plans/upgrade-request. With DEMO_MODE the plan switches immediately (US-16 AC2):
 * Plan changes are persisted by the API, including the demo-mode switch.
 */
export async function requestUpgrade(formData: FormData) {
  const plan = String(formData.get("plan"));
  if (plan !== "standard" && plan !== "premium") return;
  await apiRequest("/plans/upgrade-request", { method: "POST", body: { plan } });
  const locale = await getLocale();
  redirect({ href: plan === "premium" ? "/agencies" : "/dashboard", locale });
}

/** Demo helper: back to the Standard plan. */
export async function resetDemoPlan() {
  await apiRequest("/plans/demo-reset", { method: "POST" });
  const locale = await getLocale();
  redirect({ href: "/plans", locale });
}
