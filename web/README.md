# Masar — web

Student area (S1–S9, FR/AR + RTL) and admin area (AD1–AD8, FR) of Masar Barra, built from the Figma
design "Masar — UI/UX" (page "07 · Web app — all actors"). Task FE-01. Read `AGENTS.md` and the team plan first.

## Run

```bash
cd web
npm install
npm run dev            # http://localhost:3000 → redirects to /fr
```

No environment variable is needed to try it: data comes from `mocks/*.json` and sign-in falls back to a mock
when the Supabase keys are empty. Before a PR:

```bash
npm run lint && npm run typecheck && npm run build
```

## Stack

| Concern | Choice |
|---|---|
| Framework | Next.js 16 (App Router, Turbopack, Cache Components), React 19, TypeScript strict |
| Styling | Tailwind 4 — design tokens (colours, type scale, glass and glow shadows, motion) are CSS variables in `app/globals.css` |
| i18n | `next-intl` 4 — `messages/fr.json` (default) and `messages/ar.json` (`dir="rtl"`); keys type-checked against `fr.json` |
| Fonts | Montserrat + Inter (Latin), Cairo + Noto Sans Arabic (Arabic) |
| Data | `lib/api.ts` typed client for `/api/v1` (plan §9), mock-first while `NEXT_PUBLIC_USE_MOCKS` is not `false` |
| Auth | `lib/supabase.ts` — email/password authentication |

## Structure

```
app/[locale]/                       thin routes: set the locale, render a feature page inside <Suspense>
  (student)/                        landing, sign-in, onboarding, (app)/ signed-in student area
  admin/                            AD1–AD8 (French only, /ar/admin redirects to /fr/admin)
features/<name>/                    landing, auth, onboarding, dashboard, programmes, application,
  components/  index.ts             agencies, plans, profile, admin — each exports its pages from index.ts
components/layout/                  app shell (sidebar + mobile drawer), page header, student/admin layouts
components/shared/                  icon, button, badge/card/ring/progress, form fields, dialog, brand
lib/                                api.ts, api-types.ts, format.ts, supabase.ts, plan.ts
messages/  mocks/  i18n/  proxy.ts
```

## Notes for the team

- `components/ui/` stays reserved for shadcn (not installed yet); the Figma kit lives in `components/shared/`.
- `lib/api-types.ts` is hand-written from plan §9 until the API exists — replace it with `npm run gen:api` output.
- `DEMO_MODE`: **Offres → Demander Premium** sets a cookie that unlocks the agency recommender instantly
  (`features/plans/actions.ts`). The real plan check stays server-side in the API (rule R9).
- Mock data is French and synthetic; in Arabic the UI is translated and API data will follow `Accept-Language`.
- Wiring the API: set `NEXT_PUBLIC_USE_MOCKS=false`, `NEXT_PUBLIC_API_URL`, and pass the Supabase JWT to `api.*`.
