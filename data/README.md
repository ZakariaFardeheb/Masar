# `data/` — Masar Barra seed and demo data (DD-01 … DD-09)

Prepared 20 Nov 2026 by Data & Design. Everything here is either **sourced public information** (programmes, fees, costs, rules) or **clearly fictional** (people, CVs, documents, agencies). Run the checks before every PR:

```bash
python data/tools/validate.py      # 0 errors required; writes data/demo_check.md
```

## Files

| File | Task | Rows | What it is |
|---|---|---|---|
| `vocab.md` | DD-01 | — | Shared codes (streams, levels, doc types…). Post it in the team chat; AI-02/AI-06 schemas and FE dropdowns use the same values. |
| `programmes.csv` | DD-02/03 | 51 | Master catalogue: 50 seed programmes (FR 25, DE 15, TR 10) in 10 cities + 1 week-47-only row (Grenoble). Every row has its programme page in `source_url`. |
| `programmes_week_47.xlsx` / `.pdf` | DD-03 | 51 | Weekly offers file for the import demo: 49 unchanged rows (→ `skip`), 1 update (FR08), 1 new programme in a new city (FR26 Grenoble). French human headers on purpose. |
| `programmes_week_48.xlsx` | DD-03 | 51 | "Later file": 3 deadlines changed (DE01, DE02, TR05). **Synthetic test values** — never publish outside the demo. |
| `countries.csv` | DD-05 | 3 | Procedure, visa summary, proof-of-funds rule with source. |
| `costs_fallback.csv` | DD-05 | 96 | Housing + living per city (10 cities × 3 scenarios) and visa/flight/startup/insurance per country. `origin=seed`; `amount_basis` says sourced vs estimated. |
| `trusted_sources.csv` | DD-05 | 21 | Whitelist for the AI cost research (student housing, renting, insurance). |
| `doc_requirements.csv` | DD-04 | 57 | Checklists: 3 countries × 2 level groups; `levels` = `L1` or `L3;M1;M2` — the seed expands one row per level. |
| `wilayas.csv` | DD-08 | 69 | Wilayas with FR/AR names and chef-lieu coordinates (R6 "centroid"). |
| `communes.csv` | DD-08 | 1 541 | Communes with wilaya, daïra, coordinates — for the sign-up dropdown and R6 "same commune". |
| `agencies.json` | DD-07 | 15 | Fictional agencies: services + prices, 7 signals with evidence, outcomes, ad texts. |
| `profiles.json` | DD-06 | 5 | Sample students (Amine, Sara, Nassim, Nour, Mehdi) + expected behaviour. |
| `sample_cvs/` | DD-06 | 12 | 10 CVs (PDF FR/EN/AR, 1 DOCX, 1 phone photo), Amine's bac transcript, `expected.json` (ground truth for AI-02). |
| `sample_docs/` | DD-09 | 4 × (PDF+JPG) | Passport OK, passport expiring too early, transcript with name mismatch, bac certificate + `expected_checks.json` (AI-04). |
| `sample_letters/` | DD-09 | 3 × (PDF+TXT) | Weak / average / strong letters for Sara → FR08 + `expected_reviews.json` (AI-05). |
| `demo_check.md` | — | — | Generated: matching and cost results for the 5 personas with the R2/R3 reference implementation. |
| `tools/` | — | — | Generators (`build_*.py`), `validate.py`, `check_urls.py`, `fetch.py`. Edit the generator, then re-run it — never hand-edit generated files. |

Rebuild everything:

```bash
cd data/tools
python build_programmes.py && python build_week_files.py && python build_reference.py
python build_cvs.py && python build_docs.py && python build_agencies_profiles.py && python validate.py
```

`build_week_files.py`, `build_cvs.py` and `build_docs.py` print PDFs with Chrome headless (path set at the top of each script).

## How values were chosen

- **Programmes.** France: university programme pages; Germany: DAAD International Programmes database (DAAD id in `notes`) + programme pages; Türkiye: official 2026-27 fee tables of METU, Bilkent and Boğaziçi. All 47 source URLs answered HTTP 200 on 20 Nov 2026 (Lyon 2 and HU Berlin show a bot check to scripts but open in a browser).
- **French tuition** = 2026-27 differentiated fee (2 902 € licence / 3 950 € master, Université Paris Cité page, which also says all non-EU students are liable in 2027-28) + CVEC 105 €. Sorbonne, Lille and Grenoble exempted non-EU students in 2026-27; their 2027-28 decision is not published, so the full fee is shown and noted.
- **Deadlines.** France: Études en France non-DAP deadline **22 Dec 2026** (extended from 30 Nov on 9 Nov 2026); DAP (first-year licence) **15 Dec 2026** — single press source, marked `projected`. Germany: DAAD dates for winter 2027/28, `projected` where the page only gives a recurring window. Türkiye: 2026 windows + 1 year, `projected`.
- **`min_avg`** is almost never published on the Algerian /20 scale → estimated by selectivity (11 open · 12-13 selective · 14 very selective), flagged `estimated`.
- **Costs** (fallback only — the AI research replaces housing/insurance per city): Studapart S1 2026 barometer (colocation and studio rents), CROUS 2026-27 median room 274 €, WG-Gesucht WS 2026/27 and MLP 2026 reports, METU 2026 cost-of-living page (TRY), METU GSS 1 300 TRY/month. Conversions: ECB 19 Nov 2026 (1 USD = 0.90975 €, 1 TRY = 0.018026 €) and 151 DZD/€ (official, 16 Nov 2026).
- **France proof of funds** is now **877.50 €/month** for visa applications filed since 1 Aug 2026 (was 615 €).
- **Wilayas: 69, not 58.** The 2026 territorial law created 11 wilayas (codes 59-69, decree of May 2026); the 28 Nov 2026 local elections use the 69-wilaya map. Source: geoalgeria 2.4.0 — coordinates © OpenStreetMap contributors (ODbL): keep the attribution in the app credits.

## Demo hooks (see `demo_check.md`)

| Role | Row | What happens |
|---|---|---|
| `update_47` | FR08 Lyon 1 Master Informatique | Seed has the original deadline 30 Nov 2026; week 47 brings the real extension to 22 Dec 2026 → "update" in the review grid. |
| `new_city_47` | FR26 UGA MoSIG, Grenoble | Not in the seed; Grenoble has no cost rows → publishing triggers the AI cost research. |
| `deadline_email` | FR08 | Deadline 22 Dec 2026 → D−14 = 8 Dec 2026. For the live demo BE needs a "today" override in `DEMO_MODE` (no real deadline falls 14 days after demo day). |
| `cheap_amine` | TR01-TR03 METU | Amine's French options are all "over" budget; METU programmes are affordable with chance high. |
| red flags | ag04 (confirmed), ag07 + ag10 (to be found by AI-08) | ag04 shows a warning with evidence to Sara (Oran). ag01 is in her own commune (Bir El Djir). |

## Weekly file → schema mapping (for AI-06)

| Header in file | Field | Value normalisation |
|---|---|---|
| Établissement / Ville / Pays | institution, city, country | France→FR, Allemagne→DE, Turquie→TR |
| Intitulé de la formation | title | — |
| Niveau d'entrée | level | Licence 1→L1, Licence 3→L3, Master 1→M1, Master 2→M2 |
| Langue d'enseignement | language | Français→fr, Anglais→en, Allemand→de, Turc→tr |
| Moyenne min. (/20) · Niveau de langue exigé | min_avg · required_lang_level | number · CEFR |
| Filières bac acceptées | eligible_streams | Sciences exp.→sciences, Mathématiques→maths, Techniques maths→tech_maths, Gestion-économie→gestion, Lettres-philo→lettres, Langues étrangères→langues |
| Domaine | field_family | Informatique→computer_science, Ingénierie→engineering, Maths-physique→maths_physics, Biologie-santé→biology_health, Économie-gestion→business_economics |
| Frais de scolarité (€/an) · Frais de dossier (€) | tuition_eur · application_fee_eur | number |
| Date limite · Rentrée · Lien officiel | deadline · intake · source_url | DD/MM/YYYY → ISO |

## Open points for the team

1. **BE:** `student_profiles` has only `lang_fr` / `lang_en`. German- and Turkish-taught programmes (DE05 is taught in German) can't be scored for language → add `lang_de`, `lang_tr` (migration 002) or a `languages jsonb`. Nassim's profile carries `lang_de` to test it.
2. **BE:** cost lookup = city row first, then the country-wide row (`city` empty). `demo_check.md` uses that order.
3. **BE/PL:** "today" override in `DEMO_MODE` for the D−14 email (see above).
4. **PL:** team plan §9 example uses "Sara BENALI"; the data uses **Sara BELKACEM** everywhere (the name-mismatch demo is hers). Team plan says 58 wilayas → 69.
5. **AI:** trusted sources checked 20 Nov 2026: 17/21 answer directly; ameli.fr, hepsiemlak.com and sahibinden.com show a bot check to scripts and housinganywhere.com returns 404 at its root — fine through a search API, but don't scrape them directly.
6. **AI:** `expected.json` uses `null` for anything a document does not state; self-described levels without CEFR ("courant") are `null` on purpose.
7. **Everyone:** re-check before the pitch the facts marked `projected` / `estimated`, starting with the French DAP deadline and 2027-28 university fee decisions.
