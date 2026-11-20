"use server";

import { cookies } from "next/headers";
import { getLocale } from "next-intl/server";
import { redirect } from "@/i18n/routing";
import { DEMO_PLAN_COOKIE } from "@/lib/plan";

/**
 * POST /plans/upgrade-request. With DEMO_MODE the plan switches immediately (US-16 AC2):
 * mocked here with a cookie until the API is wired.
 */
export async function requestUpgrade(formData: FormData) {
  const plan = String(formData.get("plan"));
  if (plan !== "standard" && plan !== "premium") return;
  (await cookies()).set(DEMO_PLAN_COOKIE, plan, { path: "/", maxAge: 60 * 60 * 24 * 7, sameSite: "lax" });
  const locale = await getLocale();
  redirect({ href: plan === "premium" ? "/agencies" : "/dashboard", locale });
}

/** Demo helper: back to the Standard plan. */
export async function resetDemoPlan() {
  (await cookies()).delete(DEMO_PLAN_COOKIE);
  const locale = await getLocale();
  redirect({ href: "/plans", locale });
}
