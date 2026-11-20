/**
 * Typed client for the FastAPI service (/api/v1, plan §9).
 *
 * Mock-first (plan §10.4): while NEXT_PUBLIC_USE_MOCKS is not "false", every call resolves
 * with the matching JSON in web/mocks. Flip the flag once the endpoint is merged.
 */
import type * as T from "./api-types";

import meMock from "@/mocks/me.json";
import profileMock from "@/mocks/profile.json";
import profileCvMock from "@/mocks/profile-cv.json";
import questionMock from "@/mocks/profile-questions.json";
import matchesMock from "@/mocks/matches.json";
import costMock from "@/mocks/program-cost.json";
import compareMock from "@/mocks/compare.json";
import checklistMock from "@/mocks/checklist.json";
import lettersMock from "@/mocks/letters.json";
import dashboardMock from "@/mocks/dashboard.json";
import agenciesMock from "@/mocks/agencies.json";
import agenciesLockedMock from "@/mocks/agencies-locked.json";
import plansMock from "@/mocks/plans.json";
import adminStatsMock from "@/mocks/admin-stats.json";
import adminSetupMock from "@/mocks/admin-setup.json";
import adminJobsMock from "@/mocks/admin-jobs.json";
import adminProgramsMock from "@/mocks/admin-programs.json";
import adminImportMock from "@/mocks/admin-import.json";
import adminCostsMock from "@/mocks/admin-costs.json";
import adminRulesMock from "@/mocks/admin-rules.json";
import adminAgenciesMock from "@/mocks/admin-agencies.json";
import adminUsersMock from "@/mocks/admin-users.json";
import adminAuditMock from "@/mocks/admin-audit.json";

export const USE_MOCKS = process.env.NEXT_PUBLIC_USE_MOCKS !== "false";
const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type RequestOptions = {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  form?: FormData;
  token?: string;
  locale?: string;
};

async function http<R>(path: string, o: RequestOptions = {}): Promise<R> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (o.locale) headers["Accept-Language"] = o.locale;
  if (o.token) headers.Authorization = `Bearer ${o.token}`;
  let body: BodyInit | undefined;
  if (o.form) body = o.form;
  else if (o.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(o.body);
  }
  const res = await fetch(`${BASE_URL}${path}`, {
    method: o.method ?? "GET",
    headers,
    body,
    cache: "no-store",
  });
  if (!res.ok) {
    let parsed: T.ApiErrorBody | undefined;
    try {
      parsed = (await res.json()) as T.ApiErrorBody;
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(
      res.status,
      parsed?.error.code ?? `HTTP_${res.status}`,
      parsed?.error.message ?? res.statusText,
      parsed?.error.details ?? {},
    );
  }
  return (await res.json()) as R;
}

/** Resolve with a deep copy of the mock so callers can never mutate shared data. */
function mock<R>(data: unknown): Promise<R> {
  return Promise.resolve(structuredClone(data) as R);
}

function call<R>(mockData: unknown, path: string, o?: RequestOptions): Promise<R> {
  return USE_MOCKS ? mock<R>(mockData) : http<R>(path, o);
}

const qs = (params: Record<string, string | number | undefined>) => {
  const s = new URLSearchParams(
    Object.entries(params).filter(([, v]) => v !== undefined && v !== "") as [string, string][],
  ).toString();
  return s ? `?${s}` : "";
};

export const api = {
  /* ------------------------------------------------ student */
  me: (o?: RequestOptions) => call<T.Me>(meMock, "/me", o),
  profile: (o?: RequestOptions) => call<T.Profile>(profileMock, "/profile", o),
  cvUpload: (uploadId: string, o?: RequestOptions) =>
    call<T.CvUpload>(profileCvMock, `/profile/cv/${uploadId}`, o),
  nextQuestion: (o?: RequestOptions) => call<T.ProfileQuestion>(questionMock, "/profile/questions", o),
  matches: (q: { country?: string; chance?: string; sort?: string } = {}, o?: RequestOptions) =>
    call<T.Matches>(matchesMock, `/matches${qs(q)}`, o),
  programCost: (programId: string, scenario: T.Scenario = "standard", o?: RequestOptions) =>
    call<T.ProgramCost>(costMock, `/programs/${programId}/cost${qs({ scenario })}`, o),
  compare: (ids: string[], o?: RequestOptions) =>
    call<{ items: T.CompareItem[] }>(compareMock, `/compare${qs({ ids: ids.join(",") })}`, o),
  checklist: (programId: string, o?: RequestOptions) =>
    call<T.Checklist>(checklistMock, `/checklist${qs({ program_id: programId })}`, o),
  letters: (programId: string, o?: RequestOptions) =>
    call<T.LetterReview>(lettersMock, `/letters${qs({ program_id: programId })}`, o),
  dashboard: (o?: RequestOptions) => call<T.Dashboard>(dashboardMock, "/dashboard", o),
  plans: (o?: RequestOptions) => call<T.PlansResponse>(plansMock, "/plans", o),
  /** 403 PLAN_REQUIRED when the plan is not Premium (rule R9). */
  agencies: async (plan: T.Plan, q: { country?: string; service?: string } = {}, o?: RequestOptions) => {
    if (USE_MOCKS && plan !== "premium") {
      const e = agenciesLockedMock.error;
      throw new ApiError(403, e.code, e.message, e.details);
    }
    return call<T.Agencies>(agenciesMock, `/agencies${qs({ ...q, sort: "rank" })}`, o);
  },

  /* ------------------------------------------------ admin */
  admin: {
    stats: (o?: RequestOptions) => call<T.AdminStats>(adminStatsMock, "/admin/stats", o),
    setup: (o?: RequestOptions) => call<{ items: T.AdminSetupItem[] }>(adminSetupMock, "/admin/setup", o),
    jobs: (o?: RequestOptions) => call<{ items: T.AdminJob[] }>(adminJobsMock, "/admin/jobs", o),
    programs: (o?: RequestOptions) =>
      call<{ counts: Record<string, number>; items: T.AdminProgram[] }>(
        adminProgramsMock,
        "/admin/programs",
        o,
      ),
    importDetail: (importId: string, o?: RequestOptions) =>
      call<T.ImportDetail>(adminImportMock, `/admin/imports/${importId}`, o),
    costs: (o?: RequestOptions) => call<T.AdminCosts>(adminCostsMock, "/admin/costs", o),
    rules: async (o?: RequestOptions) => {
      if (USE_MOCKS)
        return mock<{ doc_requirements: T.DocRequirement[]; config: T.MatchingConfig }>(adminRulesMock);
      const [doc_requirements, config] = await Promise.all([
        http<T.DocRequirement[]>("/admin/doc-requirements", o),
        http<T.MatchingConfig>("/admin/config", o),
      ]);
      return { doc_requirements, config };
    },
    agencies: (o?: RequestOptions) =>
      call<{ items: T.AdminAgency[]; red_flags: T.RedFlag[] }>(adminAgenciesMock, "/admin/agencies", o),
    users: (o?: RequestOptions) =>
      call<{ counts: Record<string, number>; items: T.AdminUser[] }>(adminUsersMock, "/admin/users", o),
    audit: (o?: RequestOptions) => call<{ items: T.AuditEntry[] }>(adminAuditMock, "/admin/audit", o),
  },
};
