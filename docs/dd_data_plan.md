# DD — Data implementation plan

> Owner: Data and design (`DD`) · Based on Team Plan v1.0 (§8 schema, §9 payloads, §10 repo, §11 backlog, §12 demo)
> Scope of this file: the **data** half of DD (DD-01 templates, DD-02…DD-09). Design tasks (DD-01 visuals, DD-10, DD-11) are only scheduled here.

---

## 1. What you deliver and who waits for it

Your files feed the seed script, the AI evals and the demo. Order your work by **who is blocked**, not by task number.

| Deliverable | Unblocks | Needed by | Backlog slot |
|---|---|---|---|
| `data/vocab.md` (shared codes) | everyone (BE seed, AI schemas, FE dropdowns) | **H2** | DD-01 |
| `data/wilayas.csv` | FE-02 sign-up dropdown, agencies FK | **H5** | DD-08 (moved earlier: 30 min job) |
| 3 CVs + `expected.json` | AI-02 CV extraction (**critical path**) | **H5** | DD-06 |
| 25 programmes + `countries.csv` | BE-04 matching | **H8** | DD-02 |
| 10 CVs, bac transcript, `profiles.json` | AI-02 eval, BE-04 tests | **H8** | DD-06 |
| Costs for the cities of those 25 programmes + country-wide items | BE-05 cost calculator | **H11** | DD-05 (first half) |
| 50 programmes, `programmes_week_47.xlsx/.pdf`, `week_48.xlsx` | AI-06 import, demo step 7 | H14 | DD-03 |
| `doc_requirements.csv` | BE-06 checklist | H14 | DD-04 |
| `trusted_sources.csv`, rest of costs | AI-07 cost research | H14 | DD-05 |
| Sample documents + 3 letters | AI-04 (H20), AI-05 (H22) | H20 | DD-09 |
| `agencies.json` | BE-09 (H28), AI-08 (H32) | H22 | DD-07 |

> **Tell PL at H0:** DD-06, DD-02 and DD-10 all sit in H2–H8. Data comes first (it is on the critical path); mock-ups are split by when FE needs them (see §6).

---

## 2. Step 0 (H0–H2): folder, vocabulary, templates

### 2.1 Folder (matches §10.1)

```
data/
├── vocab.md                    # the shared codes, posted in the team chat
├── countries.csv
├── programmes.csv              # master file: source for the seed AND the weekly files
├── programmes_week_47.xlsx     # generated
├── programmes_week_47.pdf      # generated
├── programmes_week_48.xlsx     # generated (changed deadlines)
├── costs_fallback.csv
├── trusted_sources.csv
├── doc_requirements.csv
├── wilayas.csv
├── agencies.json
├── profiles.json               # 5 sample students
├── sample_cvs/                 # 10 CVs + bac transcript + expected.json
├── sample_docs/                # passport_ok, passport_expiring, transcript_name_mismatch, bac_certificate
├── sample_letters/             # weak, average, strong (+ expected notes)
└── tools/
    ├── validate.py             # run before every PR
    └── build_week_files.py     # programmes.csv → week_47 xlsx/pdf, week_48 xlsx
```

Branch `dd/DD-01-templates`, commits `DD-01: …` (§10.3).

### 2.2 Shared vocabulary (`data/vocab.md`), the most important thing you ship today

Every code below must be **identical** in the seed, the profile extraction schema (AI-02), the import validator (AI-06) and the FE dropdowns. Values marked † are fixed by the SQL `check` constraints in §8; do not change them.

| Concept | Codes |
|---|---|
| Countries | `FR`, `DE`, `TR` |
| Programme level † | `L1`, `L3`, `M1`, `M2` |
| Student level † | `bac`, `L1`, `L2`, `L3`, `M1`, `M2` |
| Bac stream | `sciences` (Sciences expérimentales), `maths` (Mathématiques), `tech_maths` (Techniques mathématiques), `gestion` (Gestion et économie), `lettres` (Lettres et philosophie), `langues` (Langues étrangères) |
| Language of study † | `fr`, `en`, `de`, `tr` |
| CEFR † | `A1` `A2` `B1` `B2` `C1` `C2` |
| Field family | `computer_science`, `engineering`, `maths_physics`, `biology_health`, `business_economics`, `law_politics`, `languages_humanities`, `architecture_design` (+ keyword list per family for `matching_config.field_families`) |
| Procedure | `campus_france` (FR), `uni_assist` (DE), `direct` (TR) |
| Document type | `passport`, `bac_certificate`, `bac_transcript`, `transcript`, `diploma`, `cv`, `motivation_letter`, `language_certificate`, `birth_certificate`, `id_photo`, `proof_of_funds`, `health_insurance` |
| Cost category † | `housing`, `living`, `insurance`, `visa`, `flight`, `startup` |
| Scenario † / period † | `budget` `standard` `comfortable` / `month` `year` `once` |
| Trusted source kind † | `renting`, `student_housing`, `insurance` |
| Agency service † | `orientation`, `full_file`, `visa_file`, `housing` |
| Agency signal † | `rc_verified`, `physical_office`, `written_contract`, `refund_policy`, `published_prices`, `verified_outcomes`, `no_misleading_ads` |

Conventions: dates `YYYY-MM-DD`, intake `YYYY-MM`, money in EUR with 2 decimals (DZD only for agency prices and student budgets), lists in CSV are `;`-separated, UTF-8, comma delimiter.

### 2.3 Templates: exact headers

Columns follow the §8 tables. Extra columns (`notes`, `*_basis`, `demo_role`) are for us and are ignored by the seed.

**`countries.csv`**
`code,name_fr,name_ar,procedure,visa_requirements,financial_proof_rule,source_url,updated_at`

**`programmes.csv`**
`program_key,institution,institution_type,country,city,title,level,language,min_avg,min_avg_basis,required_lang_level,eligible_streams,field_family,tuition_eur,application_fee_eur,deadline,deadline_basis,intake,source_url,verified_at,in_seed,demo_role,notes`
- `min_avg_basis`: `stated` (the programme publishes it) or `estimated` (see §3.2).
- `deadline_basis`: `published` (2027 date found) or `projected` (last year's date + 1 year).
- `in_seed`: `y` = loaded by `seed.py`; `n` = only appears in the weekly file (the "new" row).
- `demo_role`: blank, or one of the tags in §3.4.

**`costs_fallback.csv`**
`country_code,city,category,scenario,period,amount_eur,amount_min,amount_max,sample_size,source_urls,notes` (`city` empty = country-wide)

**`trusted_sources.csv`**
`domain,kind,country_code,city,active,why`

**`doc_requirements.csv`**
`country_code,procedure,levels,doc_type,translation_needed,notes,source_url` (`levels` = `L1;L3` or `M1;M2`; the seed expands one row per level)

**`wilayas.csv`**
`code,name_fr,name_ar,lat,lng` (lat/lng = the wilaya capital, used as the "centroid" in R6)

**`profiles.json`**: 5 objects shaped like `users` + `student_profiles` (§8) + `expected` notes for BE-04 tests.

**`agencies.json`**: one object per agency:
```json
{ "key": "ag01", "name": "Horizon Études (fictive)", "wilaya_code": 31, "commune": "Bir El Djir",
  "lat": 35.72, "lng": -0.56, "countries": ["FR"], "rc_number": "FICTIF-31-0001", "rc_verified": true,
  "contacts": {"phone": "0550 00 00 01", "email": "contact@horizon.example.com"},
  "ad_texts": ["…"],
  "services": [{"service": "full_file", "price_dzd": 180000, "published": true}],
  "signals": [{"signal": "rc_verified", "status": "ok", "evidence_url": "https://example.com/rc/ag01", "note": ""}],
  "outcomes": {"accepted": 31, "rejected": 11, "year": 2026, "country_code": "FR"} }
```
(The seed expands `outcomes` counts into one `agency_outcomes` row per student.)

### 2.4 `tools/validate.py`: write it now, it saves you hours later

It reads every file and fails loudly on:
- a code not in the vocabulary, or a missing required column or value;
- `deadline` not after demo day; `verified_at` in the future; `source_url` empty;
- `min_avg` outside 0–20; `tuition_eur` < 0; CEFR not valid;
- more than 10 seed cities; a seed city without `housing` and `living` rows for all 3 scenarios; the `new_city_47` city **having** costs (it must not, so research triggers);
- a country without `visa`, `flight`, `startup` and `insurance` rows;
- the demo constraints of §3.4 (e.g. Sara's top programme cost × 1.3 ≤ her budget).

Run it before every PR: `python data/tools/validate.py`.

### 2.5 Also in H0–H2 (design, 20 min time box)

Give FE a palette and two fonts so FE-01 can start (e.g. navy `#0b3b66` + orange `#f4a259` from the plan PDF; Latin: Inter, Arabic: IBM Plex Sans Arabic or Cairo, all on Google Fonts). Logo can wait until H14–H20.

---

## 3. Programmes (DD-02 → DD-03)

### 3.1 Distribution (50 seed programmes, ≤ 10 cities)

| Country | Programmes | Cities (example) | Language mix |
|---|---|---|---|
| FR | 25 | Paris, Lyon, Toulouse, Montpellier, Lille | mostly `fr`, 2–3 `en` masters |
| DE | 15 | Berlin, Munich, Aachen | mostly `en` masters, a few `de` |
| TR | 10 | Istanbul, Ankara | `en` and `tr` |

That's 10 cities, the limit for the fallback cost table. Spread the levels: ~15 `L1`, ~10 `L3`, ~20 `M1`, ~5 `M2`. Spread the field families, with computer science and engineering over-represented (that's what the demo profiles look for).

**First 25 by H8:** 13 FR + 7 DE + 5 TR, covering all 10 cities, so BE-04 and BE-05 test across all countries from the start.

### 3.2 Where to find programmes, and how to fill the hard fields

- Sources: the Campus France programme catalogue (FR), the DAAD "International Programmes" database (DE), Study in Türkiye and university pages (TR). Always use the **programme's own page** as `source_url`.
- `tuition_eur`: copy what the page states for non-EU students (France: check whether the university applies differentiated fees or an exemption; Germany: semester contribution × 2, plus tuition where a Land charges it). Never invent; if unclear, write it in `notes`.
- `min_avg` (Algerian /20 scale): almost never published. Use `stated` when it is; otherwise estimate by selectivity, 10 (open) · 12 (selective) · 14 (very selective), and set `min_avg_basis=estimated`. Say so in the pitch if asked.
- `deadline`: in November 2026 many 2027 dates are not out yet. Use last year's date + 1 year and set `deadline_basis=projected`. All deadlines must be **after demo day** (or they get eliminated by R2).
- `eligible_streams`: licence programmes depend on the bac stream (e.g. CS L1 → `maths;sciences;tech_maths`); for masters, list the streams that lead to the required licence.
- `required_lang_level`: the level stated (DELF/TCF, IELTS/TOEFL converted to CEFR, TestDaF/Goethe); default B2 if only "good level" is written, and note it.

### 3.3 Weekly files (DD-03), generated, never hand-edited

`tools/build_week_files.py` reads `programmes.csv` and writes:
- **`programmes_week_47.xlsx`**: all 50 seed rows (the importer marks unchanged rows `skip`) + the `update_47` row with a changed deadline/tuition + the `new_city_47` row (`in_seed=n`) = 51 rows. Use **human headers in French** (e.g. "Établissement", "Date limite") so AI-06's header-mapping call has something real to do.
- **`programmes_week_47.pdf`**: the same 51 rows as a table over several pages (for the PDF import path).
- **`programmes_week_48.xlsx`**: 3 changed deadlines (the "later file").

### 3.4 Demo-driven data constraints (from §12.2: check them with `validate.py`)

| Tag / rule | Why |
|---|---|
| Sara (L3 CS, Oran, FR B1, EN C1, comfortable budget): at least 10 matches, top one in Lyon or Paris with chance `high` | Demo steps 1–2 |
| `lowchance_sara`: a French-taught programme requiring **B2** in her field, so its "Why?" says "French B1 below B2" | Demo step 2 |
| Sara's budget ≥ 1.3 × the cost of her top programme | Agency path card (R3), demo step 6 |
| Amine (bac maths 14.2, low budget): FR programmes go `over` budget, and ≥ 3 cheaper programmes in DE/TR with chance ≥ medium exist | Red alert + suggestions, demo step 3 |
| `update_47`: an existing seed programme Sara follows, with a changed field in week 47 | Review grid "update" |
| `new_city_47`: a new programme in a city **not** in `costs_fallback.csv` (e.g. Grenoble), visible to Sara | Triggers AI cost research, demo step 7 |
| `deadline_email`: one programme Sara follows whose deadline is demo day + 14 | The D−14 email in demo step 5. **Agree with BE at H0** whether that's a dedicated demo row or a "today" override in `DEMO_MODE` |

---

## 4. Costs, sources, checklists (DD-05, DD-04)

### 4.1 `costs_fallback.csv`

- **Per city (10 cities):** `housing` and `living`, 3 scenarios each, `period=month` → 60 rows. Budget = CROUS / Studierendenwerk / state dormitory; standard = shared flat; comfortable = small studio. **Never** luxury.
- **Per country (city empty):** `insurance` (year), `visa` (once; for FR include the Campus France procedure fee and note it), `flight` (once, Algiers → main city, one-way, note the date checked), `startup` (once: deposit, first-month costs) → 3 scenarios × 4 categories × 3 countries = 36 rows.
- Fill `amount_min`/`amount_max`, `sample_size` (how many listings you looked at) and `source_urls` so the UI can show the "range and sources" exactly like the AI results. `origin` is set to `seed` by the loader.
- **By H11:** the 10 cities' housing + living and all country-wide rows (BE-05 needs them). Fine-tune ranges after.

### 4.2 `trusted_sources.csv` (whitelist for AI-07)

3–5 domains per country and kind, student-oriented only, and **check each one opens and lists prices** before adding it. Candidates to verify:

| Country | `student_housing` / `renting` | `insurance` |
|---|---|---|
| FR | CROUS housing site, Studapart, ImmoJeune, La Carte des Colocs | LMDE, HEYME, student insurance comparators |
| DE | Studierendenwerk sites (per city), WG-Gesucht, HousingAnywhere | TK, AOK, Expatrio, Fintiba |
| TR | state dorm (KYK/GSB) pages, private student dorm platforms | insurers offering residence-permit student plans |

Fill `why` (one line) so the admin and the jury see the reasoning.

### 4.3 `doc_requirements.csv`

3 countries × 2 level groups (`L1;L3` and `M1;M2`), about 8–12 documents each, from the official procedure pages (Campus France Algérie, uni-assist / DAAD, Study in Türkiye). Mark `translation_needed=true` where a sworn translation is required. `passport`, `transcript` and `bac_certificate` must be present for every combination (they're the ones the AI checks).

### 4.4 `countries.csv`

Procedure, visa requirements summary, proof-of-funds rule (copy the official amount **with** `source_url` and today's date; the app flags it after 6 months by R8).

---

## 5. Synthetic people and files (DD-06, DD-09, DD-07, DD-08)

**Rule for everything in this section:** invented names, fake contacts (`example.com` emails, `0550 00 00 xx` phones), no real photos (silhouette placeholder), no real person's CV, not even a teammate's.

### 5.1 CVs (DD-06): first 3 by H5, all 10 by H8

| # | Format | Profile | Tests |
|---|---|---|---|
| 1 | PDF, FR | **Sara** (L3 CS, Oran) | the demo file; clean layout |
| 2 | PDF, FR | M1 engineering, Constantine | yearly averages table |
| 3 | DOCX, FR | L2 biology | "en cours" level → `to_confirm` |
| 4 | PDF, FR | bac 2025 only, short CV | many fields `missing` |
| 5 | PDF, EN | M2 business | English CV, IELTS score → CEFR |
| 6 | PDF, AR | L3 law | Arabic extraction |
| 7 | PDF, AR | bac + L1 maths | Arabic + mixed digits |
| 8 | PDF, FR, two-column design | L3 architecture | messy layout |
| 9 | **photo** (JPG of the printed PDF) | L3 CS | vision path (only used if AI-00 confirms vision) |
| 10 | PDF, FR | no language certificate | language must be `missing`, **not invented** |
| + | bac transcript (relevé de notes) | **Amine** (maths, 14.2, Sétif) | US-03 transcript path |

Make them in Word/Canva → export PDF. `sample_cvs/expected.json`, one entry per file with **every** R1 academic field, `null` where the CV doesn't say it (that is what catches hallucinations in the eval):

```json
{ "file": "cv_01_sara.pdf", "doc_kind": "cv",
  "expected": { "bac_year": 2023, "bac_stream": "maths", "bac_avg": 15.10, "level": "L3",
                "major": "informatique", "institution": "Université d'Oran 1 (fictive)",
                "yearly_avgs": [{"year": "L1", "avg": 13.2}, {"year": "L2", "avg": 13.8}],
                "lang_fr": "B1", "lang_en": "C1" } }
```

### 5.2 `profiles.json`: 5 sample students (by H8)

Amine and Sara (as in §2.3 of the plan) + 3 profiles that hit the edges of R2: a `lettres` student (eliminated from most science programmes), a strong profile with C1 German (high chances in DE), and a low-average student (mostly low bands). For each, write an `expected` note: e.g. "top 3 includes Lyon M1 Data Science, high". BE-04 turns these into tests.

### 5.3 Sample documents and letters (DD-09, H14–H20)

- `passport_ok`, `passport_expiring` (expiry **before deadline + 6 months**, not necessarily already expired), `transcript_name_mismatch` (passport **BELKACEM**, transcript **BELKASSEM**), `bac_certificate`.
- Make them **simplified mock-ups with a visible "SPECIMEN — FICTIF" watermark**. Don't reproduce the real Algerian passport design. Include the fields the checker reads: name, birth date, number, expiry (a fake MRZ line helps extraction).
- Use the same family name for Sara everywhere (profile, CV, documents), e.g. **Sara BELKACEM**, so the mismatch demo is hers. *(§9's example uses "Sara BENALI"; ask PL to align it.)*
- 3 motivation letters (weak / average / strong) for Sara's top programme, in French, ~300 words, + a short note of what a good review should say about each (for AI-05).

### 5.4 Agencies (DD-07, H14–H22)

15 fictional agencies, names ending "(fictive)":
- **Wilayas:** 4 in Oran, 4 in Algiers, 2 in Constantine, 1 each in Sétif, Tlemcen, Annaba, Béjaïa, Blida → Sara (Oran) gets same-commune, same-wilaya and far cases.
- **Coverage:** ≥ 8 cover FR + `full_file` (the demo filter); others DE/TR.
- **Prices:** spread around a median (e.g. full_file 120k–320k DZD) so "−10% vs median" and "+40%" both appear; 2 agencies with `published=false` prices.
- **Trust spread:** 3 high (≥ 80), most mid, **2 below 40** (hidden by default → "hidden_low_trust: 2").
- **Outcomes:** most with 20–60 students; **2 with fewer than 5** (success rate hidden by S-64).
- **Red flags:** 3 agencies with planted misleading ad texts (e.g. "Visa garanti à 100 %", "Admission assurée sans dossier", "Partenaire officiel de Campus France"). For **one** of them, also seed a confirmed `no_misleading_ads = warning` signal with evidence, so the demo works even if AI-08 is cut (cut order #1).
- Evidence URLs: `https://example.com/...` placeholders. Never the word "fraud" anywhere (S-68).

### 5.5 Wilayas (DD-08), done in H0–H2

58 rows: code, French and Arabic name, capital-city lat/lng, from a public open dataset (e.g. GeoNames or an open Algeria wilayas/communes repo); note the source in `vocab.md`. Check whether the 2025 territorial reform (new wilayas) is in force and decide with PL; 58 is fine for the MVP. If the dataset also has communes, ship `communes.csv` too: FE needs it for S-01 and R6 uses the same commune.

---

## 6. Your 48-hour schedule

| Slot | Data | Design |
|---|---|---|
| H0–H2 | Folder, `vocab.md` (post in chat), templates, `validate.py` skeleton, **wilayas** | Palette + fonts to FE (20 min) |
| H2–H5 | CVs 1–3 + `expected.json`, `countries.csv` | — |
| H5–H8 | **25 programmes**, CVs 4–10, bac transcript, `profiles.json` | S3 review-screen sketch (30 min, FE-03 starts H8) |
| H8–H11 | Costs: 10 cities + country-wide rows | — |
| H11–H14 | Programmes 26–50, `build_week_files.py`, doc requirements, trusted sources | — |
| H14–H20 | Sleep (≥ 4 h); sample documents + letters | S4, S5 sketches (FE-05 starts H20), logo |
| H20–H22 | Agencies | — |
| H22–H34 | Data fixes from BE/AI feedback, demo data checks with PL | S8 sketch (FE-09 starts H32), UI polish with FE |
| H34–H40 | Freeze data, snapshot the demo DB with BE | DD-11 slides |

---

## 7. Definition of done for each data file

1. Passes `python data/tools/validate.py`.
2. Every fact has a `source_url` and a date (R8); every person, agency and document is synthetic.
3. Loaded by `seed.py` on the dev Supabase without errors (pair with BE on the first load, then it's yours).
4. The consumer task (table §1) confirms it works for them.
5. Merged into `main` via `dd/DD-xx-…` PR, task ticked in §11.2.

## 8. Things to agree in the first hour

| With | Question |
|---|---|
| BE | Who writes `db/seed/seed.py`? (Suggest: DD writes it, since it just loads these files; BE reviews.) |
| BE | Deadline-email demo: dedicated demo programme, or "today" override in `DEMO_MODE`? |
| BE | Cost lookup order: city row first, then country-wide row (`city` empty)? |
| AI | Are the vocab codes the enum values in the extraction and import schemas? |
| FE | Do you want `communes.csv` and Arabic names for the dropdowns? |
| PL | Sara's surname (BELKACEM) to align §9; 58 vs new wilayas. |
