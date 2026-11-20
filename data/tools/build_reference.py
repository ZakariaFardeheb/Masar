"""Builds countries.csv, costs_fallback.csv, trusted_sources.csv, doc_requirements.csv (DD-04, DD-05).

Research date 2026-11-20. Conversions: ECB 2026-11-19 (USD→EUR 0.90975, TRY→EUR 0.018026);
DZD→EUR at the official 151 DZD/€ (16 Nov 2026, market study source [17]).
`amount_basis`: sourced = figure read on the cited page; estimated = our estimate from the cited pages
(no exact figure published). The AI cost research (R4) replaces housing/insurance seed rows per city.
"""
import csv, os

D = os.path.join(os.path.dirname(__file__), "..")
TRY, USD, DZD = 0.018026, 0.90975, 1 / 151
e = lambda x: round(x, 2)
TODAY = "2026-11-20"

# ---------------------------------------------------------------- sources
S = {
 "studapart": "https://www.studapart.com/en/node/1683",                        # S1 2026 colocation + studio rents by city
 "frugal": "https://www.lefrugalisme.com/budget-logement-etudiant/",           # CROUS 9 m² median 274 € (2026-27 grids)
 "immojeune": "https://immojeune.com/actualites/locataire/loyers-etudiants-france-2026.html",
 "cf_budget": "https://www.egypte.campusfrance.org/fr/faq/quel-est-le-cout-de-la-vie-en-france",
 "unef": "https://www.boursedescredits.com/actualite-vie-etudiante-2026-cout-moyen-augmente-1-66-an-depasse-1-300-mois-29840.php",
 "wgg": "https://www.wg-gesucht.de/presse/studentische-wohnkosten/wintersemester-2026-2027-wg-zimmer-mieten",
 "mlp": "https://www.baulinks.de/webplugin/2026/1450.php4",
 "dsw": "https://www.studierendenwerke.de/presse/pressemitteilungen/pressemitteilung/knapper-wohnraum-rund-105000-studierende-warten-auf-wohnheimplatz",
 "daad_fu": "https://www2.daad.de/deutschland/studienangebote/international-programmes/en/detail/7066/",
 "metu_cost": "https://iso.metu.edu.tr/en/cost-living",
 "metu_health": "https://iso.metu.edu.tr/en/health-care-services-and-insurance",
 "ist_guide": "https://www.globalcitizensolutions.com/cost-of-living-istanbul/",
 "cf_fee": "https://www.algerie360.com/etudes-en-france-2025-pour-algeriens-5-etapes-cles-pour-reussir-sa-candidature/",
 "tcf": "https://www.algerie360.com/lifa-alerte-tomber-dans-cette-arnaque-peut-vous-couter-votre-visa-pour-la-france/",
 "capago": "https://lesafriques.com/2026/09/visa-france-algerie-demarches-delais-couts-2026/",
 "vlsts": "https://www.service-public.gouv.fr/particuliers/vosdroits/F2231?lang=en",
 "asl": "https://observalgerie.com/2026/10/05/voyage/algerie-france-asl-airlines-devoile-une-offre-speciale-pour-les-etudiants/",
 "tsa_fl": "https://www.tsa-algerie.com/aid-el-adha-2026-combien-coute-un-billet-paris-alger/",
 "ameli": "https://www.ameli.fr/assure/droits-demarches/europe-international/protection-sociale-france/etudiant-etranger",
 "de_visa": "https://www.gradgermany.com/blog/german-student-visa-fee-75-euros",
 "visametric": "https://www.visametric.com/Ireland/Germany/en/p/fees-national-visa",
 "blocked": "https://www.expatrio.com/about-germany/blocked-amount-2025",
 "de_ins": "https://www.mygermanuniversity.com/student-visa-germany",
 "tr_evisa": "https://entrybrief.com/dz-passport/tr/",
 "tr_permit": "https://restproperty.com/news-en/gizn-v-turcii/turkey-residence-permit-fees-2026-no-extra-charges/",
 "fr_funds": "https://www.lesmre.com/fr/actualites/etudiants-marocains-france-877-euros-ressources-visa-titre-sejour-2026",
}

# ---------------------------------------------------------------- countries
COUNTRIES = [
 ("FR", "France", "فرنسا", "campus_france",
  "Études en France file + Campus France interview, then long-stay student visa (VLS-TS) via Capago (4 centres in Algeria); validate the VLS-TS online after arrival (50 € tax).",
  "Proof of at least 877.50 €/month (47 % of gross SMIC) for visa applications filed from 1 Aug 2026 (was 615 €/month).",
  S["fr_funds"]),
 ("DE", "Allemagne", "ألمانيا", "uni_assist",
  "National visa (type D) for study: 75 € + VisaMetric service fee; uni-assist VPD for most universities; register address and get a residence permit after arrival.",
  "Blocked account of 11 904 €/year (992 €/month) in 2026, or a formal obligation letter / scholarship.",
  S["blocked"]),
 ("TR", "Turquie", "تركيا", "direct",
  "Apply directly to the university (international quota); student visa / e-Visa for Algerian passports, then student residence permit (e-İkamet) after arrival; GSS health insurance required.",
  "No fixed published amount found; proof of means may be asked for the residence permit (check goc.gov.tr).",
  S["metu_health"]),
]

# ---------------------------------------------------------------- costs
# (country, city, category, scenario, period, amount, min, max, sample_size, [sources], basis, notes)
C = []
def add(cc, city, cat, per, vals, srcs, basis, notes, rng=None):
    for sc, v in zip(("budget", "standard", "comfortable"), vals):
        lo, hi = (rng.get(sc) if rng else (None, None))
        C.append((cc, city, cat, sc, per, e(v), lo if lo is None else e(lo), hi if hi is None else e(hi), "", ";".join(S[s] for s in srcs), basis, notes))

# --- France: housing (month): budget = CROUS room, standard = room in a shared flat, comfortable = studio
FR_H = {
 "Paris":       ((450, 823, 1039), {"budget": (300, 600), "standard": (650, 1000), "comfortable": (850, 1300)}, "Studapart S1 2026: colocation 823 €, studio 1 039 €; CROUS Paris above national median (estimate)."),
 "Lyon":        ((274, 485, 676), {"budget": (210, 460), "standard": (400, 600), "comfortable": (550, 800)}, "Studapart S1 2026: colocation 485 €, studio 676 €; CROUS median 274 € (2026-27 grids)."),
 "Toulouse":    ((274, 440, 605), {"budget": (210, 460), "standard": (370, 540), "comfortable": (500, 720)}, "Studapart S1 2026: colocation 440 €, studio 605 €; CROUS median 274 €."),
 "Lille":       ((274, 433, 492), {"budget": (210, 460), "standard": (360, 520), "comfortable": (420, 600)}, "Studapart S1 2026: colocation 433 €, studio 492 €; CROUS median 274 €."),
 "Montpellier": ((274, 450, 580), {"budget": (210, 460), "standard": (380, 540), "comfortable": (480, 700)}, "Not in the Studapart table: colocation and studio estimated between Toulouse and Lyon; CROUS median 274 €."),
}
for city, (v, rng, note) in FR_H.items():
    add("FR", city, "housing", "month", v, ["studapart", "frugal", "immojeune"], "estimated" if city in ("Paris", "Montpellier") else "sourced", note, rng)
for city in FR_H:
    paris = city == "Paris"
    add("FR", city, "living", "month", (350, 430, 550) if paris else (300, 380, 480), ["cf_budget", "unef"], "estimated",
        "Food, local transport, phone, supplies (rent excluded). Campus France: 600-800 €/month incl. rent outside Paris; UNEF 2026 average 1 300 €/month incl. rent.")
# --- France: country-wide one-off and yearly items
fr_visa = 50 + 29 + 20000 * DZD + 19500 * DZD + 50
add("FR", "", "visa", "once", (fr_visa, fr_visa, fr_visa + 2 * 7000 * DZD), ["cf_fee", "tcf", "capago", "vlsts"], "sourced",
    "Visa 50 € + Capago ≈ 29 € + Campus France fee 20 000 DZD + TCF DAP 19 500 DZD + VLS-TS validation 50 €; comfortable adds the optional TCF oral and written modules (7 000 DZD each). DZD at 151.")
add("FR", "", "flight", "once", (141, 300, 600), ["asl", "tsa_fl"], "estimated",
    "Algiers → Paris one-way. ASL student fare from 141 € (Oct 2026); late-August student fares up to 600 €; standard is a mid estimate.")
add("FR", "", "insurance", "year", (0, 180, 480), ["ameli"], "estimated",
    "Basic health cover through French social security is free for students; standard/comfortable add a complementary 'mutuelle' (≈ 15-40 €/month).")
add("FR", "", "startup", "once", (600, 1100, 1616), ["frugal"], "estimated",
    "Deposit, first purchases, bedding, transport pass. A furnished 20 m² studio in a tight market costs ≈ 1 616 € at signature (lefrugalisme).")

# --- Germany
DE_H = {
 "Berlin": ((330, 650, 725), "WG-Gesucht WS 2026/27 median WG room 650 €; MLP 2026 30 m² flat 725 € warm; Studierendenwerk dorm national average 330 €.", "sourced"),
 "Munich": ((400, 850, 880), "WG-Gesucht WS 2026/27 median WG room 850 €; MLP 2026 30 m² flat ≈ 880 € warm; dorm estimated above national average.", "sourced"),
 "Aachen": ((330, 480, 560), "No city figure found: WG room and flat estimated just below the national averages (WG 510 €, flat 567 €); dorm national average 330 € (Aachen has the longest dorm waiting list).", "estimated"),
}
for city, (v, note, basis) in DE_H.items():
    add("DE", city, "housing", "month", v, ["wgg", "mlp", "dsw"], basis, note,
        {"budget": (v[0] * 0.75, v[0] * 1.4), "standard": (v[1] * 0.8, v[1] * 1.25), "comfortable": (v[2] * 0.85, v[2] * 1.3)})
for city in DE_H:
    add("DE", city, "living", "month", (330, 400, 500) if city == "Munich" else (300, 370, 470), ["daad_fu"], "estimated",
        "Food, phone, supplies (rent excluded); the Deutschlandticket is included in the semester contribution in Berlin and Aachen. DAAD: 900-1 300 €/month incl. rent.")
add("DE", "", "visa", "once", (75 + 40 + 49, 75 + 40 + 69, 75 + 40 + 149), ["de_visa", "visametric", "blocked"], "estimated",
    "National visa 75 € + VisaMetric service fee (≈ 40 €, Ireland page; Algiers fee to confirm) + blocked-account set-up fee (≈ 49-149 € by provider). uni-assist fee is in the programme row.")
add("DE", "", "flight", "once", (200, 350, 600), ["tsa_fl"], "estimated", "Algiers → Berlin / Munich / Düsseldorf one-way, usually with one stop.")
add("DE", "", "insurance", "year", (12 * 141.16, 12 * 146.29, 12 * 151.42), ["de_ins"], "sourced",
    "Statutory student health insurance, ≈ 141-151 €/month (TK / Barmer quotes, third-party page); compulsory for most degree students under 30.")
add("DE", "", "startup", "once", (700, 1500, 2500), ["mlp"], "estimated", "Dorm deposit (≈ 300-400 €) or flat deposit (up to 3 months' cold rent), furniture, first month.")

# --- Türkiye (TRY → EUR)
TR_H = {
 "Ankara":   ((8000, 15000, 30000), {"budget": (4000, 20000), "standard": (11700, 20000), "comfortable": (12000, 60000)},
              "METU cost-of-living page (2026, TRY): campus dorm 4 000-20 000/month, private student dorm 12 000-60 000, 3-person flat 35 000-60 000 (per person ≈ 11 700-20 000).", "sourced", ["metu_cost"]),
 "Istanbul": ((5000, 20000, 35000), {"budget": (3500, 9000), "standard": (14000, 28000), "comfortable": (25000, 50000)},
              "Estimated: Istanbul is dearer than Ankara; third-party guides disagree and look dated (shared flat 6 000-10 000 TRY in one 2026 guide).", "estimated", ["ist_guide"]),
}
for city, (v, rng, note, basis, srcs) in TR_H.items():
    add("TR", city, "housing", "month", [x * TRY for x in v], srcs, basis, note + " Converted at 1 TRY = 0.018026 €.",
        {k: (a * TRY, b * TRY) for k, (a, b) in rng.items()})
for city in TR_H:
    m = 1.15 if city == "Istanbul" else 1
    add("TR", city, "living", "month", [x * TRY * m for x in (9000, 13000, 18000)], ["metu_cost"], "estimated",
        "Food (campus lunch 150-250 TRY), transport, phone, supplies; rent excluded. Istanbul +15 %.")
add("TR", "", "visa", "once", (60 * USD + 964 * TRY + 565 * TRY,) * 2 + (60 * USD + 964 * TRY + 565 * TRY + 60,), ["tr_evisa", "tr_permit"], "estimated",
    "Visa / e-Visa ≈ 60 USD (third-party) + residence-permit fee 964 TRY + card fee ≈ 565 TRY (2026); comfortable adds ≈ 60 € of notarised translations.")
add("TR", "", "flight", "once", (180, 280, 450), ["tsa_fl"], "estimated", "Algiers → Istanbul one-way (direct flights exist); Ankara usually via Istanbul.")
add("TR", "", "insurance", "year", (12 * 1300 * TRY, 12 * 1300 * TRY, 400), ["metu_health"], "sourced",
    "Student GSS ≈ 1 300 TRY/month (METU, 2026); comfortable = private plan (estimate). GSS or private insurance is required for the residence permit.")
add("TR", "", "startup", "once", (200, 400, 700), ["metu_cost"], "estimated", "Dorm deposit, bedding, transport card, first purchases.")

# ---------------------------------------------------------------- trusted sources (domain, kind, country, city, why)
T = [
 ("trouverunlogement.lescrous.fr", "student_housing", "FR", "", "Official CROUS student residences (public, cheapest)."),
 ("www.studapart.com", "student_housing", "FR", "", "Student-only housing platform; publishes rent barometers by city."),
 ("www.immojeune.com", "student_housing", "FR", "", "Student housing listings and residences."),
 ("www.lacartedescolocs.fr", "renting", "FR", "", "Shared-flat (colocation) listings, typical student option."),
 ("www.locservice.fr", "renting", "FR", "", "Rental listings between private owners; publishes student housing studies."),
 ("www.ameli.fr", "insurance", "FR", "", "French public health insurance (free basic cover for students)."),
 ("www.heyme.care", "insurance", "FR", "", "Student complementary health insurance ('mutuelle')."),
 ("www.lmde.fr", "insurance", "FR", "", "Student complementary health insurance."),
 ("www.stw.berlin", "student_housing", "DE", "Berlin", "studierendenWERK Berlin dorms."),
 ("www.studierendenwerk-muenchen-oberbayern.de", "student_housing", "DE", "Munich", "Studierendenwerk München Oberbayern dorms."),
 ("www.studierendenwerk-aachen.de", "student_housing", "DE", "Aachen", "Studierendenwerk Aachen dorms."),
 ("www.wg-gesucht.de", "renting", "DE", "", "Main German shared-flat (WG) platform; publishes semester rent studies."),
 ("housinganywhere.com", "renting", "DE", "", "Mid-term rentals often used by international students."),
 ("www.tk.de", "insurance", "DE", "", "Statutory health insurer (Techniker Krankenkasse), student rates."),
 ("www.aok.de", "insurance", "DE", "", "Statutory health insurer, student rates."),
 ("www.expatrio.com", "insurance", "DE", "", "Blocked account + health insurance bundles for international students."),
 ("yurtlar.metu.edu.tr", "student_housing", "TR", "Ankara", "METU on-campus dormitories."),
 ("kygm.gsb.gov.tr", "student_housing", "TR", "", "State (KYK) student dormitories."),
 ("www.hepsiemlak.com", "renting", "TR", "", "Large Turkish rental listings site (filter: shared / small flats)."),
 ("www.sahibinden.com", "renting", "TR", "", "Large Turkish listings site (filter: student / shared rentals)."),
 ("www.sgk.gov.tr", "insurance", "TR", "", "Social Security Institution — student GSS health insurance."),
]

# ---------------------------------------------------------------- document requirements
CF = "https://www.algerie360.com/etudes-en-france-2025-pour-algeriens-5-etapes-cles-pour-reussir-sa-candidature/"
UA = "https://www.uni-assist.de/en/how-to-apply/put-together-documents/"
MT = "https://iso.metu.edu.tr/en/application-requirements"
TRN = "Sworn translation into French if the document is not issued in French."
DOCS = [
 # France, first-year licence (DAP)
 ("FR","campus_france","L1","passport",False,"Valid passport (keep ≥ 6 months beyond the planned arrival).",CF),
 ("FR","campus_france","L1","bac_certificate",True,"Baccalauréat certificate (or certificate of success). "+TRN,CF),
 ("FR","campus_france","L1","bac_transcript",True,"Bac transcript (relevé de notes). "+TRN,CF),
 ("FR","campus_france","L1","transcript",True,"High-school transcripts of the last two years (première and terminale). "+TRN,CF),
 ("FR","campus_france","L1","language_certificate",False,"TCF DAP (mandatory for the DAP).",CF),
 ("FR","campus_france","L1","motivation_letter",False,"Project letter for each choice (in French).",CF),
 ("FR","campus_france","L1","cv",False,"Short CV (in French).",CF),
 ("FR","campus_france","L1","id_photo",False,"Recent ID photo.",CF),
 ("FR","campus_france","L1","birth_certificate",True,"Birth certificate (S12 or equivalent). "+TRN,CF),
 ("FR","campus_france","L1","proof_of_funds",False,"For the visa: ≥ 877.50 €/month (rule from 1 Aug 2026).",CF),
 # France, L3 / master (non-DAP)
 ("FR","campus_france","L3;M1;M2","passport",False,"Valid passport.",CF),
 ("FR","campus_france","L3;M1;M2","bac_certificate",True,"Baccalauréat certificate. "+TRN,CF),
 ("FR","campus_france","L3;M1;M2","transcript",True,"Transcripts of every university year. "+TRN,CF),
 ("FR","campus_france","L3;M1;M2","diploma",True,"Last diploma obtained (licence for a master). "+TRN,CF),
 ("FR","campus_france","L3;M1;M2","language_certificate",False,"TCF tout public / DELF-DALF at the level required (usually B2); English certificate for English-taught programmes.",CF),
 ("FR","campus_france","L3;M1;M2","motivation_letter",False,"Letter for each programme.",CF),
 ("FR","campus_france","L3;M1;M2","cv",False,"CV in French (or English for English-taught programmes).",CF),
 ("FR","campus_france","L3;M1;M2","id_photo",False,"Recent ID photo.",CF),
 ("FR","campus_france","L3;M1;M2","recommendation_letter",False,"Recommended by many masters.",CF),
 ("FR","campus_france","L3;M1;M2","proof_of_funds",False,"For the visa: ≥ 877.50 €/month (rule from 1 Aug 2026).",CF),
 # Germany, bachelor
 ("DE","uni_assist","L1","passport",False,"Valid passport.",UA),
 ("DE","uni_assist","L1","bac_certificate",True,"Bac certificate — certified copy + certified German or English translation.",UA),
 ("DE","uni_assist","L1","bac_transcript",True,"Bac transcript — certified copy + translation.",UA),
 ("DE","uni_assist","L1","transcript",True,"Transcript of university studies in Algeria if used for direct admission (else Studienkolleg route).",UA),
 ("DE","uni_assist","L1","language_certificate",False,"German: DSH-2 / TestDaF 4×4 for German-taught; English certificate for English-taught.",UA),
 ("DE","uni_assist","L1","vpd",False,"uni-assist preliminary review (VPD) when the university requires it.",UA),
 ("DE","uni_assist","L1","cv",False,"Tabular CV.",UA),
 ("DE","uni_assist","L1","motivation_letter",False,"Required by some programmes (e.g. TUM Management & Technology).",UA),
 ("DE","uni_assist","L1","proof_of_funds",False,"Blocked account 11 904 €/year (2026) for the visa.",UA),
 ("DE","uni_assist","L1","health_insurance",False,"Proof of health insurance for enrolment.",UA),
 # Germany, master
 ("DE","uni_assist","M1;M2","passport",False,"Valid passport.",UA),
 ("DE","uni_assist","M1;M2","bac_certificate",True,"Bac certificate — certified copy + translation.",UA),
 ("DE","uni_assist","M1;M2","transcript",True,"Transcripts of all university years — certified copy + translation.",UA),
 ("DE","uni_assist","M1;M2","diploma",True,"Bachelor / licence diploma — certified copy + translation.",UA),
 ("DE","uni_assist","M1;M2","language_certificate",False,"IELTS / TOEFL / Cambridge at the level required (B1-C1 depending on programme).",UA),
 ("DE","uni_assist","M1;M2","vpd",False,"uni-assist VPD when the university requires it.",UA),
 ("DE","uni_assist","M1;M2","cv",False,"Tabular CV.",UA),
 ("DE","uni_assist","M1;M2","motivation_letter",False,"Letter of motivation.",UA),
 ("DE","uni_assist","M1;M2","recommendation_letter",False,"Required by some programmes.",UA),
 ("DE","uni_assist","M1;M2","proof_of_funds",False,"Blocked account 11 904 €/year (2026) for the visa.",UA),
 ("DE","uni_assist","M1;M2","health_insurance",False,"Proof of health insurance for enrolment.",UA),
 # Türkiye, bachelor
 ("TR","direct","L1","passport",False,"Valid passport.",MT),
 ("TR","direct","L1","bac_certificate",True,"High-school diploma (bac); equivalence (denklik) is completed after admission.",MT),
 ("TR","direct","L1","bac_transcript",True,"Bac transcript; an SAT or TR-YÖS score strengthens the application.",MT),
 ("TR","direct","L1","transcript",True,"High-school transcripts.",MT),
 ("TR","direct","L1","language_certificate",False,"TOEFL / IELTS / PTE, otherwise the university's English exam or prep year.",MT),
 ("TR","direct","L1","id_photo",False,"Recent ID photo.",MT),
 ("TR","direct","L1","health_insurance",False,"GSS or private insurance (needed for the residence permit).",MT),
 # Türkiye, master
 ("TR","direct","M1;M2","passport",False,"Valid passport.",MT),
 ("TR","direct","M1;M2","bac_certificate",True,"High-school diploma.",MT),
 ("TR","direct","M1;M2","transcript",True,"University transcripts (English or Turkish translation).",MT),
 ("TR","direct","M1;M2","diploma",True,"Bachelor / licence diploma.",MT),
 ("TR","direct","M1;M2","language_certificate",False,"TOEFL / IELTS at the level required.",MT),
 ("TR","direct","M1;M2","cv",False,"CV.",MT),
 ("TR","direct","M1;M2","motivation_letter",False,"Statement of purpose.",MT),
 ("TR","direct","M1;M2","recommendation_letter",False,"Usually two letters.",MT),
 ("TR","direct","M1;M2","health_insurance",False,"GSS or private insurance.",MT),
]

def w(name, header, rows):
    with open(os.path.join(D, name), "w", newline="", encoding="utf-8") as f:
        o = csv.writer(f); o.writerow(header); o.writerows(rows)
    print(f"{name}: {len(rows)} rows")

if __name__ == "__main__":
    w("countries.csv", ["code","name_fr","name_ar","procedure","visa_requirements","financial_proof_rule","source_url","updated_at"],
      [c + (TODAY,) for c in COUNTRIES])
    w("costs_fallback.csv", ["country_code","city","category","scenario","period","amount_eur","amount_min","amount_max","sample_size","source_urls","amount_basis","notes"],
      [[("" if v is None else v) for v in r] for r in C])
    w("trusted_sources.csv", ["domain","kind","country_code","city","active","why"], [(a, b, c, d, "true", f) for a, b, c, d, f in T])
    w("doc_requirements.csv", ["country_code","procedure","levels","doc_type","translation_needed","notes","source_url"],
      [(a, b, c, d, "true" if t else "false", n, u) for a, b, c, d, t, n, u in DOCS])
