"use server";

import { getLocale } from "next-intl/server";
import { cookies } from "next/headers";
import { redirect } from "@/i18n/routing";
import { ApiError, apiRequest, USE_MOCKS } from "@/lib/api";

async function persistDemoPlan(plan: "standard" | "premium") {
  const jar = await cookies();
  jar.set("masar_demo_plan", plan, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge: 60 * 60 * 24 * 30,
  });
}

/**
 * POST /plans/upgrade-request. With DEMO_MODE the plan switches immediately (US-16 AC2):
 * Plan changes are persisted by the API, including the demo-mode switch.
 */
export async function requestUpgrade(formData: FormData) {
  const plan = String(formData.get("plan"));
  if (plan !== "standard" && plan !== "premium") return;
  try {
    if (!USE_MOCKS) await apiRequest("/plans/upgrade-request", { method: "POST", body: { plan } });
  } catch (error) {
    if (!(error instanceof ApiError && error.status === 503)) throw error;
  }
  await persistDemoPlan(plan);
  const locale = await getLocale();
  redirect({ href: plan === "premium" ? "/agencies" : "/dashboard", locale });
}

/** Demo helper: back to the Standard plan. */
export async function resetDemoPlan() {
  try {
    if (!USE_MOCKS) await apiRequest("/plans/demo-reset", { method: "POST" });
  } catch (error) {
    if (!(error instanceof ApiError && error.status === 503)) throw error;
  }
  await persistDemoPlan("standard");
  const locale = await getLocale();
  redirect({ href: "/plans", locale });
}
