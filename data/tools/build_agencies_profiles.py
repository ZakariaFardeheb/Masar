"""DD-07 agencies.json (15 fictional agencies) + DD-06 profiles.json (5 sample students).

Agencies are entirely fictional ("(fictive)" in every name, RC numbers start with FICTIF, example.com contacts).
Coordinates come from the commune of the agency (communes.csv). Trust scores are NOT stored: BE computes them
with rule R5 from the signals; `_check_trust` below is only used to make sure the spread is right.
Ethics (S-68): never the word "fraud"; a confirmed misleading ad is a `warning` with evidence.
France note: Campus France states that no intermediary is authorised to submit an Études en France file;
agency services for France are therefore described as preparation and coaching, and one planted red flag is
an ad claiming to "manage your Études en France account".
"""
import csv, json, os

D = os.path.join(os.path.dirname(__file__), "..")
COM = {(int(r["wilaya_code"]), r["name_fr"]): r for r in csv.DictReader(open(os.path.join(D, "communes.csv"), encoding="utf-8"))}
SIG = ["rc_verified", "physical_office", "written_contract", "refund_policy", "published_prices", "verified_outcomes", "no_misleading_ads"]
PTS = dict(zip(SIG, [20, 15, 15, 15, 10, 15, 10]))
EV = "https://example.com/evidence/{k}/{s}"

# key, name, wilaya, commune, countries, signals(7 chars: o=ok m=missing w=warning), prices{service:(dzd,published)}, outcomes(acc,rej,country), ads, flags
A = [
 ("ag01", "Horizon Études (fictive)", 31, "Bir El Djir", ["FR"], "ooooooo", {"orientation": 25000, "full_file": 180000, "visa_file": 60000, "housing": 40000}, (31, 11, "FR"),
  ["Accompagnement personnalisé pour préparer votre dossier Études en France et votre entretien.", "Contrat écrit, tarifs affichés en agence et sur notre site."], []),
 ("ag02", "Passerelle Savoir (fictive)", 31, "Oran", ["FR", "DE"], "oomoooo", {"orientation": 20000, "full_file": 210000, "visa_file": 70000}, (18, 9, "FR"),
  ["Préparation au TCF et aide à la rédaction de vos lettres."], []),
 ("ag03", "Atlas Campus Conseil (fictive)", 31, "Es Senia", ["FR", "TR"], "oooommo", {"orientation": 30000, "full_file": (250000, False), "visa_file": (90000, False)}, (2, 1, "FR"),
  ["Étudiez en France ou en Turquie : nous vous guidons pas à pas."], []),
 ("ag04", "Étoile du Nord Orientation (fictive)", 31, "Arzew", ["FR"], "oommoow", {"orientation": 15000, "full_file": 160000, "visa_file": 50000}, (12, 18, "FR"),
  ["VISA GARANTI À 100 % OU REMBOURSÉ ! Places limitées.", "Nous gérons votre compte Études en France de A à Z, vous n'avez rien à faire."],
  [{"signal": "no_misleading_ads", "quote": "VISA GARANTI À 100 % OU REMBOURSÉ", "admin_confirmed": True,
    "note": "No agency can guarantee a visa; decision belongs to the consulate."}]),
 ("ag05", "Méditerranée Études (fictive)", 16, "Hydra", ["FR"], "ooomooo", {"orientation": 35000, "full_file": 260000, "visa_file": 80000, "housing": 60000}, (55, 25, "FR"),
  ["Plus de 50 étudiants admis l'an dernier — résultats vérifiables sur demande."], []),
 ("ag06", "Capitale Campus (fictive)", 16, "Bab Ezzouar", ["FR", "DE"], "ooommoo", {"orientation": (20000, False), "full_file": (200000, False), "visa_file": (65000, False)}, (20, 15, "FR"),
  ["Orientation gratuite le samedi matin."], []),
 ("ag07", "Rive Sud Consulting (fictive)", 16, "Dely Ibrahim", ["FR", "TR"], "ooomooo", {"orientation": 25000, "full_file": 190000, "visa_file": 60000, "housing": 45000}, (9, 16, "TR"),
  ["Admission assurée sans dossier dans les meilleures universités turques !", "Bureau ouvert 6 jours sur 7."],
  [{"signal": "no_misleading_ads", "quote": "Admission assurée sans dossier", "admin_confirmed": False, "note": "Planted for the AI red-flag scan (AI-08): not yet confirmed."}]),
 ("ag08", "Alger Étudiants Plus (fictive)", 16, "Kouba", ["FR"], "momm mmo".replace(" ", ""), {"full_file": (140000, False)}, (1, 1, "FR"),
  ["Dossier complet en 48 h."], []),
 ("ag09", "Cirta Orientation (fictive)", 25, "Constantine", ["FR", "DE"], "oomoomo", {"orientation": 20000, "full_file": 170000, "visa_file": 55000}, (3, 1, "FR"),
  ["Conseillers diplômés, rendez-vous sur place."], []),
 ("ag10", "Rhumel Études Internationales (fictive)", 25, "El Khroub", ["FR", "TR"], "oommooo", {"orientation": 25000, "full_file": 220000, "visa_file": 70000}, (14, 8, "FR"),
  ["Partenaire officiel de Campus France — dossiers prioritaires.", "Bourses en Turquie : nous préparons votre candidature."],
  [{"signal": "no_misleading_ads", "quote": "Partenaire officiel de Campus France", "admin_confirmed": False,
    "note": "Planted for the AI red-flag scan (AI-08): Campus France has no official agency partners in Algeria."}]),
 ("ag11", "Hauts-Plateaux Conseil (fictive)", 19, "Setif", ["FR"], "oomoooo", {"orientation": 15000, "full_file": 175000, "visa_file": 50000}, (16, 12, "FR"),
  ["Accompagnement de Sétif à Lyon depuis 2015."], []),
 ("ag12", "Zianides Études (fictive)", 13, "Tlemcen", ["FR", "DE"], "omomooo", {"orientation": 20000, "full_file": 195000, "visa_file": 60000}, (10, 9, "FR"),
  ["Préparation au départ : logement, assurance, ouverture de compte."], []),
 ("ag13", "Hippone Campus (fictive)", 23, "Annaba", ["FR", "TR"], "oommooo", {"orientation": 20000, "full_file": 185000, "visa_file": 55000, "housing": 35000}, (7, 5, "FR"),
  ["Une équipe à Annaba et un correspondant à Montpellier."], []),
 ("ag14", "Soummam Avenir (fictive)", 6, "Bejaia", ["DE", "FR"], "mmmoomo", {"orientation": 15000, "full_file": 150000}, (3, 2, "DE"),
  ["Études en Allemagne : compte bloqué et uni-assist."], []),
 ("ag15", "Mitidja Horizon (fictive)", 9, "Blida", ["TR"], "omoomoo".replace("omoomoo", "omoooo o").replace(" ", ""), {"orientation": 15000, "full_file": 160000, "visa_file": 45000, "housing": 30000}, (25, 8, "TR"),
  ["Spécialiste des universités d'Ankara et d'Istanbul."], []),
]


def _check_trust(sigs, accepted, rejected):
    t = 0
    for s, c in zip(SIG, sigs):
        if s == "verified_outcomes":
            c = "o" if accepted + rejected >= 5 and c == "o" else "m"
        if c == "o":
            t += PTS[s]
    return t


AG = []
for k, name, wc, commune, countries, sigs, prices, (acc, rej, oc), ads, flags in A:
    assert len(sigs) == 7, k
    c = COM[(wc, commune)]
    signals = []
    for s, ch in zip(SIG, sigs):
        st = {"o": "ok", "m": "missing", "w": "warning"}[ch]
        if s == "verified_outcomes" and acc + rej < 5:
            st = "missing"
        flag = next((f for f in flags if f["signal"] == s), None)
        signals.append({"signal": s, "status": st if not (flag and not flag["admin_confirmed"]) else "ok",
                        "evidence_url": EV.format(k=k, s=s) if st != "missing" or flag else None,
                        "note": (flag["note"] + f' Quote: "{flag["quote"]}".') if flag else "",
                        "ai_flag": bool(flag), "admin_confirmed": flag["admin_confirmed"] if flag else True})
    services = [{"service": s, "price_dzd": (v[0] if isinstance(v, tuple) else v), "published": (v[1] if isinstance(v, tuple) else True)} for s, v in prices.items()]
    AG.append({"key": k, "name": name, "wilaya_code": wc, "commune": commune, "commune_code": c["code"], "lat": float(c["lat"]), "lng": float(c["lng"]),
               "countries": countries, "rc_number": f"FICTIF-{wc:02d}-{k[2:]}", "rc_verified": sigs[0] == "o",
               "contacts": {"phone": f"0550 00 10 {k[2:]}", "email": f"contact@{k}.example.com", "address": f"Adresse fictive, {commune}"},
               "ad_texts": ads, "services": services, "signals": signals,
               "outcomes": {"accepted": acc, "rejected": rej, "year": 2026, "country_code": oc, "verified": True},
               "_trust_r5": _check_trust(sigs, acc, rej)})

json.dump({"note": "15 fictional agencies (DD-07). Trust score is computed by BE with R5; `_trust_r5` is a check value. Planted red flags: ag04 (confirmed warning), ag07 and ag10 (AI-08 must find them; admin confirms).",
           "items": AG}, open(os.path.join(D, "agencies.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ------------------------------------------------------------------ profiles (5 sample students)
P = [
 {"key": "amine", "user": {"full_name": "Amine HADDAD", "email": "amine.demo@example.com", "date_of_birth": "2008-02-07", "wilaya_code": 19, "commune": "Setif", "ui_language": "ar", "plan": "standard"},
  "profile": {"bac_year": 2026, "bac_stream": "maths", "bac_avg": 14.20, "level": "bac", "major": None, "institution": None, "yearly_avgs": [],
              "lang_fr": "B1", "lang_en": "B1", "budget_dzd": 1500000, "has_guarantor": True, "target_countries": ["FR", "TR"],
              "target_fields": ["computer_science", "engineering"], "study_languages": ["fr", "en"], "target_level": "L1"},
  "source_files": ["sample_cvs/bac_transcript_amine_haddad.pdf"],
  "expected": "French L1 programmes are 'over' budget (≈ 2.2-2.4 M DZD/year at 151); METU engineering L1 (TR01-TR03) are affordable with chance ≥ medium → the 3 cheaper suggestions. Passport expires 2027-04-10 → flagged for FR10."},
 {"key": "sara", "user": {"full_name": "Sara BELKACEM", "email": "sara.demo@example.com", "date_of_birth": "2004-03-12", "wilaya_code": 31, "commune": "Bir El Djir", "ui_language": "fr", "plan": "standard"},
  "profile": {"bac_year": 2024, "bac_stream": "maths", "bac_avg": 15.10, "level": "L3", "major": "informatique", "institution": "Université d'Oran Nord (fictive)",
              "yearly_avgs": [{"year": "L1", "avg": 13.20}, {"year": "L2", "avg": 13.85}], "lang_fr": "B1", "lang_en": "C1",
              "budget_dzd": 4500000, "has_guarantor": True, "target_countries": ["FR", "DE"], "target_fields": ["computer_science"],
              "study_languages": ["fr", "en"], "target_level": "M1"},
  "source_files": ["sample_cvs/cv_01_sara_belkacem.pdf", "sample_docs/passport_ok_sara.pdf", "sample_docs/transcript_name_mismatch_sara.pdf",
                   "sample_docs/bac_certificate_sara.pdf", "sample_letters/letter_*.pdf"],
  "expected": "≥ 10 matches; French-taught masters show the reason 'French B1 below the required B2'; budget ≥ 1.3 × cost of her top programme → agency path card; Premium → ag01 (same commune) ranks high, ag04 shows a warning with evidence."},
 {"key": "nassim", "user": {"full_name": "Nassim LARBI", "email": "nassim.demo@example.com", "date_of_birth": "2003-09-21", "wilaya_code": 16, "commune": "Bab Ezzouar", "ui_language": "fr", "plan": "free"},
  "profile": {"bac_year": 2021, "bac_stream": "tech_maths", "bac_avg": 16.40, "level": "M1", "major": "génie mécanique", "institution": "École polytechnique de la Mitidja (fictive)",
              "yearly_avgs": [{"year": "L3", "avg": 15.20}], "lang_fr": "C1", "lang_en": "B2", "lang_de": "C1", "budget_dzd": 2600000, "has_guarantor": True,
              "target_countries": ["DE"], "target_fields": ["engineering"], "study_languages": ["en", "de"], "target_level": "M1"},
  "source_files": [],
  "expected": "Strong profile: high chance on RWTH/TUM engineering masters; Free plan → top 3 + locked count. NOTE: lang_de is not a column of student_profiles (§8) — needs migration 002 or German-taught programmes can't be scored."},
 {"key": "nour", "user": {"full_name": "Nour El Houda BOUZID", "email": "nour.demo@example.com", "date_of_birth": "2005-06-02", "wilaya_code": 5, "commune": "Batna", "ui_language": "ar", "plan": "free"},
  "profile": {"bac_year": 2024, "bac_stream": "lettres", "bac_avg": 14.10, "level": "L3", "major": "droit", "institution": "Université des Aurès (fictive)",
              "yearly_avgs": [{"year": "L1", "avg": 12.10}, {"year": "L2", "avg": 12.75}], "lang_fr": "B1", "lang_en": None, "budget_dzd": 2000000,
              "has_guarantor": False, "target_countries": ["FR"], "target_fields": ["law_politics"], "study_languages": ["fr"], "target_level": "M1"},
  "source_files": ["sample_cvs/cv_06_nour_bouzid.pdf"],
  "expected": "'lettres' stream is not in any programme's eligible_streams → 0 matches. The UI must show an empty state that explains why (catalogue has no law programme yet)."},
 {"key": "mehdi", "user": {"full_name": "Mehdi BOUAZZA", "email": "mehdi.demo@example.com", "date_of_birth": "2007-01-15", "wilaya_code": 9, "commune": "Blida", "ui_language": "fr", "plan": "free"},
  "profile": {"bac_year": 2025, "bac_stream": "sciences", "bac_avg": 10.80, "level": "L1", "major": "biologie", "institution": "Université de la Mitidja (fictive)",
              "yearly_avgs": [{"year": "L1", "avg": 9.90}], "lang_fr": "B2", "lang_en": "A2", "budget_dzd": 2000000, "has_guarantor": True,
              "target_countries": ["FR"], "target_fields": ["biology_health"], "study_languages": ["fr"], "target_level": "L1"},
  "source_files": [],
  "expected": "Low average → mostly 'low' or 'medium' bands; reasons must suggest what to improve (average, budget)."},
]
json.dump({"note": "5 sample students (DD-06). Shapes follow users + student_profiles (§8). Emails are example.com; all persons are fictional.", "items": P},
          open(os.path.join(D, "profiles.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("agencies:", [(a["key"], a["_trust_r5"]) for a in AG])
