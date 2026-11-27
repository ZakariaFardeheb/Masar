/**
 * API types for /api/v1 — hand-written from the team plan §9 (API contract).
 * Once the FastAPI service is up, run `npm run gen:api` (writes lib/api-types.gen.ts)
 * and re-export the generated types from here.
 */

export type Plan = "free" | "standard" | "premium";
export type Role = "student" | "admin";
export type Chance = "high" | "medium" | "low";
export type FieldStatus = "extracted" | "to_confirm" | "missing" | "confirmed";
export type JobStatus = "queued" | "running" | "done" | "failed" | "thin";
export type DocStatus = "missing" | "checking" | "accepted" | "issue" | "reviewed" | "reminder";
export type AppStatus = "not_started" | "preparing" | "submitted" | "accepted" | "refused";
export type Scenario = "budget" | "standard" | "comfortable";

export interface ApiErrorBody {
  error: { code: string; message: string; details?: Record<string, unknown> };
}

export interface Me {
  id: string;
  role: Role;
  plan: Plan;
  full_name: string;
  email: string;
  date_of_birth: string;
  wilaya: string;
  commune: string;
  ui_language: "fr" | "ar";
  completeness: number;
  consents: string[];
  plan_activated_at?: string;
}

export interface ExtractedField {
  field: string;
  value: string | number | null;
  status: FieldStatus;
  confidence: number;
  excerpt: string | null;
}

export interface CvUpload {
  upload_id: string;
  status: JobStatus;
  file_name: string;
  size_mb: number;
  progress: number;
  fields: ExtractedField[];
  missing: string[];
  completeness: number;
}

export interface Profile {
  full_name: string;
  date_of_birth: string;
  wilaya: string;
  commune: string;
  bac_year: number;
  bac_stream: string;
  bac_avg: number;
  level: string;
  lang_fr: string;
  lang_en: string;
  lang_de?: string;
  lang_tr?: string;
  budget_dzd: number;
  has_guarantor: boolean;
  target_countries: string[];
  target_level: string;
  completeness: number;
  confirmed_at: string | null;
  cv_deleted: boolean;
}

export interface ProfileQuestion {
  field: string;
  question: string;
  type: "number" | "choice" | "multi";
  options: { value: string; label: string }[] | null;
  remaining: number;
  index: number;
}

export interface MatchItem {
  program_id: string;
  title: string;
  institution: string;
  country: string;
  city: string;
  level: string;
  language: string;
  deadline: string;
  score: number;
  chance: Chance;
  cost_year_dzd: number;
  reasons: { plus: string[]; minus: string[] };
  components?: Record<string, number>;
}

export interface Matches {
  plan: Plan;
  total: number;
  locked_count: number;
  items: MatchItem[];
}

export interface CostItem {
  category: string;
  label: string;
  period: "year" | "month" | "once";
  amount_eur: number;
  amount_dzd: number;
  origin: "admin" | "ai";
  source_label: string;
  range_eur?: [number, number];
  sample_size?: number;
  sources: string[];
  refreshed_at?: string;
}

export interface ProgramCost {
  program_id: string;
  title: string;
  institution: string;
  city: string;
  country: string;
  deadline: string;
  verified_at: string;
  scenario: Scenario;
  scenario_totals: Record<Scenario, number>;
  fx: { rate_dzd: number; rate_type: string; source: string; fetched_at: string };
  items: CostItem[];
  total_dzd: number;
  budget_dzd: number;
  affordability: { status: "ok" | "tight" | "over"; gap_dzd: number };
  suggestions: MatchItem[];
  agency_suggestion: boolean;
  proof_of_funds: { amount_eur_month: number; source: string; checked: string };
  match: { score: number; chance: Chance; components: { key: string; value: number }[] };
  needs_verification: string[];
}

export interface CompareItem {
  program_id: string;
  country: string;
  title: string;
  institution: string;
  city: string;
  score: number;
  chance: Chance;
  cost_year_dzd: number;
  tuition_eur: number;
  required_lang: string;
  student_lang: string;
  lang_ok: boolean;
  min_avg: number;
  deadline: string;
  housing_month_eur: number;
  best: boolean;
}

export interface Issue {
  code: string;
  message: string;
  fix: string;
}

export interface ChecklistItem {
  doc_type: string;
  label: string;
  detail: string;
  required: boolean;
  translation_needed: boolean;
  status: DocStatus;
  document_id: string | null;
  issues: Issue[];
}

export interface Checklist {
  program_id: string;
  program: string;
  procedure: string;
  deadline: string;
  days_left: number;
  readiness: number;
  accepted: number;
  total: number;
  items: ChecklistItem[];
  vault: { name: string; private: boolean }[];
}

export interface LetterReview {
  letter_id: string;
  version: number;
  file_name: string;
  program: string;
  paragraphs: string[];
  scores: { clarity: number; consistency: number; specificity: number; language: number; total: number };
  delta_since_previous: number;
  feedback: {
    dimension: "clarity" | "consistency" | "specificity" | "language";
    quote: string;
    comment: string;
    question: string;
  }[];
  remaining_reviews: number;
  max_reviews: number;
}

export interface DeadlineItem {
  application_id: string;
  program_id: string;
  institution: string;
  program: string;
  deadline: string;
  days_left: number;
  muted: boolean;
  status: AppStatus;
  file_ready: number;
}

export interface Dashboard {
  next_step: { code: string; label: string; detail: string; link: string };
  readiness: number;
  deadlines: DeadlineItem[];
  applications: DeadlineItem[];
  stats: {
    matches: number;
    days_to_next_deadline: number;
    lowest_cost_dzd: number;
    alerts_this_month: number;
  };
  top_matches: { program_id: string; country: string; label: string; score: number }[];
  agency_suggestion: boolean;
  agencies_count: number;
  profile_summary: { bac: string; languages: string; budget_dzd: number };
}

export interface TrustSignal {
  signal:
    | "rc_verified"
    | "physical_office"
    | "written_contract"
    | "refund_policy"
    | "published_prices"
    | "verified_outcomes"
    | "no_misleading_ads";
  status: "ok" | "missing" | "warning";
  points: number;
  evidence_url: string | null;
}

export interface Agency {
  agency_id: string;
  name: string;
  wilaya: string;
  commune: string;
  rank: number;
  trust_score: number;
  trust_breakdown: TrustSignal[];
  price: { service: string; price_dzd: number; median_dzd: number; vs_median_pct: number };
  distance: { label: string; km: number; place: string };
  success: { rate_adjusted: number; accepted: number; students: number; shown: boolean };
  warnings: { code: string; label: string; evidence_url: string }[];
  reasons: string[];
  contacts: { address: string; email: string; hours: string; full_file: string };
}

export interface Agencies {
  items: Agency[];
  hidden_low_trust: number;
  weights: { trust: number; results: number; price: number; distance: number };
}

export interface PlansResponse {
  current: Plan;
  demo_mode: boolean;
  plans: { id: Plan; price_dzd: number; one_time: boolean; features: string[] }[];
}

/* ----------------------------- Admin ----------------------------- */

export interface AdminStats {
  signups: number;
  signups_week: number;
  completion_pct: number;
  extraction_success_pct: number;
  freshness_pct: number;
  ai_spend_today_dzd: number;
  ai_cap_dzd: number;
  ai_calls_today: number;
  cache_hit_pct: number;
  ai_credit_left_dzd: number;
}

export interface AdminSetupItem {
  key: string;
  label: string;
  ready: boolean;
}

export interface AdminJob {
  id: string;
  label: string;
  detail: string;
  status: JobStatus | "review" | "queued";
}

export interface AdminProgram {
  program_id: string;
  title: string;
  institution: string;
  city: string;
  country: string;
  level: string;
  deadline: string;
  deadline_days: number;
  verified_at: string;
  status:
    | "published"
    | "draft"
    | "archived"
    | "deadline_soon"
    | "verify_now"
    | "needs_verification"
    | "draft_error";
}

export interface ImportRow {
  row_id: string;
  row_index: number;
  values: {
    institution: string;
    country: string;
    city: string;
    title: string;
    level: string;
    language: string;
    min_avg: number | null;
    tuition_eur: number;
    deadline: string;
    source_url: string;
  };
  sources: Record<string, string>;
  action: "new" | "update" | "skip";
  errors: string[];
  validation: { label: string; tone: "success" | "brand" | "warning" | "danger" | "neutral" };
  selected: boolean;
  edited_fields: string[];
}

export interface ImportDetail {
  import_id: string;
  status: JobStatus;
  file_name: string;
  file_type: string;
  rows_found: number;
  summary: { new: number; update: number; errors: number; field_accuracy_pct: number };
  rows: ImportRow[];
  new_cities: string[];
}

export interface AdminCity {
  id: string;
  city: string;
  country: string;
  housing_eur: number | null;
  range_eur: [number, number] | null;
  sample_size: number | null;
  insurance_eur: number | null;
  origin: "ai" | "admin_verified" | "thin" | "jump" | "queued";
  refreshed_at: string | null;
}

export interface AdminCosts {
  fx: { rate_dzd: number; rate_type: string; source: string; fetched_at: string; history: number[] };
  kpis: { cities: number; queued: number; thin: number; jumps: number };
  thin_alert: { city: string; offers: number } | null;
  cities: AdminCity[];
  trusted_sources: { domain: string; scope: string; active: boolean }[];
}

export interface DocRequirement {
  id: string;
  country: string;
  procedure: string;
  level: string;
  documents: number;
  updated_at: string;
}

export interface MatchingConfig {
  weights: { key: string; value: number }[];
  thresholds: { high: number; medium: number };
  agency_margin: number;
}

export interface AdminAgency {
  agency_id: string;
  name: string;
  wilaya: string;
  trust_score: number;
  signals_ok: number;
  outcomes: string;
  full_file_dzd: number;
  flags: { label: string; tone: "success" | "warning" | "brand" | "neutral" };
}

export interface RedFlag {
  id: string;
  agency: string;
  quote: string;
  reason: string;
}

export interface AdminUser {
  id: string;
  full_name: string;
  wilaya: string;
  completeness: number;
  plan: Plan;
  request: { label: string; tone: "warning" | "danger"; action: string } | null;
}

export interface AuditEntry {
  at: string;
  who: string;
  action: string;
  target: string;
}
