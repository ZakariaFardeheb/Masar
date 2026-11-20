import "server-only";
import { cookies } from "next/headers";
import { api } from "./api";
import type { Plan } from "./api-types";

/** DEMO_MODE plan switch (plan §7.3): the Plans page can set this cookie to show Premium instantly. */
export const DEMO_PLAN_COOKIE = "masar_demo_plan";

export async function currentPlan(): Promise<Plan> {
  const fromCookie = (await cookies()).get(DEMO_PLAN_COOKIE)?.value;
  if (fromCookie === "free" || fromCookie === "standard" || fromCookie === "premium") return fromCookie;
  const me = await api.me();
  return me.plan;
}
