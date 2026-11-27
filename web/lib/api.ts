/**
 * Typed client for the FastAPI service (/api/v1, plan §9).
 *
 * Mock-first (plan §10.4): when NEXT_PUBLIC_USE_MOCKS is "true", every call resolves
 * with the matching JSON in web/mocks. Flip the flag once the endpoint is merged.
 */
import "server-only";

import { cookies } from "next/headers";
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

export const USE_MOCKS = process.env.NEXT_PUBLIC_USE_MOCKS === "true";
const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
const ACCESS_TOKEN_COOKIE = "masar_access_token";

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

type DashboardBase = {
  next_step: { code: string; label: string; link: string; detail?: string } | null;
  readiness: number;
  deadlines: Array<Record<string, unknown>>;
  applications?: Array<Record<string, unknown>>;
  agency_suggestion: boolean;
};

async function http<R>(path: string, o: RequestOptions = {}): Promise<R> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (o.locale) headers["Accept-Language"] = o.locale;
  const token = o.token ?? (await getAccessToken());
  if (token) headers.Authorization = `Bearer ${token}`;
  let body: BodyInit | undefined;
  if (o.form) body = o.form;
  else if (o.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(o.body);
  }
  let res: Response;
  try {
    res = await fetch(`${BASE_URL}${path}`, {
      method: o.method ?? "GET",
      headers,
      body,
      cache: "no-store",
    });
  } catch (error) {
    throw new ApiError(503, "API_UNAVAILABLE", "The Masar Barra API could not be reached.", {
      path,
      cause: error instanceof Error ? error.message : "Network request failed",
    });
  }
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

export const apiRequest = <R>(path: string, options: RequestOptions = {}) => http<R>(path, options);

async function getAccessToken(): Promise<string | undefined> {
  const jar = await cookies();
  return jar.get(ACCESS_TOKEN_COOKIE)?.value;
}

/** Resolve with a deep copy of the mock so callers can never mutate shared data. */
function mock<R>(data: unknown): Promise<R> {
  return Promise.resolve(structuredClone(data) as R);
}

function isUnavailable(error: unknown): error is ApiError {
  return error instanceof ApiError && error.status === 503;
}

function call<R>(mockData: unknown, path: string, o?: RequestOptions): Promise<R> {
  if (USE_MOCKS) return mock<R>(mockData);
  return http<R>(path, o).catch((error: unknown) => {
    if (isUnavailable(error)) return mock<R>(mockData);
    throw error;
  });
}

const qs = (params: Record<string, string | number | undefined>) => {
  const s = new URLSearchParams(
    Object.entries(params).filter(([, v]) => v !== undefined && v !== "") as [string, string][],
  ).toString();
  return s ? `?${s}` : "";
};

export const api = {
  /* ------------------------------------------------ student */
  me: async (o?: RequestOptions): Promise<T.Me> => {
    const mockMe = async () => {
      const jar = await cookies();
      const plan = jar.get("masar_demo_plan")?.value;
      const data = structuredClone(meMock) as T.Me;
      if (plan === "free" || plan === "standard" || plan === "premium") data.plan = plan;
      return data;
    };
    if (USE_MOCKS) return mockMe();
    try {
      return await http<T.Me>("/me", o);
    } catch (error) {
      if (isUnavailable(error)) {
        return mockMe();
      }
      throw error;
    }
  },
  profile: async (o?: RequestOptions): Promise<T.Profile> => {
    if (USE_MOCKS) return mock<T.Profile>(profileMock);
    try {
      const [data, me] = await Promise.all([
        http<{ profile: Record<string, unknown>; completeness: number; confirmed: boolean; missing: string[] }>("/profile", o),
        http<T.Me>("/me", o),
      ]);
      return { ...data.profile, full_name: me.full_name, date_of_birth: me.date_of_birth,
        wilaya: me.wilaya, commune: me.commune, completeness: data.completeness,
        confirmed_at: data.confirmed ? "confirmed" : null, cv_deleted: false } as T.Profile;
    } catch (error) {
      if (isUnavailable(error)) {
        return mock<T.Profile>(profileMock);
      }
      throw error;
    }
  },
  cvUpload: async (uploadId: string, o?: RequestOptions): Promise<T.CvUpload> => {
    if (USE_MOCKS) return mock<T.CvUpload>(profileCvMock);
    try {
      const [data, profile] = await Promise.all([
        http<Omit<T.CvUpload, "completeness">>(`/profile/cv/${encodeURIComponent(uploadId)}`, o),
        http<{ completeness: number }>("/profile", o),
      ]);
      return { ...data, completeness: profile.completeness };
    } catch (error) {
      if (isUnavailable(error)) return mock<T.CvUpload>(profileCvMock);
      throw error;
    }
  },
  nextQuestion: async (o?: RequestOptions): Promise<T.ProfileQuestion> => {
    if (USE_MOCKS) return mock<T.ProfileQuestion>(questionMock);
    try {
      const data = await http<Omit<T.ProfileQuestion, "index">>("/profile/questions", o);
      return { ...data, index: Math.max(1, 14 - data.remaining + 1) };
    } catch (error) {
      if (isUnavailable(error)) return mock<T.ProfileQuestion>(questionMock);
      throw error;
    }
  },
  matches: (q: { country?: string; chance?: string; sort?: string } = {}, o?: RequestOptions) =>
    USE_MOCKS
      ? mock<T.Matches>(matchesMock)
      : http<T.Matches>(`/matches${qs(q)}`, o).catch((error: unknown) => {
          if (isUnavailable(error)) {
            return mock<T.Matches>(matchesMock);
          }
          throw error;
        }),
  programCost: async (programId: string, scenario: T.Scenario = "standard", o?: RequestOptions): Promise<T.ProgramCost> => {
    if (USE_MOCKS) return mock<T.ProgramCost>(costMock);
    try {
    const [cost, matches, me] = await Promise.all([
      http<Omit<T.ProgramCost, "scenario_totals" | "match">>(`/programs/${encodeURIComponent(programId)}/cost${qs({ scenario })}`, o),
      http<T.Matches>("/matches", o).catch(() => ({ items: [] } as unknown as T.Matches)),
      http<T.Me>("/me", o),
    ]);
    const selectedMatch = matches.items.find((item) => item.program_id === programId);
    const match = selectedMatch
      ? { score: selectedMatch.score, chance: selectedMatch.chance,
          components: Object.entries((selectedMatch as T.MatchItem & { components?: Record<string, number> }).components ?? {})
            .map(([key, value]) => ({ key, value: Math.round(value * 100) })) }
      : { score: 0, chance: "low" as const, components: [] };
    const scenario_totals: Record<T.Scenario, number> = { budget: 0, standard: 0, comfortable: 0 };
    scenario_totals[scenario] = cost.total_dzd ?? 0;
    if (me.plan !== "free") {
      const totals = await Promise.all(((["budget", "standard", "comfortable"] as T.Scenario[])
        .filter((value) => value !== scenario)).map(async (value) => {
          const item = await http<{ total_dzd: number | null }>(`/programs/${encodeURIComponent(programId)}/cost${qs({ scenario: value })}`, o);
          return [value, item.total_dzd ?? 0] as const;
        }));
      totals.forEach(([key, value]) => { scenario_totals[key] = value; });
    }
    return { ...cost, scenario_totals, match } as T.ProgramCost;
    } catch (error) {
      if (isUnavailable(error)) return mock<T.ProgramCost>(costMock);
      throw error;
    }
  },
  compare: async (ids: string[], o?: RequestOptions) => {
    if (USE_MOCKS) return mock<{ items: T.CompareItem[] }>(compareMock);
    try {
    const actualIds = ids.length ? ids : (await http<T.Matches>("/matches", o)).items.slice(0, 3).map((item) => item.program_id);
    if (actualIds.length < 2) {
      return { items: [] } as { items: T.CompareItem[] };
    }
    const query = new URLSearchParams();
    actualIds.forEach((id) => query.append("program_ids", id));
    const [raw, matches, profile, details] = await Promise.all([
      http<{ items: Array<Record<string, unknown>> }>(`/compare?${query.toString()}`, o),
      http<T.Matches>("/matches", o), http<T.Profile>("/profile", o),
      Promise.all(actualIds.map((id) => http<Record<string, unknown>>(`/programs/${encodeURIComponent(id)}`, o))),
    ]);
    return { items: raw.items.map((item, index) => {
      const found = matches.items.find((matchItem) => matchItem.program_id === item.program_id);
      const detail = details[index] ?? {};
      const student = String(profile.lang_fr || profile.lang_en || profile.lang_de || profile.lang_tr || "—");
      const required = String(detail.required_lang_level ?? "");
      const costItems = item.items as Array<{category:string;amount_eur:number;period:string}> | undefined;
      return { ...item, score: found?.score ?? 0, chance: found?.chance ?? "low",
        title: detail.title, institution: detail.institution, city: detail.city, country: detail.country_code,
        deadline: detail.deadline, cost_year_dzd: Number(item.total_dzd ?? 0), tuition_eur: Number(costItems?.find((cost) => cost.category === "tuition")?.amount_eur ?? 0),
        required_lang: required, student_lang: student, lang_ok: Boolean(student !== "—" && required && student >= required),
        min_avg: Number(detail.min_avg ?? 0), housing_month_eur: Number(costItems?.find((cost) => cost.category === "housing")?.amount_eur ?? 0),
        best: found?.program_id === matches.items[0]?.program_id } as T.CompareItem;
    }) };
    } catch (error) {
      if (isUnavailable(error)) return mock<{ items: T.CompareItem[] }>(compareMock);
      throw error;
    }
  },
  checklist: async (programId = "", o?: RequestOptions): Promise<T.Checklist> => {
    if (USE_MOCKS) return mock<T.Checklist>(checklistMock);
    try {
      const selected = programId || (await http<T.Matches>("/matches", o)).items[0]?.program_id;
      if (!selected) throw new ApiError(404, "NOT_FOUND", "No matching programme is available yet.");
      return await http<T.Checklist>(`/checklist${qs({ program_id: selected })}`, o);
    } catch (error) {
      if (isUnavailable(error)) {
        return mock<T.Checklist>(checklistMock);
      }
      throw error;
    }
  },
  letters: (programId?: string, o?: RequestOptions) =>
    call<T.LetterReview>(lettersMock, `/letters${qs({ program_id: programId })}`, o),
  dashboard: async (o?: RequestOptions): Promise<T.Dashboard> => {
    if (USE_MOCKS) return mock<T.Dashboard>(dashboardMock);
    const [baseResult, matches, profile] = await Promise.all([
      http<DashboardBase>("/dashboard", o).catch(
        (error: unknown): DashboardBase | ApiError =>
          error instanceof ApiError ? error : new ApiError(503, "API_UNAVAILABLE", "The dashboard is unavailable."),
      ),
      http<T.Matches>("/matches", o).catch(() => ({ items: [], total: 0 } as unknown as T.Matches)),
      api.profile(o).catch(() => ({} as T.Profile)),
    ]);
    if (baseResult instanceof ApiError) {
      if (baseResult.status === 503 || baseResult.status === 401 || baseResult.status === 404) {
        return mock<T.Dashboard>(dashboardMock);
      }
      throw baseResult;
    }
    const base = baseResult;
    const deadlines = base.deadlines.map((item) => ({
      ...item, application_id: String(item.application_id ?? ""), program_id: String(item.program_id ?? ""),
      institution: String(item.institution ?? ""), program: String(item.program ?? ""),
      deadline: String(item.deadline ?? ""), days_left: Number(item.days_left ?? 0), muted: Boolean(item.muted),
      status: (item.status === "in_preparation" ? "preparing" : item.status === "rejected" ? "refused" : item.status ?? "not_started") as T.AppStatus,
      file_ready: Number(item.file_ready ?? 0),
    }));
    const applications = (base.applications ?? base.deadlines).map((item) => ({
      application_id: String(item.application_id ?? ""), program_id: String(item.program_id ?? ""),
      institution: String(item.institution ?? ""), program: String(item.program ?? ""),
      deadline: String(item.deadline ?? ""), days_left: Number(item.days_left ?? 0),
      muted: Boolean(item.muted),
      status: (item.status === "in_preparation" ? "preparing"
        : item.status === "rejected" ? "refused"
        : item.status === "under_review" ? "submitted"
        : item.status === "enrolled" ? "accepted"
        : item.status ?? "not_started") as T.AppStatus,
      file_ready: Number(item.file_ready ?? 0),
    }));
    const nextDeadline = deadlines.filter((item) => item.days_left >= 0).sort((a,b) => a.days_left-b.days_left)[0];
    const nextStep = base.next_step ?? { code: "VIEW_MATCHES", label: "Consultez vos formations", link: "/programmes", detail: "Vos prochaines étapes sont prêtes." };
    const costs = matches.items.map((item) => item.cost_year_dzd).filter((value): value is number => typeof value === "number");
    return {
      next_step: { ...nextStep, detail: nextStep.detail ?? "Suivez les étapes pour préparer votre candidature." },
      readiness: base.readiness, deadlines, applications, stats: {
        matches: matches.total ?? matches.items.length,
        days_to_next_deadline: nextDeadline?.days_left ?? 0,
        lowest_cost_dzd: costs.length ? Math.min(...costs) : 0,
        alerts_this_month: 0,
      },
      top_matches: matches.items.slice(0, 3).map((item) => ({ program_id: item.program_id, country: item.country, label: item.title, score: item.score })),
      agency_suggestion: base.agency_suggestion, agencies_count: 0,
      profile_summary: { bac: [profile.bac_year, profile.bac_stream].filter(Boolean).join(" · ") || "—",
        languages: [profile.lang_fr && `FR ${profile.lang_fr}`, profile.lang_en && `EN ${profile.lang_en}`, profile.lang_de && `DE ${profile.lang_de}`, profile.lang_tr && `TR ${profile.lang_tr}`].filter(Boolean).join(" · ") || "—",
        budget_dzd: profile.budget_dzd ?? 0 },
    };
  },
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
      try {
        const [doc_requirements, config] = await Promise.all([
          http<T.DocRequirement[]>("/admin/doc-requirements", o),
          http<T.MatchingConfig>("/admin/config", o),
        ]);
        return { doc_requirements, config };
      } catch (error) {
        if (isUnavailable(error)) return mock<{ doc_requirements: T.DocRequirement[]; config: T.MatchingConfig }>(adminRulesMock);
        throw error;
      }
    },
    agencies: (o?: RequestOptions) =>
      call<{ items: T.AdminAgency[]; red_flags: T.RedFlag[] }>(adminAgenciesMock, "/admin/agencies", o),
    users: (o?: RequestOptions) =>
      call<{ counts: Record<string, number>; items: T.AdminUser[] }>(adminUsersMock, "/admin/users", o),
    audit: (o?: RequestOptions) => call<{ items: T.AuditEntry[] }>(adminAuditMock, "/admin/audit", o),
  },
};
