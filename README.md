# Masar Barra

Masar Barra guides Algerian students from profile setup through programme matching, first-year costs in DZD, application preparation, and deadline tracking. Administrators maintain the programme catalogue and supporting cost, exchange-rate, checklist, and agency data.

## Repository layout

- `web/` — Next.js student and admin experience.
- `api/` — FastAPI service and background jobs.
- `db/` — database migrations and seed scripts.
- `data/` — synthetic seed data and demo files only.
- `brand/` — master brand identity assets, logos, color palette, and typography.
- `design/` — screen references and design tokens.
- `docs/` — product and implementation plan.
- `masar_barra_team_plan.pdf` — supplied project plan.

## Local configuration

Copy the role-specific template into the matching environment file:

```bash
cp web/.env.example web/.env.local
cp api/.env.example api/.env
```

Fill `web/.env.local` and `api/.env` with local credentials before running the applications.

Environment files must stay untracked. The `.env.example` templates are safe to commit because they contain variable names and placeholders only. Never commit `.env`, `.env.local`, API keys, service-role keys, JWT secrets, or real student documents.

The full feature scope, API contract, business rules, and implementation workflow are defined in the team plan.
