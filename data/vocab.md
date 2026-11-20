# Masar Barra — shared data vocabulary (DD-01)

> Every code below must be **identical** in the seed files, the AI extraction and import schemas (AI-02, AI-06), the API and the front-end dropdowns.
> † = fixed by a SQL `check` constraint in `db/migrations/001_init.sql` (team plan §8). Do not change without a migration.
> Version 1.0 · 20 Nov 2026 · owner: DD

## Formats

| Thing | Format |
|---|---|
| Dates | `YYYY-MM-DD` (UTC in the DB, Africa/Algiers for display) |
| Intake | `YYYY-MM` (e.g. `2027-09`) |
| Money | EUR with 2 decimals for programme and cost data; DZD (integer) only for student budgets and agency prices |
| Lists inside CSV cells | `;`-separated, no spaces (e.g. `maths;tech_maths;sciences`) |
| Files | UTF-8, comma delimiter, header row |
| Demo day | `2026-11-22` (used by `tools/validate.py`: every deadline must be after it) |

## Codes

| Concept | Codes |
|---|---|
| Countries | `FR` France · `DE` Germany · `TR` Türkiye |
| Programme level † | `L1` (first year of a bachelor/licence) · `L3` (entry into the last licence year) · `M1` (master, first year) · `M2` (master, second year) |
| Student level † | `bac`, `L1`, `L2`, `L3`, `M1`, `M2` |
| Bac stream | `sciences` Sciences expérimentales · `maths` Mathématiques · `tech_maths` Techniques mathématiques · `gestion` Gestion et économie · `lettres` Lettres et philosophie · `langues` Langues étrangères |
| Language of study † | `fr` · `en` · `de` · `tr` |
| CEFR † | `A1` `A2` `B1` `B2` `C1` `C2` |
| Field family | `computer_science` · `engineering` · `maths_physics` · `biology_health` · `business_economics` · `law_politics` · `languages_humanities` · `architecture_design` |
| Procedure | `campus_france` (FR, "Études en France") · `uni_assist` (DE; also used when the university applies directly) · `direct` (TR, university's own international application) |
| Document type | `passport` · `bac_certificate` · `bac_transcript` · `transcript` · `diploma` · `cv` · `motivation_letter` · `language_certificate` · `birth_certificate` · `id_photo` · `proof_of_funds` · `health_insurance` · `recommendation_letter` · `vpd` (uni-assist preliminary review, DE) |
| Cost category † | `housing` · `living` · `insurance` · `visa` · `flight` · `startup` |
| Scenario † | `budget` · `standard` · `comfortable` |
| Period † | `month` · `year` · `once` |
| Trusted source kind † | `renting` · `student_housing` · `insurance` |
| Agency service † | `orientation` · `full_file` · `visa_file` · `housing` |
| Agency signal † | `rc_verified` · `physical_office` · `written_contract` · `refund_policy` · `published_prices` · `verified_outcomes` · `no_misleading_ads` |
| Signal status † | `ok` · `warning` · `missing` |
| Basis flags (seed only) | `min_avg_basis`: `stated` · `estimated` — `deadline_basis`: `published` · `projected` — `amount_basis` (costs): `sourced` · `estimated` |
| Demo roles (seed only) | `update_47` · `new_city_47` · `lowchance_sara` · `top_sara` · `cheap_amine` · `deadline_email` |

## Field families → keywords (for `matching_config.field_families`)

| Family | Keywords (FR / EN / AR) |
|---|---|
| `computer_science` | informatique, computer science, data science, intelligence artificielle, software, cybersécurité, réseaux, bioinformatique, إعلام آلي |
| `engineering` | génie, ingénierie, electrical, electronics, mechanical, automotive, robotics, civil, communications, microelectronics, هندسة |
| `maths_physics` | mathématiques, maths, physique, statistics, computational sciences, رياضيات |
| `biology_health` | biologie, sciences de la vie, bioinformatics, molecular biology, génétique, santé, علوم الطبيعة والحياة |
| `business_economics` | économie, gestion, management, business administration, finance, اقتصاد, تسيير |
| `law_politics` | droit, law, sciences politiques, حقوق |
| `languages_humanities` | lettres, langues, linguistique, histoire, آداب |
| `architecture_design` | architecture, design, urbanisme, هندسة معمارية |

## Wilayas

Algeria has **69 wilayas** since the 2026 territorial law (11 new wilayas, codes 59–69; names and chefs-lieux fixed by decree in May 2026; local elections of 28 Nov 2026 held on the 69-wilaya map). `wilayas.csv` therefore has 69 rows, not the 58 written in team plan v1.0. `lat`/`lng` are the coordinates of the wilaya capital (chef-lieu) and are used as the "centroid" in rule R6.

Source: geoalgeria 2.4.0 (MIT code; coordinates derived from OpenStreetMap, © OpenStreetMap contributors, ODbL). Keep this attribution in the app's credits.
