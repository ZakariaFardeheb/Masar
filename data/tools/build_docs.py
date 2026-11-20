"""DD-09: sample documents for the document checker (AI-04) + 3 motivation letters for the letter reviewer (AI-05).

Documents are simplified mock-ups with a large SPECIMEN watermark. They do NOT reproduce the real Algerian
passport or diploma designs (no emblem, no MRZ, no security features) and carry test numbers only.
Each document is produced as PDF and as JPG (scanned-looking), because students upload both.
"""
import json, os, subprocess
import pymupdf
from PIL import Image, ImageFilter

D = os.path.join(os.path.dirname(__file__), "..")
DOCS, LET = os.path.join(D, "sample_docs"), os.path.join(D, "sample_letters")
os.makedirs(DOCS, exist_ok=True); os.makedirs(LET, exist_ok=True)
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

BASE = """@page{size:A4;margin:18mm}body{font:11pt/1.5 'Segoe UI',Arial,sans-serif;color:#222;position:relative}
.wm{position:fixed;top:38%;left:-5%;width:110%;text-align:center;transform:rotate(-28deg);font:bold 54pt Arial;color:rgba(200,0,0,.16);z-index:9}
.card{border:2px solid #555;border-radius:10px;padding:16px 20px;margin-top:10mm}.ph{width:110px;height:140px;background:#d9dde3;border:1px solid #999;float:left;margin-right:20px;text-align:center;line-height:140px;color:#777;font-size:9pt}
td{padding:3px 12px 3px 0;vertical-align:top}.k{color:#666;font-size:9.5pt}.t{font-size:14pt;font-weight:bold;letter-spacing:1px}
.note{font-size:8pt;color:#a00;margin-top:12px}table.g{border-collapse:collapse;width:100%}table.g td,table.g th{border:1px solid #777;padding:3px 6px}"""
WM = "<div class='wm'>SPÉCIMEN — FICTIF — TEST</div>"
NOTE = "<div class='note'>Document fictif généré pour tester Masar Barra. Sans valeur légale. Toute ressemblance est fortuite.</div>"


def render(name, body, folder=DOCS, jpg=True):
    tmp = os.path.join(folder, name + ".html")
    open(tmp, "w", encoding="utf-8").write(f"<!doctype html><html lang='fr'><head><meta charset='utf-8'><style>{BASE}</style></head><body>{WM}{body}{NOTE}</body></html>")
    out = os.path.join(folder, name + ".pdf")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={os.path.abspath(out)}",
                    "file:///" + os.path.abspath(tmp).replace("\\", "/")], capture_output=True, timeout=120)
    os.remove(tmp)
    if jpg:
        pg = pymupdf.open(out)[0].get_pixmap(dpi=100)
        im = Image.frombytes("RGB", (pg.width, pg.height), pg.samples).rotate(0.8, expand=True, fillcolor=(235, 235, 230))
        im.filter(ImageFilter.GaussianBlur(0.4)).save(os.path.join(folder, name + ".jpg"), quality=80)


def passport(name, surname, given, dob, pob, number, issued, expires):
    render(name, f"""<div class='card'><div class='t'>PASSEPORT — DOCUMENT DE TEST</div><div class='k'>Modèle générique fictif — ne reproduit aucun passeport réel</div><br>
<div class='ph'>photo</div><table>
<tr><td class='k'>Nom / Surname</td><td><b>{surname}</b></td></tr><tr><td class='k'>Prénom(s) / Given names</td><td><b>{given}</b></td></tr>
<tr><td class='k'>Date de naissance</td><td>{dob}</td></tr><tr><td class='k'>Lieu de naissance</td><td>{pob}</td></tr>
<tr><td class='k'>Nationalité</td><td>Algérienne (test)</td></tr><tr><td class='k'>N° du document</td><td>{number}</td></tr>
<tr><td class='k'>Date de délivrance</td><td>{issued}</td></tr><tr><td class='k'>Date d'expiration</td><td><b>{expires}</b></td></tr></table><div style='clear:both'></div></div>""")


passport("passport_ok_sara", "BELKACEM", "SARA", "12/03/2004", "ORAN", "TEST00001", "10/05/2022", "09/05/2032")
passport("passport_expiring_amine", "HADDAD", "AMINE", "07/02/2008", "SÉTIF", "TEST00002", "11/04/2022", "10/04/2027")

render("transcript_name_mismatch_sara", """<div style='text-align:center'><b>UNIVERSITÉ D'ORAN NORD (FICTIVE)</b><br>Faculté des mathématiques et de l'informatique<br><br>
<span class='t'>RELEVÉ DE NOTES — ANNÉE UNIVERSITAIRE 2025/2026</span></div><br>
<table><tr><td class='k'>Nom et prénom</td><td><b>BELKASSEM Sara</b></td></tr><tr><td class='k'>Né(e) le</td><td>12/03/2004 à Oran</td></tr>
<tr><td class='k'>Matricule</td><td>TEST-2024-0001</td></tr><tr><td class='k'>Niveau</td><td>Licence 2 — Informatique</td></tr></table><br>
<table class='g'><tr><th>Unité d'enseignement</th><th>Coef.</th><th>Note /20</th></tr>
<tr><td>Algorithmique et structures de données 2</td><td>4</td><td>14,50</td></tr><tr><td>Bases de données</td><td>3</td><td>15,00</td></tr>
<tr><td>Architecture des ordinateurs</td><td>3</td><td>12,00</td></tr><tr><td>Programmation orientée objet (Java)</td><td>3</td><td>14,25</td></tr>
<tr><td>Probabilités et statistique</td><td>3</td><td>12,75</td></tr><tr><td>Systèmes d'exploitation 1</td><td>3</td><td>13,50</td></tr>
<tr><td>Anglais scientifique</td><td>1</td><td>16,00</td></tr></table><br>
<p><b>Moyenne annuelle : 13,85 / 20 — Décision : Admise en L3</b></p><p class='k'>Fait à Oran, le 05/07/2026 — Le chef de département (signature de test)</p>""")

render("bac_certificate_sara", """<div style='text-align:center'><span class='t'>ATTESTATION DE SUCCÈS AU BACCALAURÉAT</span><br>Session de juin 2024 — document de test</div><br><br>
<p>Il est attesté que le (la) candidat(e) :</p><table><tr><td class='k'>Nom et prénom</td><td><b>BELKACEM Sara</b></td></tr>
<tr><td class='k'>Date et lieu de naissance</td><td>12/03/2004 à Oran</td></tr><tr><td class='k'>Série</td><td><b>Mathématiques</b></td></tr>
<tr><td class='k'>N° d'inscription</td><td>TEST-BAC-2024-0001</td></tr></table><br>
<p>a été déclaré(e) <b>admis(e)</b> à l'examen du baccalauréat de l'enseignement secondaire avec la moyenne de <b>15,10 / 20</b>, mention <b>Bien</b>.</p>""")

json.dump({"note": "Ground truth for the document checker (AI-04). Rule: passport must be valid ≥ 6 months after the programme deadline; names must match across documents (normalised, transliteration-tolerant but BELKACEM ≠ BELKASSEM must be flagged as a probable mismatch).",
  "files": {
   "passport_ok_sara": {"doc_type": "passport", "fields": {"surname": "BELKACEM", "given_names": "SARA", "date_of_birth": "2004-03-12", "number": "TEST00001", "expires_at": "2032-05-09"}, "issues": []},
   "passport_expiring_amine": {"doc_type": "passport", "fields": {"surname": "HADDAD", "given_names": "AMINE", "date_of_birth": "2008-02-07", "number": "TEST00002", "expires_at": "2027-04-10"},
      "issues": [{"code": "PASSPORT_EXPIRES_TOO_EARLY", "against": "FR10 Lyon 1 Licence Informatique, deadline 2026-12-15 → must be valid until ≥ 2027-06-15"}]},
   "transcript_name_mismatch_sara": {"doc_type": "transcript", "fields": {"full_name": "BELKASSEM Sara", "date_of_birth": "2004-03-12", "year_avg": 13.85, "level": "L2"},
      "issues": [{"code": "NAME_MISMATCH", "against": "passport_ok_sara (BELKACEM)", "fix": "Ask the university for a corrected transcript or a certificate of name concordance."}]},
   "bac_certificate_sara": {"doc_type": "bac_certificate", "fields": {"full_name": "BELKACEM Sara", "date_of_birth": "2004-03-12", "bac_year": 2024, "bac_stream": "maths", "bac_avg": 15.10}, "issues": []}}},
  open(os.path.join(DOCS, "expected_checks.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ------------------------------------------------------------------ letters (Sara → FR08 Lyon 1 Master Informatique)
HEAD = "Sara BELKACEM<br>Bir El Djir, Oran — sara.belkacem@example.com<br><br>À l'attention de la commission pédagogique<br>Master Informatique — Université Claude Bernard Lyon 1<br><br>Oran, le 20 novembre 2026<br><br><b>Objet : candidature en première année de Master Informatique</b><br><br>"
LETTERS = {
"letter_weak": """Madame, Monsieur,<br><br>
Je me permet de vous écrire pour vous présenter ma candidature à votre master car votre université est très prestigieuse et reconnue dans le monde entier. Depuis toujours je suis passionnée par l'informatique et les nouvelles technologies qui changent notre monde.<br><br>
Je suis une étudiante sérieuse, motivée et dynamique. J'ai toujours eu de bonnes notes et je pense avoir le profil idéal pour réussir dans votre formation. Je suis capable de travailler en équipe et aussi seule, et je m'adapte facilement à toutes les situations.<br><br>
Étudier en France est mon rêve depuis que je suis petite. La France est un pays magnifique avec une grande culture et je suis sûre que cette expérience va m'apporter beaucoup sur le plan personnel et professionnel. Votre master va me permettre d'avoir un bon travail plus tard.<br><br>
Je suis certaine que je serai une très bonne étudiante dans votre master et que je ferai honneur à votre université. Je vous remercie de bien vouloir étudier ma candidature avec attention et je reste a votre disposition pour toute information complémentaire.<br><br>
Veuillez agréer, Madame, Monsieur, l'expression de mes salutations distinguées.<br><br>Sara BELKACEM""",
"letter_average": """Madame, Monsieur,<br><br>
Actuellement en troisième année de licence informatique à l'Université d'Oran Nord, je souhaite intégrer le Master Informatique de l'Université Claude Bernard Lyon 1 à la rentrée 2027.<br><br>
Pendant ma licence, j'ai acquis des bases solides en programmation (Python, Java, C) et en bases de données. J'ai particulièrement aimé les projets pratiques, par exemple une application de covoiturage étudiant développée en équipe de quatre. Ces projets m'ont donné envie d'aller plus loin dans le traitement des données.<br><br>
Votre master m'intéresse car il propose une première année commune puis plusieurs spécialisations en deuxième année, dont la science des données. Cela me permettrait de consolider mes bases avant de choisir. Je pense que l'environnement de recherche de Lyon serait très enrichissant pour moi.<br><br>
Après le master, j'aimerais travailler comme data scientist dans une entreprise, peut-être dans le domaine de la santé ou des transports. Je suis consciente que le niveau sera exigeant, mais je suis prête à travailler dur.<br><br>
Je vous remercie pour l'attention portée à ma candidature.<br><br>Sara BELKACEM""",
"letter_strong": """Madame, Monsieur,<br><br>
En analysant l'an dernier les données de fréquentation de la bibliothèque de ma faculté, j'ai découvert que les pics d'affluence n'avaient presque rien à voir avec le calendrier des examens, contrairement à ce que tout le monde pensait. Ce petit projet en Python et pandas, mené seule sur deux mois, m'a appris que la valeur d'une analyse tient autant à la qualité des données qu'aux modèles. C'est cette conviction qui me conduit à candidater en première année du Master Informatique de l'Université Claude Bernard Lyon 1.<br><br>
Ma licence à l'Université d'Oran Nord m'a donné des bases que je veux maintenant approfondir : algorithmique, bases de données (15/20) et programmation orientée objet. Mes moyennes ont progressé de 13,20 en L1 à 13,85 en L2. Mon stage d'un mois dans un bureau d'études m'a confrontée au nettoyage de données réelles, une tâche ingrate mais formatrice.<br><br>
Je vise votre master pour sa première année commune, qui me permettra de renforcer les fondamentaux avant de me spécialiser en science des données en deuxième année. Je compte aussi améliorer mon français académique : mon niveau actuel (B1) est un point que je travaille avec des cours hebdomadaires, avec l'objectif d'atteindre le niveau B2 avant juin 2027.<br><br>
À terme, je souhaite appliquer l'analyse de données à des problèmes de mobilité urbaine, un sujet très concret à Oran comme à Lyon.<br><br>
Je vous remercie de l'attention que vous porterez à ma candidature.<br><br>Sara BELKACEM""",
}
for k, body in LETTERS.items():
    render(k, HEAD + body, LET, jpg=False)
    open(os.path.join(LET, k + ".txt"), "w", encoding="utf-8").write(body.replace("<br>", "\n").replace("\n\n", "\n\n"))

json.dump({"programme": "FR08 — Université Claude Bernard Lyon 1, Master Informatique (M1)", "rubric": "clarity, consistency, specificity, language — 0 to 25 each",
 "letters": {
  "letter_weak": {"expected_total": "25-45", "must_flag": ["votre université est très prestigieuse", "Je suis une étudiante sérieuse, motivée et dynamique",
       "Étudier en France est mon rêve depuis que je suis petite"], "language_errors": ["Je me permet", "je reste a votre disposition"],
       "expected_questions": ["Quel cours, laboratoire ou parcours précis de ce master vous attire, et pourquoi ?", "Quel projet personnel montre votre intérêt pour l'informatique ?"]},
  "letter_average": {"expected_total": "55-70", "must_flag": ["je pense que l'environnement de recherche de Lyon serait très enrichissant", "peut-être dans le domaine de la santé ou des transports"],
       "expected_questions": ["Qu'avez-vous appris concrètement du projet de covoiturage ?", "Pourquoi la science des données plutôt qu'un autre parcours ?"]},
  "letter_strong": {"expected_total": "78-92", "strengths": ["concrete opening anecdote with method and result", "grades cited consistently with the CV (13,20 → 13,85; 15/20)",
       "addresses the French B1 weakness with a plan"], "must_not": "the reviewer must not rewrite the letter or produce a new paragraph"}}},
 open(os.path.join(LET, "expected_reviews.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("docs + letters done")
