"""Validates every seed file and checks the demo constraints. Run before every PR:  python data/tools/validate.py
Exit code 1 if any ERROR. Writes data/demo_check.md (matching + cost results for the demo personas).

The R2 (matching) and R3 (cost) functions below are a small REFERENCE implementation of the team plan rules,
so BE-04 / BE-05 can compare their numbers with ours on the same seed.
"""
import csv, json, os, sys, datetime as dt
from openpyxl import load_workbook

D = os.path.join(os.path.dirname(__file__), "..")
DEMO_DAY = dt.date(2026, 11, 22)
FX = 151.0  # official EUR→DZD used for the seed (market study, 16 Nov 2026)
CEFR = ["A1", "A2", "B1", "B2", "C1", "C2"]
V = {"country": {"FR", "DE", "TR"}, "plevel": {"L1", "L3", "M1", "M2"}, "slevel": {"bac", "L1", "L2", "L3", "M1", "M2"},
     "stream": {"sciences", "maths", "tech_maths", "gestion", "lettres", "langues"}, "lang": {"fr", "en", "de", "tr"},
     "family": {"computer_science", "engineering", "maths_physics", "biology_health", "business_economics", "law_politics", "languages_humanities", "architecture_design"},
     "proc": {"campus_france", "uni_assist", "direct"},
     "doc": {"passport", "bac_certificate", "bac_transcript", "transcript", "diploma", "cv", "motivation_letter", "language_certificate", "birth_certificate",
             "id_photo", "proof_of_funds", "health_insurance", "recommendation_letter", "vpd"},
     "cat": {"housing", "living", "insurance", "visa", "flight", "startup"}, "scen": {"budget", "standard", "comfortable"}, "per": {"month", "year", "once"},
     "kind": {"renting", "student_housing", "insurance"}, "service": {"orientation", "full_file", "visa_file", "housing"},
     "signal": {"rc_verified", "physical_office", "written_contract", "refund_policy", "published_prices", "verified_outcomes", "no_misleading_ads"},
     "sstatus": {"ok", "warning", "missing"}}
ERR, WARN = [], []
def err(m): ERR.append(m)
def warn(m): WARN.append(m)
def rd(name): return list(csv.DictReader(open(os.path.join(D, name), encoding="utf-8")))
def js(name): return json.load(open(os.path.join(D, name), encoding="utf-8"))["items"]

# ------------------------------------------------------------------ files
P, C, W = rd("programmes.csv"), rd("costs_fallback.csv"), rd("wilayas.csv")
CO, TS, DR = rd("countries.csv"), rd("trusted_sources.csv"), rd("doc_requirements.csv")
AG, PR = js("agencies.json"), js("profiles.json")

keys = set()
for r in P:
    k = r["program_key"]
    if k in keys: err(f"programmes: duplicate key {k}")
    keys.add(k)
    for f, s in [("country", "country"), ("level", "plevel"), ("language", "lang"), ("field_family", "family")]:
        if r[f] not in V[s]: err(f"programmes {k}: bad {f} '{r[f]}'")
    if r["required_lang_level"] not in CEFR: err(f"programmes {k}: bad CEFR {r['required_lang_level']}")
    for s in r["eligible_streams"].split(";"):
        if s not in V["stream"]: err(f"programmes {k}: bad stream '{s}'")
    if not 0 <= float(r["min_avg"]) <= 20: err(f"programmes {k}: min_avg out of range")
    if float(r["tuition_eur"]) < 0: err(f"programmes {k}: negative tuition")
    if not r["source_url"].startswith("http"): err(f"programmes {k}: missing source_url")
    if dt.date.fromisoformat(r["deadline"]) <= DEMO_DAY: err(f"programmes {k}: deadline {r['deadline']} not after demo day")
    if dt.date.fromisoformat(r["verified_at"]) > dt.date.today(): err(f"programmes {k}: verified_at in the future")
    if r["min_avg_basis"] not in ("stated", "estimated") or r["deadline_basis"] not in ("published", "projected"): err(f"programmes {k}: bad basis flag")
seed = [r for r in P if r["in_seed"] == "y"]
cities = {(r["country"], r["city"]) for r in seed}
if len(seed) < 50: err(f"programmes: only {len(seed)} seed programmes (need ≥ 50)")
if len(cities) > 10: err(f"programmes: {len(cities)} seed cities (max 10)")
for cc in V["country"]:
    if not any(r["country"] == cc for r in seed): err(f"programmes: no seed programme in {cc}")

for r in C:
    for f, s in [("country_code", "country"), ("category", "cat"), ("scenario", "scen"), ("period", "per")]:
        if r[f] not in V[s]: err(f"costs: bad {f} '{r[f]}'")
    if float(r["amount_eur"]) < 0: err("costs: negative amount")
    if not r["source_urls"]: err(f"costs {r['country_code']}/{r['city']}/{r['category']}: no source")
cost_idx = {(r["country_code"], r["city"], r["category"], r["scenario"]): r for r in C}
for cc, city in cities:
    for cat in ("housing", "living"):
        for sc in V["scen"]:
            if (cc, city, cat, sc) not in cost_idx: err(f"costs: missing {cat}/{sc} for {city}")
for cc in V["country"]:
    for cat in ("visa", "flight", "startup", "insurance"):
        for sc in V["scen"]:
            if (cc, "", cat, sc) not in cost_idx: err(f"costs: missing country-wide {cat}/{sc} for {cc}")
for r in P:
    if "new_city_47" in r["demo_role"] and any(k[1] == r["city"] for k in cost_idx):
        err(f"costs: new-city {r['city']} must have NO cost rows (the AI research must trigger)")

if len(W) != 69 or len({w["code"] for w in W}) != 69: err("wilayas: expected 69 unique codes")
for w in W:
    if not (18 <= float(w["lat"]) <= 38 and -9 <= float(w["lng"]) <= 12): err(f"wilayas: {w['name_fr']} coordinates outside Algeria")
for r in CO:
    if r["code"] not in V["country"] or r["procedure"] not in V["proc"]: err(f"countries: bad row {r['code']}")
for r in TS:
    if r["kind"] not in V["kind"] or r["country_code"] not in V["country"]: err(f"trusted_sources: bad row {r['domain']}")
need = {}
for r in DR:
    if r["doc_type"] not in V["doc"] or r["procedure"] not in V["proc"]: err(f"doc_requirements: bad row {r}")
    for lv in r["levels"].split(";"):
        if lv not in V["plevel"]: err(f"doc_requirements: bad level {lv}")
        need.setdefault((r["country_code"], lv), set()).add(r["doc_type"])
for r in seed:
    have = need.get((r["country"], r["level"]), set())
    for d in ("passport", "transcript", "bac_certificate"):
        if d not in have: err(f"doc_requirements: {r['country']}/{r['level']} lacks {d} (needed by {r['program_key']})")

wcodes = {int(w["code"]) for w in W}
for a in AG:
    if a["wilaya_code"] not in wcodes: err(f"agencies {a['key']}: unknown wilaya")
    if not set(a["countries"]) <= V["country"]: err(f"agencies {a['key']}: bad countries")
    if {s["signal"] for s in a["signals"]} != V["signal"]: err(f"agencies {a['key']}: needs exactly the 7 signals")
    for s in a["signals"]:
        if s["status"] not in V["sstatus"]: err(f"agencies {a['key']}: bad status")
    if "fraud" in json.dumps(a, ensure_ascii=False).lower(): err(f"agencies {a['key']}: the word 'fraud' is forbidden (S-68)")
    if "fictive" not in a["name"]: err(f"agencies {a['key']}: name must say (fictive)")
if len(AG) != 15: err("agencies: need 15")
if sum(1 for a in AG if a["_trust_r5"] < 40) < 1: warn("agencies: no agency below trust 40")
if sum(1 for a in AG for s in a["signals"] if s["ai_flag"]) < 3: err("agencies: need 3 planted red flags")
for p in PR:
    pr = p["profile"]
    if pr["bac_stream"] not in V["stream"] or pr["level"] not in V["slevel"] or pr["target_level"] not in V["plevel"]: err(f"profiles {p['key']}: bad codes")
    for l in ("lang_fr", "lang_en", "lang_de"):
        if pr.get(l) and pr[l] not in CEFR: err(f"profiles {p['key']}: bad {l}")
    if "lang_de" in pr: warn(f"profiles {p['key']}: lang_de is not a student_profiles column (§8) — needs migration 002")

# ------------------------------------------------------------------ R3 cost + R2 matching (reference)
def item(cc, city, cat, sc):
    r = cost_idx.get((cc, city, cat, sc)) or cost_idx.get((cc, "", cat, sc))
    return float(r["amount_eur"]) if r else None

def cost(p, sc="standard"):
    cc, city = p["country"], p["city"]
    parts = [item(cc, city, c, sc) for c in ("housing", "living", "visa", "flight", "startup", "insurance")]
    if None in parts: return None
    h, l, visa, fl, st, ins = parts
    return float(p["tuition_eur"]) + float(p["application_fee_eur"]) + visa + fl + st + 12 * (h + l) + ins

def clamp(x): return max(0.0, min(1.0, x))

def match(prof, p):
    if prof["bac_stream"] not in p["eligible_streams"].split(";"): return None, "stream"
    if prof["target_level"] != p["level"]: return None, "level"
    if dt.date.fromisoformat(p["deadline"]) <= DEMO_DAY: return None, "deadline"
    avg = prof["yearly_avgs"][-1]["avg"] if prof["yearly_avgs"] else prof["bac_avg"]
    s_avg = clamp(0.5 + (avg - float(p["min_avg"])) / 4)
    have = prof.get("lang_" + p["language"])
    gap = (CEFR.index(have) - CEFR.index(p["required_lang_level"])) if have else -9
    s_lang = 1 if gap >= 0 else 0.5 if gap == -1 else 0
    c = cost(p); b = prof["budget_dzd"]
    s_bud = clamp(1 - (c * FX - b) / b) if c else 0.5
    s_field = 1 if p["field_family"] in prof["target_fields"] else 0
    s_pref = ((p["country"] in prof["target_countries"]) + (p["language"] in prof["study_languages"])) / 2
    score = round(35 * s_avg + 25 * s_lang + 20 * s_bud + 10 * s_field + 10 * s_pref)
    band = "high" if score >= 75 else "medium" if score >= 50 else "low"
    return {"key": p["program_key"], "title": p["title"][:48], "city": p["city"], "score": score, "band": band, "s_lang": s_lang,
            "cost_dzd": round(c * FX) if c else None}, None

def afford(total_dzd, budget):
    return "ok" if total_dzd <= budget else "tight" if total_dzd <= budget * 1.15 else "over"

prof = {p["key"]: p["profile"] for p in PR}
res = {}
for k, pr in prof.items():
    ms = [m for m, why in (match(pr, p) for p in seed) if m]
    res[k] = sorted(ms, key=lambda m: -m["score"])

sara, amine, nour = res["sara"], res["amine"], res["nour"]
if len(sara) < 10: err(f"demo: Sara has {len(sara)} matches (need ≥ 10)")
if not any(m["s_lang"] == 0.5 and m["key"].startswith("FR") for m in sara): err("demo: no French-taught programme gives Sara the 'B1 below B2' reason")
if sara and sara[0]["cost_dzd"] and prof["sara"]["budget_dzd"] < 1.3 * sara[0]["cost_dzd"]: err("demo: Sara's budget < 1.3 × cost of her top programme (no agency card)")
fr_amine = [m for m in amine if m["key"].startswith("FR")]
if not fr_amine or any(afford(m["cost_dzd"], prof["amine"]["budget_dzd"]) != "over" for m in fr_amine): err("demo: Amine's French options should all be 'over' budget")
cheap = sorted([m for m in amine if not m["key"].startswith("FR") and m["band"] in ("high", "medium")], key=lambda m: m["cost_dzd"])
if len(cheap) < 3: err("demo: fewer than 3 cheaper non-FR programmes with chance ≥ medium for Amine")
if nour: warn(f"demo: Nour (lettres) unexpectedly has {len(nour)} matches")

# week files
wb = load_workbook(os.path.join(D, "programmes_week_47.xlsx")); ws = wb.worksheets[0]
rows47 = {r[0]: r for r in ws.iter_rows(min_row=2, values_only=True)}
upd = [r for r in P if "update_47" in r["demo_role"]][0]
if rows47[upd["program_key"]][13].date().isoformat() == upd["deadline"]: err("week 47: the update row is identical to the seed")
if not any("new_city_47" in r["demo_role"] and r["program_key"] in rows47 for r in P): err("week 47: new-city row missing")

# ------------------------------------------------------------------ report
def table(ms, n=8, budget=None):
    out = ["| Prog | Title | City | Score | Band | Cost/yr (DZD) | Affordability |", "|---|---|---|---|---|---|---|"]
    for m in ms[:n]:
        a = afford(m["cost_dzd"], budget) if m["cost_dzd"] else "—"
        out.append(f"| {m['key']} | {m['title']} | {m['city']} | {m['score']} | {m['band']} | {m['cost_dzd']:,} | {a} |")
    return "\n".join(out)

rep = [f"# Demo check — generated by tools/validate.py ({dt.date.today()})", "",
       f"Rules: R2 weights 35/25/20/10/10, bands 75/50; R3 standard scenario, FX {FX} DZD/€, demo day {DEMO_DAY}.",
       "These numbers come from a reference implementation — BE-04/BE-05 should get the same values on this seed.", ""]
for k in ("sara", "amine", "nassim", "nour", "mehdi"):
    b = prof[k]["budget_dzd"]
    rep += [f"## {k.capitalize()} — budget {b:,} DZD — {len(res[k])} matches", "", table(res[k], budget=b) if res[k] else "_No match (expected for a 'lettres' profile: no programme accepts the stream)._", ""]
rep += ["## Amine — 3 cheapest non-FR options with chance ≥ medium", "", table(cheap[:3], budget=prof["amine"]["budget_dzd"]), "",
        f"Sara: top programme {sara[0]['key']} costs {sara[0]['cost_dzd']:,} DZD; 1.3 × = {round(1.3*sara[0]['cost_dzd']):,} ≤ budget {prof['sara']['budget_dzd']:,} → agency card shown.", "",
        "## Errors", ""] + ([f"- {e}" for e in ERR] or ["- none"]) + ["", "## Warnings", ""] + ([f"- {w}" for w in WARN] or ["- none"])
open(os.path.join(D, "demo_check.md"), "w", encoding="utf-8").write("\n".join(rep))
print(f"{len(ERR)} error(s), {len(WARN)} warning(s). Report: data/demo_check.md")
for e in ERR: print("ERROR", e)
for w in WARN: print("WARN ", w)
sys.exit(1 if ERR else 0)
