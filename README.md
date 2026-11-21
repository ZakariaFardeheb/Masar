# Masar Barra

Masar Barra guides Algerian students from profile setup through programme matching, first-year costs in DZD, application preparation, and deadline tracking. Administrators maintain the programme catalogue and supporting cost, exchange-rate, checklist, and agency data.

## Repository layout

- `web/` — Next.js student and admin experience.
- `api/` — FastAPI service and background jobs.
- `db/` — database migrations and seed scripts.
- `data/` — synthetic seed data and demo files only.
- `design/` — screen references and design tokens.
- `docs/` — product and implementation plan.
- `masar_barra_team_plan.pdf` — supplied project plan.

## Local configuration

From the repository root, start the Next.js frontend with:

```bash
npm run dev
```

Alternatively, run it from the frontend directory:

```bash
cd web
npm install
npm run dev
```

Copy the role-specific template into the matching environment file:

```bash
cp web/.env.example web/.env.local
cp api/.env.example api/.env
```

Fill `web/.env.local` and `api/.env` with local credentials before running the applications.

Start the backend from the repository root with:

```bash
npm run dev:api
```

Or run Uvicorn directly from `api/`:

```bash
cd api
uvicorn app.main:app --reload --port 8000
```

Environment files must stay untracked. The `.env.example` templates are safe to commit because they contain variable names and placeholders only. Never commit `.env`, `.env.local`, API keys, service-role keys, JWT secrets, or real student documents.

The full feature scope, API contract, business rules, and implementation workflow are defined in the team plan.
