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

Copy `.env.example` into the relevant app environment files (`web/.env.local` and `api/.env`) and fill in local credentials. Environment files are ignored by Git; never commit secrets or real student documents.

The full feature scope, API contract, business rules, and implementation workflow are defined in the team plan.
