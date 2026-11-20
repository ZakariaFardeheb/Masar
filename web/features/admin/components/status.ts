import type { Tone } from "@/components/shared/primitives";
import type { AdminCity, AdminProgram } from "@/lib/api-types";

export const PROGRAM_STATUS: Record<AdminProgram["status"], Tone> = {
  published: "success",
  draft: "neutral",
  archived: "neutral",
  deadline_soon: "danger",
  verify_now: "warning",
  needs_verification: "warning",
  draft_error: "danger",
};

export const JOB_TONE: Record<string, Tone> = {
  done: "success",
  thin: "warning",
  review: "brand",
  queued: "neutral",
  failed: "danger",
  running: "brand",
};

export const COST_ORIGIN: Record<AdminCity["origin"], Tone> = {
  ai: "brand",
  admin_verified: "success",
  thin: "warning",
  jump: "danger",
  queued: "neutral",
};
