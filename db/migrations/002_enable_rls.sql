-- Masar Barra — 002_enable_rls.sql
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