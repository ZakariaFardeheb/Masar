import "server-only";
import { api } from "./api";
import type { Plan } from "./api-types";

export async function currentPlan(): Promise<Plan> {
  const me = await api.me();
  return me.plan;
}
