# API setup

The FastAPI application starts from `app.main:app`. Its public liveness endpoint is `/health` (Railway) and `/api/v1/health`; API routes use the `/api/v1` prefix. OpenAPI is available at `/openapi.json` and Swagger UI at `/docs`.

## Local run

1. Copy the root `.env.example` to `api/.env` and set `SUPABASE_URL` and `DATABASE_URL`. `SUPABASE_JWT_SECRET` is only needed for legacy HS256 projects; asymmetric signing keys are verified against Supabase JWKS.
2. Create a Python 3.12 virtual environment and install `requirements-dev.txt`.
3. Start Redis with `docker compose up -d redis`.
4. From `api/`, run `uvicorn app.main:app --reload --port 8000`.

Run the extraction worker from `api/` with `python -m app.jobs.worker`. Configure a private Supabase Storage bucket named `cv`, `SUPABASE_SERVICE_KEY`, and `REDIS_URL`. Signed URLs expire within 10 minutes. Set `FX_API_URL` to an endpoint returning either `{"rate_dzd": 150.0}` or an EUR-based `{"base":"EUR","rates":{"DZD":150.0}}` payload; `FX_RATE_TYPE` may be `official` or `market`. Schedule `python -m app.jobs.fx_daily` once per day. A failed fetch leaves the last stored rate intact.

Apply `db/migrations/001_init.sql`, `db/migrations/002_enable_rls.sql`, `db/migrations/003_documents_program_link.sql`, and `db/migrations/004_profile_languages.sql` to the Supabase project before using database-backed features. The API reads a user's `role` and `plan` from `public.users`; users without a row are treated as `student` on the `free` plan while onboarding.

BE-06 document uploads use the private `documents` bucket and the AI-04 worker contract in `app.ai.check_document`. Configure `EMAIL_API_URL`, `EMAIL_API_KEY`, `EMAIL_FROM`, and `CRON_SECRET` for deadline mail; the mail endpoint accepts a bearer token and `{from,to,subject,text}` JSON. Schedule `POST /api/v1/internal/jobs/daily` with `X-Cron-Secret` once per day.

## Deployment setup

Run `docker compose up --build` after copying `.env.example` to `api/.env` for the local API, RQ worker, and Redis. The API listens on port 8000; `/health` is liveness and `/ready` checks Postgres and Redis.

For Railway, deploy two services from the repository root using `api/Dockerfile`: the API keeps the default start command, and the worker start command is `python -m app.jobs.worker`. Attach a private Redis service to both. Set `DEMO_MODE=false`, `CORS_ORIGINS` to the exact Vercel origin, and all API credentials in Railway variables; do not use `.env` files in production. Configure `/health` as the Railway liveness check.

Create Railway cron jobs in `Africa/Algiers`: daily at 06:00 POST `/api/v1/internal/jobs/daily`, monthly POST `/api/v1/internal/jobs/monthly`, both with `X-Cron-Secret`. Keep Supabase's managed daily backups enabled for the production database. For an additional encrypted export, schedule `api/scripts/backup_database.sh` on a protected runner with `pg_dump`, `gpg`, `DATABASE_URL`, and `BACKUP_ENCRYPTION_KEY_FILE`; store `BACKUP_DIR` on encrypted persistent storage and define retention in that storage provider.

For Vercel, create or select the web project and set its Root Directory to `web`. Configure `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, and `NEXT_PUBLIC_API_URL` in that Vercel project. Account creation and deployment remain dashboard steps.
