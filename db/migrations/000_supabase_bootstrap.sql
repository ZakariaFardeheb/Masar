create extension if not exists pgcrypto;

-- ---------- enums ----------
do $$
begin
  if not exists (select 1 from pg_type where typname = 'user_role') then create type user_role as enum ('student', 'admin'); end if;
  if not exists (select 1 from pg_type where typname = 'plan_type') then create type plan_type as enum ('free', 'standard', 'premium'); end if;
  if not exists (select 1 from pg_type where typname = 'field_status') then create type field_status as enum ('extracted', 'to_confirm', 'missing', 'confirmed'); end if;
  if not exists (select 1 from pg_type where typname = 'value_source') then create type value_source as enum ('cv', 'manual'); end if;
  if not exists (select 1 from pg_type where typname = 'job_status') then create type job_status as enum ('queued', 'running', 'done', 'failed', 'thin'); end if;
  if not exists (select 1 from pg_type where typname = 'program_status') then create type program_status as enum ('draft', 'published', 'archived'); end if;
  if not exists (select 1 from pg_type where typname = 'chance_band') then create type chance_band as enum ('high', 'medium', 'low'); end if;
  if not exists (select 1 from pg_type where typname = 'doc_status') then create type doc_status as enum ('uploaded', 'checking', 'accepted', 'issue'); end if;
  if not exists (select 1 from pg_type where typname = 'app_status') then create type app_status as enum ('in_preparation', 'submitted', 'under_review', 'accepted', 'rejected', 'enrolled'); end if;
  if not exists (select 1 from pg_type where typname = 'notif_status') then create type notif_status as enum ('scheduled', 'sent', 'failed', 'cancelled'); end if;
  if not exists (select 1 from pg_type where typname = 'signal_status') then create type signal_status as enum ('ok', 'warning', 'missing'); end if;
  if not exists (select 1 from pg_type where typname = 'cost_origin') then create type cost_origin as enum ('ai', 'admin', 'seed'); end if;
end $$;

-- ---------- users ----------
create table if not exists users (
  id            uuid primary key,                 -- = auth.users.id
  role          user_role not null default 'student',
  full_name     text not null,
  email         text not null unique,
  date_of_birth date,
  wilaya        text,
  commune       text,
  ui_language   text not null default 'fr' check (ui_language in ('fr', 'ar')),
  plan          plan_type not null default 'free',
  created_at    timestamptz not null default now()
);

create table if not exists consents (
  id         uuid primary key default gen_random_uuid(),
  user_id    uuid not null references users(id) on delete cascade,
  scope      text not null check (scope in ('data_processing', 'cv_ai')),
  granted_at timestamptz not null default now(),
  revoked_at timestamptz
);

create table if not exists plan_changes (
  id         uuid primary key default gen_random_uuid(),
  user_id    uuid not null references users(id) on delete cascade,
  admin_id   uuid references users(id),
  from_plan  plan_type not null,
  to_plan    plan_type not null,
  reason     text,                                -- 'admin', 'demo_switch', 'upgrade_request'
  changed_at timestamptz not null default now()
);

create table if not exists upgrade_requests (
  id         uuid primary key default gen_random_uuid(),
  user_id    uuid not null references users(id) on delete cascade,
  plan       plan_type not null,
  status     text not null default 'open' check (status in ('open', 'done', 'rejected')),
  created_at timestamptz not null default now()
);

-- ---------- profile ----------
create table if not exists student_profiles (
  user_id          uuid primary key references users(id) on delete cascade,
  bac_year         int,
  bac_stream       text,
  bac_avg          numeric(4,2) check (bac_avg between 0 and 20),
  level            text check (level in ('bac', 'L1', 'L2', 'L3', 'M1', 'M2')),
  major            text,
  institution      text,
  yearly_avgs      jsonb not null default '[]',       -- [{"year":"L1","avg":12.5}]
  lang_fr          text check (lang_fr in ('A1','A2','B1','B2','C1','C2')),
  lang_en          text check (lang_en in ('A1','A2','B1','B2','C1','C2')),
  budget_dzd       bigint,
  has_guarantor    boolean,
  target_countries text[] not null default '{}',
  target_fields    text[] not null default '{}',
  study_languages  text[] not null default '{}',
  target_level     text check (target_level in ('L1', 'L3', 'M1', 'M2')),
  completeness     int not null default 0,
  confirmed_at     timestamptz,
  updated_at       timestamptz not null default now()
);

create table if not exists profile_field_meta (
  user_id    uuid not null references users(id) on delete cascade,
  field      text not null,
  source     value_source not null,
  confidence numeric(3,2),
  excerpt    text,
  status     field_status not null,
  primary key (user_id, field)
);

create table if not exists cv_uploads (
  id         uuid primary key default gen_random_uuid(),
  user_id    uuid not null references users(id) on delete cascade,
  doc_kind   text not null check (doc_kind in ('cv', 'bac_transcript', 'univ_transcript')),
  file_path  text,
  file_hash  text,
  status     job_status not null default 'queued',
  extracted  jsonb,
  error      text,
  created_at timestamptz not null default now(),
  deleted_at timestamptz
);

-- ---------- catalogue ----------
create table if not exists countries (
  code                 char(2) primary key,
  name                 text not null,
  procedure            text,
  visa_requirements    text,
  financial_proof_rule text,
  source_url           text,
  updated_at           timestamptz not null default now()
);

create table if not exists institutions (
  id           uuid primary key default gen_random_uuid(),
  name         text not null,
  country_code char(2) not null references countries(code),
  city         text not null,
  type         text check (type in ('public', 'private')),
  unique (name, city)
);

create table if not exists program_imports (
  id         uuid primary key default gen_random_uuid(),
  admin_id   uuid not null references users(id),
  file_path  text not null,
  file_name  text not null,
  file_type  text not null check (file_type in ('xlsx', 'csv', 'pdf', 'docx')),
  week_of    date not null,
  status     job_status not null default 'queued',
  rows_found int,
  error      text,
  created_at timestamptz not null default now()
);

create table if not exists programs (
  id                  uuid primary key default gen_random_uuid(),
  institution_id      uuid not null references institutions(id),
  title               text not null,
  level               text not null check (level in ('L1', 'L3', 'M1', 'M2')),
  language            text not null check (language in ('fr', 'en', 'de', 'tr')),
  min_avg             numeric(4,2),
  required_lang_level text check (required_lang_level in ('A1','A2','B1','B2','C1','C2')),
  eligible_streams    text[] not null default '{}',
  field_family        text,
  tuition_eur         numeric(10,2) not null default 0,
  application_fee_eur numeric(10,2) not null default 0,
  deadline            date,
  intake              text,
  source_url          text not null,
  source_ref          text,                         -- "sheet row 14" or "page 3"
  import_id           uuid references program_imports(id),
  verified_at         timestamptz not null,
  status              program_status not null default 'draft',
  created_at          timestamptz not null default now(),
  updated_at          timestamptz not null default now(),
  unique (institution_id, title, level)
);

create table if not exists program_import_rows (
  id               uuid primary key default gen_random_uuid(),
  import_id        uuid not null references program_imports(id) on delete cascade,
  row_index        int not null,
  values           jsonb not null,                  -- extracted programme fields
  sources          jsonb not null default '{}',     -- field -> source ref
  match_program_id uuid references programs(id),
  action           text not null default 'new' check (action in ('new', 'update', 'skip')),
  review_status    text not null default 'pending' check (review_status in ('pending', 'approved', 'rejected', 'published')),
  errors           jsonb not null default '[]'
);

create table if not exists doc_requirements (
  id                 uuid primary key default gen_random_uuid(),
  country_code       char(2) not null references countries(code),
  procedure          text not null,
  level              text not null,
  doc_type           text not null,
  translation_needed boolean not null default false,
  notes              text
);

-- ---------- costs ----------
create table if not exists cost_items (
  id             uuid primary key default gen_random_uuid(),
  country_code   char(2) not null references countries(code),
  city           text,                              -- null = country-wide (visa, insurance, flight)
  category       text not null check (category in ('housing', 'living', 'insurance', 'visa', 'flight', 'startup')),
  scenario       text not null check (scenario in ('budget', 'standard', 'comfortable')),
  period         text not null check (period in ('month', 'year', 'once')),
  amount_eur     numeric(10,2) not null,
  amount_min     numeric(10,2),
  amount_max     numeric(10,2),
  sample_size    int,
  source_urls    text[] not null default '{}',
  origin         cost_origin not null,
  admin_verified boolean not null default false,
  needs_review   boolean not null default false,
  refreshed_at   timestamptz not null default now(),
  unique (country_code, city, category, scenario)
);

create table if not exists trusted_sources (
  id           uuid primary key default gen_random_uuid(),
  domain       text not null,
  kind         text not null check (kind in ('renting', 'student_housing', 'insurance')),
  country_code char(2) references countries(code),
  city         text,
  active       boolean not null default true
);

create table if not exists cost_research_jobs (
  id           uuid primary key default gen_random_uuid(),
  country_code char(2) not null references countries(code),
  city         text not null,
  trigger      text not null check (trigger in ('new_program', 'scheduled', 'manual')),
  status       job_status not null default 'queued',
  offers       jsonb,
  result       jsonb,
  error        text,
  started_at   timestamptz,
  finished_at  timestamptz
);

create table if not exists fx_rates (
  id          uuid primary key default gen_random_uuid(),
  currency    char(3) not null default 'EUR',
  rate_dzd    numeric(10,4) not null,
  rate_type   text not null default 'official' check (rate_type in ('official', 'market')),
  source      text not null check (source in ('api', 'admin')),
  is_override boolean not null default false,
  fetched_at  timestamptz not null default now()
);

create table if not exists matching_config (
  key        text primary key,      -- 'weights', 'bands', 'agency_margin', 'fair_use', 'field_families'
  value      jsonb not null,
  updated_by uuid references users(id),
  updated_at timestamptz not null default now()
);

-- ---------- student activity ----------
create table if not exists matches (
  user_id     uuid not null references users(id) on delete cascade,
  program_id  uuid not null references programs(id) on delete cascade,
  score       int not null,
  chance      chance_band not null,
  reasons     jsonb not null,
  computed_at timestamptz not null default now(),
  primary key (user_id, program_id)
);

create table if not exists documents (
  id         uuid primary key default gen_random_uuid(),
  user_id    uuid not null references users(id) on delete cascade,
  doc_type   text not null,                       -- passport, transcript, bac_certificate, ...
  file_path  text not null,
  file_hash  text,
  status     doc_status not null default 'uploaded',
  extracted  jsonb,
  issues     jsonb not null default '[]',
  expires_at date,
  created_at timestamptz not null default now()
);

create table if not exists letters (
  id         uuid primary key default gen_random_uuid(),
  user_id    uuid not null references users(id) on delete cascade,
  program_id uuid not null references programs(id),
  version    int not null,
  text       text not null,
  scores     jsonb not null,
  feedback   jsonb not null,
  created_at timestamptz not null default now(),
  unique (user_id, program_id, version)
);

create table if not exists applications (
  id           uuid primary key default gen_random_uuid(),
  user_id      uuid not null references users(id) on delete cascade,
  program_id   uuid not null references programs(id),
  status       app_status not null default 'in_preparation',
  muted        boolean not null default false,
  submitted_at timestamptz,
  decision_at  timestamptz,
  unique (user_id, program_id)
);

create table if not exists notifications (
  id             uuid primary key default gen_random_uuid(),
  user_id        uuid not null references users(id) on delete cascade,
  application_id uuid not null references applications(id) on delete cascade,
  days_before    int not null check (days_before in (14, 7, 2)),
  send_on        date not null,
  status         notif_status not null default 'scheduled',
  attempts       int not null default 0,
  sent_at        timestamptz,
  error          text,
  unique (application_id, days_before)
);

-- ---------- agencies ----------
create table if not exists wilayas (
  code int primary key,
  name text not null,
  lat  numeric(8,5) not null,
  lng  numeric(8,5) not null
);

create table if not exists agencies (
  id               uuid primary key default gen_random_uuid(),
  name             text not null,
  wilaya_code      int not null references wilayas(code),
  commune          text,
  lat              numeric(8,5),
  lng              numeric(8,5),
  countries        text[] not null default '{}',
  rc_number        text,
  rc_verified      boolean not null default false,
  contacts         jsonb not null default '{}',
  ad_texts         text[] not null default '{}',
  trust_score      int,
  last_verified_at timestamptz
);

create table if not exists agency_services (
  agency_id uuid not null references agencies(id) on delete cascade,
  service   text not null check (service in ('orientation', 'full_file', 'visa_file', 'housing')),
  price_dzd int not null,
  published boolean not null default true,
  primary key (agency_id, service)
);

create table if not exists agency_signals (
  id              uuid primary key default gen_random_uuid(),
  agency_id       uuid not null references agencies(id) on delete cascade,
  signal          text not null check (signal in ('rc_verified', 'physical_office', 'written_contract',
                                                  'refund_policy', 'published_prices', 'verified_outcomes',
                                                  'no_misleading_ads')),
  status          signal_status not null,
  evidence_url    text,
  note            text,
  ai_flag         boolean not null default false,
  admin_confirmed boolean not null default true,
  checked_at      timestamptz not null default now()
);

create table if not exists agency_outcomes (
  id           uuid primary key default gen_random_uuid(),
  agency_id    uuid not null references agencies(id) on delete cascade,
  year         int not null,
  country_code char(2) references countries(code),
  outcome      text not null check (outcome in ('accepted', 'rejected')),
  verified     boolean not null default true
);

-- ---------- platform ----------
create table if not exists ai_calls (
  id                uuid primary key default gen_random_uuid(),
  user_id           uuid references users(id) on delete set null,
  task              text not null,
  model             text not null,
  prompt_version    text,
  prompt_tokens     int,
  completion_tokens int,
  cost_dzd          numeric(10,2),
  cached            boolean not null default false,
  ok                boolean not null default true,
  created_at        timestamptz not null default now()
);

create table if not exists audit_logs (
  id       uuid primary key default gen_random_uuid(),
  actor_id uuid references users(id) on delete set null,
  action   text not null,
  target   text,
  meta     jsonb not null default '{}',
  at       timestamptz not null default now()
);

-- ---------- indexes ----------
create index if not exists programs_status_deadline_idx on programs (status, deadline);
create index if not exists programs_verified_at_idx on programs (verified_at);
create index if not exists cost_items_country_city_idx on cost_items (country_code, city);
create index if not exists notifications_status_send_on_idx on notifications (status, send_on);
create index if not exists documents_user_idx on documents (user_id);
create index if not exists ai_calls_created_at_idx on ai_calls (created_at);
create index if not exists audit_logs_at_idx on audit_logs (at);-- Masar Barra — 002_enable_rls.sql
-- Run AFTER 001_init.sql succeeded, in a NEW query.
-- Locks every public table: the browser (anon key) can access nothing directly.
-- The FastAPI backend (service key / DATABASE_URL) bypasses RLS and keeps working.

do $$
declare t record;
begin
  for t in select tablename from pg_tables where schemaname = 'public' loop
    execute format('alter table public.%I enable row level security', t.tablename);
  end loop;
end $$;

-- Associate application documents with a programme when checks depend on its deadline.
alter table documents
  add column if not exists program_id uuid references programs(id) on delete set null;

create index if not exists documents_user_program_idx on documents (user_id, program_id, created_at desc);

-- Store the language skills needed to score German- and Turkish-taught programmes.
alter table student_profiles
  add column if not exists lang_de text check (lang_de in ('A1', 'A2', 'B1', 'B2', 'C1', 'C2')),
  add column if not exists lang_tr text check (lang_tr in ('A1', 'A2', 'B1', 'B2', 'C1', 'C2'));
