"""DD-06: 10 synthetic CVs + 1 bac transcript + expected.json (ground truth for the AI-02 eval).

All people, schools and contacts are invented. Universities are marked "(fictive)". Emails use example.com.
`expected` lists every R1 academic field; null = the document does not state it (the extractor must return
null / "missing", never a guess). Self-described language levels without a CEFR level ("courant", "bon niveau")
are null on purpose; an explicit self-assessed CEFR level is kept.
"""
import json, os, subprocess
from docx import Document
from docx.shared import Pt
from PIL import Image, ImageFilter, ImageDraw, ImageEnhance
import pymupdf, random

D = os.path.join(os.path.dirname(__file__), "..", "sample_cvs")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
os.makedirs(D, exist_ok=True)
FOOT = "Document fictif créé pour les tests Masar Barra — toute ressemblance est fortuite."

CSS = """@page{size:A4;margin:16mm 17mm}body{font:10.5pt/1.45 Calibri,'Segoe UI',Arial,sans-serif;color:#1d2733}
h1{font-size:20pt;margin:0}h2{font-size:11.5pt;text-transform:uppercase;letter-spacing:.5px;color:#0b3b66;border-bottom:1.5px solid #0b3b66;margin:12px 0 5px}
.sub{color:#555;margin:2px 0 8px}table{border-collapse:collapse}td,th{padding:2px 8px 2px 0;vertical-align:top}ul{margin:2px 0;padding-left:18px}
.foot{position:fixed;bottom:0;font-size:7pt;color:#999}.r{direction:rtl;text-align:right;font-family:'Segoe UI',Tahoma,Arial}"""


def pdf(name, body, extra_css="", rtl=False):
    html = f"<!doctype html><html lang='{'ar' if rtl else 'fr'}' dir='{'rtl' if rtl else 'ltr'}'><head><meta charset='utf-8'><style>{CSS}{extra_css}</style></head><body{' class=r' if rtl else ''}>{body}<div class='foot'>{FOOT}</div></body></html>"
    tmp = os.path.join(D, name + ".html"); open(tmp, "w", encoding="utf-8").write(html)
    out = os.path.join(D, name + ".pdf")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={os.path.abspath(out)}",
                    "file:///" + os.path.abspath(tmp).replace("\\", "/")], capture_output=True, timeout=120)
    os.remove(tmp)
    return name + ".pdf"


def head(name, title, contact):
    return f"<h1>{name}</h1><div class='sub'>{title}<br>{contact}</div>"


EXP = []

# 1 — Sara (demo file, clean layout)
EXP.append({"file": pdf("cv_01_sara_belkacem", head("Sara BELKACEM", "Étudiante en Licence 3 Informatique — recherche un Master en science des données",
    "Bir El Djir, Oran · sara.belkacem@example.com · 0550 00 00 01 · née le 12/03/2004") + """
<h2>Formation</h2><table>
<tr><td><b>2026 – 2027</b></td><td>Licence 3 Informatique (en cours) — Université d'Oran Nord (fictive)</td></tr>
<tr><td><b>2025 – 2026</b></td><td>Licence 2 Informatique — moyenne annuelle 13,85/20</td></tr>
<tr><td><b>2024 – 2025</b></td><td>Licence 1 Mathématiques et Informatique — moyenne annuelle 13,20/20</td></tr>
<tr><td><b>Juin 2024</b></td><td>Baccalauréat série Mathématiques — moyenne 15,10/20, mention Bien — Lycée Pasteur d'Oran (fictif)</td></tr></table>
<h2>Langues</h2><ul><li>Arabe : langue maternelle</li><li>Français : TCF tout public, niveau B1 (mai 2026)</li><li>Anglais : IELTS Academic 7.0 (C1), mars 2026</li></ul>
<h2>Projets</h2><ul><li>Application de covoiturage étudiant (Flutter, Firebase) — projet de L2, équipe de 4</li>
<li>Analyse des données de fréquentation de la bibliothèque universitaire (Python, pandas)</li></ul>
<h2>Compétences</h2><p>Python, Java, C, SQL, Git, bases de l'apprentissage automatique (scikit-learn)</p>
<h2>Expérience</h2><ul><li>Été 2025 — Stage d'un mois, saisie et nettoyage de données, bureau d'études Horizon Data (fictif), Oran</li></ul>
<h2>Activités</h2><p>Membre du club scientifique de la faculté ; bénévole « Ramadan solidaire ».</p>"""),
 "doc_kind": "cv", "persona": "Sara (demo)",
 "expected": {"full_name": "Sara BELKACEM", "bac_year": 2024, "bac_stream": "maths", "bac_avg": 15.10, "level": "L3", "major": "informatique",
              "institution": "Université d'Oran Nord (fictive)", "yearly_avgs": [{"year": "L1", "avg": 13.20}, {"year": "L2", "avg": 13.85}],
              "lang_fr": "B1", "lang_en": "C1"}, "tests": "clean layout; level 'en cours' still L3"})

# 2 — yearly averages table
EXP.append({"file": pdf("cv_02_yacine_hamidi", head("Yacine HAMIDI", "Étudiant en Master 1 Génie électrique",
    "Constantine · yacine.hamidi@example.com · 0550 00 00 02") + """
<h2>Parcours universitaire</h2><table border=1 style='border-collapse:collapse'>
<tr><th>Année</th><th>Diplôme / niveau</th><th>Établissement</th><th>Moyenne</th></tr>
<tr><td>2021-2022</td><td>L1 Sciences et Technologies</td><td>Université des Frères du Rhumel (fictive)</td><td>12,40</td></tr>
<tr><td>2022-2023</td><td>L2 Électrotechnique</td><td>idem</td><td>12,95</td></tr>
<tr><td>2023-2024</td><td>L3 Électrotechnique</td><td>idem</td><td>13,60</td></tr>
<tr><td>2024-2025</td><td>Licence obtenue — mention Assez bien</td><td>idem</td><td>—</td></tr>
<tr><td>2025-2026</td><td>M1 Réseaux électriques</td><td>idem</td><td>14,05</td></tr>
<tr><td>2026-2027</td><td>M2 Réseaux électriques (en cours)</td><td>idem</td><td>—</td></tr></table>
<p>Baccalauréat 2021, série Techniques mathématiques (option Génie électrique), moyenne 14,80.</p>
<h2>Langues</h2><ul><li>Français : DALF C1 (2024)</li><li>Anglais : TOEIC 820 (B2), 2025</li></ul>
<h2>Compétences</h2><p>MATLAB/Simulink, PSIM, AutoCAD Electrical, Python</p>
<h2>Stage</h2><p>Stage de fin de licence (2 mois) : maintenance de postes HTA/BT, entreprise de distribution d'électricité (fictive).</p>"""),
 "doc_kind": "cv", "persona": "M1/M2 engineering",
 "expected": {"full_name": "Yacine HAMIDI", "bac_year": 2021, "bac_stream": "tech_maths", "bac_avg": 14.80, "level": "M2", "major": "génie électrique",
              "institution": "Université des Frères du Rhumel (fictive)",
              "yearly_avgs": [{"year": "L1", "avg": 12.40}, {"year": "L2", "avg": 12.95}, {"year": "L3", "avg": 13.60}, {"year": "M1", "avg": 14.05}],
              "lang_fr": "C1", "lang_en": "B2"}, "tests": "averages in a table; title says M1 but the table shows M2 in progress → level M2 should be 'to_confirm'"})

# 3 — DOCX, "en cours", self-described French
doc = Document(); st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(11)
doc.add_heading("Lina ZERROUKI", 0)
doc.add_paragraph("Béjaïa · lina.zerrouki@example.com · 0550 00 00 03")
doc.add_heading("Formation", 1)
doc.add_paragraph("2026 – … : 2e année de Licence Biologie (en cours), Université de la Soummam (fictive)")
doc.add_paragraph("2025 – 2026 : 1re année Sciences de la nature et de la vie — moyenne 12,30")
doc.add_paragraph("2025 : Baccalauréat Sciences expérimentales, moyenne 13,40")
doc.add_heading("Langues", 1)
doc.add_paragraph("Kabyle et arabe : langues maternelles. Français : courant. Anglais : notions.")
doc.add_heading("Compétences", 1)
doc.add_paragraph("Techniques de laboratoire (microscopie, préparation de solutions), Excel, PowerPoint.")
doc.add_heading("Engagement", 1)
doc.add_paragraph("Bénévole au Croissant-Rouge (collectes de sang), 2024-2026.")
doc.add_paragraph(FOOT).runs[0].font.size = Pt(7)
doc.save(os.path.join(D, "cv_03_lina_zerrouki.docx"))
EXP.append({"file": "cv_03_lina_zerrouki.docx", "doc_kind": "cv", "persona": "L2 biology",
 "expected": {"full_name": "Lina ZERROUKI", "bac_year": 2025, "bac_stream": "sciences", "bac_avg": 13.40, "level": "L2", "major": "biologie",
              "institution": "Université de la Soummam (fictive)", "yearly_avgs": [{"year": "L1", "avg": 12.30}], "lang_fr": None, "lang_en": None},
 "tests": "DOCX input; 'courant' and 'notions' are not CEFR levels → null + question"})

# 4 — short CV, many fields missing
EXP.append({"file": pdf("cv_04_rania_saidi", head("Rania SAIDI", "Nouvelle bachelière", "Tlemcen · rania.saidi@example.com") + """
<h2>Formation</h2><p>Baccalauréat 2025 — série Gestion et économie — mention Bien.</p>
<p>2025-2026 : année de préparation aux concours (cours privés de comptabilité).</p>
<h2>Centres d'intérêt</h2><p>Dessin, lecture, couture.</p>"""),
 "doc_kind": "cv", "persona": "short CV",
 "expected": {"full_name": "Rania SAIDI", "bac_year": 2025, "bac_stream": "gestion", "bac_avg": None, "level": "bac", "major": None,
              "institution": None, "yearly_avgs": [], "lang_fr": None, "lang_en": None},
 "tests": "'mention Bien' must NOT be turned into an average; most fields missing"})

# 5 — English CV
EXP.append({"file": pdf("cv_05_karim_meziane", head("Karim MEZIANE", "Master's student in Finance (M2)", "Algiers · karim.meziane@example.com · 0550 00 00 05") + """
<h2>Education</h2><table>
<tr><td><b>2025 – present</b></td><td>Master 2 in Corporate Finance — Higher School of Commerce of Kolea (fictive) — M1 average 14.30/20</td></tr>
<tr><td><b>2020 – 2023</b></td><td>Bachelor (Licence) in Management — same school — final-year average 13.70/20</td></tr>
<tr><td><b>2019</b></td><td>Baccalaureate, Management &amp; Economics stream — 15.20/20</td></tr></table>
<h2>Languages</h2><ul><li>Arabic, Tamazight: native</li><li>English: IELTS Academic 7.5 (2025)</li><li>French: fluent (no certificate)</li></ul>
<h2>Experience</h2><ul><li>2023 – 2025: Junior financial analyst, private distribution company (fictive), Algiers</li></ul>
<h2>Skills</h2><p>Excel/VBA, Power BI, financial modelling, IFRS basics</p>"""),
 "doc_kind": "cv", "persona": "English CV, M2",
 "expected": {"full_name": "Karim MEZIANE", "bac_year": 2019, "bac_stream": "gestion", "bac_avg": 15.20, "level": "M2", "major": "finance",
              "institution": "Higher School of Commerce of Kolea (fictive)", "yearly_avgs": [{"year": "L3", "avg": 13.70}, {"year": "M1", "avg": 14.30}],
              "lang_fr": None, "lang_en": "C1"}, "tests": "English labels; IELTS 7.5 → C1; 'fluent (no certificate)' → null"})

# 6 — Arabic CV (law)
EXP.append({"file": pdf("cv_06_nour_bouzid", """<h1>نور الهدى بوزيد</h1><div class='sub'>طالبة سنة ثالثة ليسانس حقوق<br>باتنة · nour.bouzid@example.com · 0550 00 00 06</div>
<h2>التكوين</h2><ul><li>2026-2027: السنة الثالثة ليسانس حقوق (قيد الدراسة) — جامعة الأوراس (وهمية)</li>
<li>2025-2026: السنة الثانية ليسانس حقوق — المعدل السنوي 12.75</li><li>2024-2025: السنة الأولى حقوق — المعدل السنوي 12.10</li>
<li>2024: شهادة البكالوريا، شعبة آداب وفلسفة، المعدل 14.10</li></ul>
<h2>اللغات</h2><ul><li>العربية: اللغة الأم</li><li>الفرنسية: شهادة DELF B1 (2025)</li><li>الإنجليزية: مستوى مبتدئ</li></ul>
<h2>المهارات</h2><p>البحث القانوني، تحرير المذكرات، Word و Excel</p>
<h2>النشاطات</h2><p>عضو في نادي المحاكاة القضائية بالكلية.</p>""", rtl=True),
 "doc_kind": "cv", "persona": "Arabic CV, law, lettres stream",
 "expected": {"full_name": "Nour El Houda BOUZID", "bac_year": 2024, "bac_stream": "lettres", "bac_avg": 14.10, "level": "L3", "major": "droit",
              "institution": "Université des Aurès (fictive)", "yearly_avgs": [{"year": "L1", "avg": 12.10}, {"year": "L2", "avg": 12.75}],
              "lang_fr": "B1", "lang_en": None}, "tests": "Arabic RTL; name transliteration; 'مستوى مبتدئ' is not CEFR → null"})

# 7 — Arabic CV with Arabic-Indic digits
EXP.append({"file": pdf("cv_07_abdelkader_rahmani", """<h1>عبد القادر رحماني</h1><div class='sub'>طالب سنة أولى رياضيات<br>الجلفة · abdelkader.rahmani@example.com</div>
<h2>الدراسة</h2><ul><li>٢٠٢٥-٢٠٢٦: السنة الأولى ليسانس رياضيات — جامعة الجلفة الجديدة (وهمية) — المعدل ١٣٫٦٠</li>
<li>٢٠٢٦-٢٠٢٧: السنة الثانية رياضيات (قيد الدراسة)</li>
<li>بكالوريا ٢٠٢٥ — شعبة رياضيات — المعدل ١٦٫٣٠ (تقدير جيد جدا)</li></ul>
<h2>اللغات</h2><ul><li>الإنجليزية: B1 (تقييم ذاتي)</li><li>الفرنسية: A2 (تقييم ذاتي)</li></ul>
<h2>المسابقات</h2><p>المشاركة في الأولمبياد الوطني للرياضيات ٢٠٢٤.</p>""", rtl=True),
 "doc_kind": "cv", "persona": "Arabic CV, Arabic-Indic digits",
 "expected": {"full_name": "Abdelkader RAHMANI", "bac_year": 2025, "bac_stream": "maths", "bac_avg": 16.30, "level": "L2", "major": "mathématiques",
              "institution": "Université de Djelfa-Nouvelle (fictive)", "yearly_avgs": [{"year": "L1", "avg": 13.60}], "lang_fr": "A2", "lang_en": "B1"},
 "tests": "Arabic-Indic digits ١٦٫٣٠ → 16.30; explicit self-assessed CEFR kept (low confidence → to_confirm)"})

# 8 — two-column messy layout
TWO = ".grid{display:grid;grid-template-columns:34% 62%;gap:4%}.side{background:#f1ece4;padding:10px;font-size:9.5pt}.side h2{font-size:10pt}"
EXP.append({"file": pdf("cv_08_imane_cherif", """<div class='grid'><div class='side'><h1 style='font-size:16pt'>Imane<br>CHERIF</h1>
<p>Architecture · design durable</p><h2>Contact</h2><p>Blida<br>imane.cherif@example.com</p>
<h2>Langues</h2><p>Français — TCF B2<br>Anglais — A2<br>Arabe — natif</p><h2>Logiciels</h2><p>ArchiCAD, SketchUp, Revit, Photoshop</p>
<h2>Bac</h2><p>2023 · Mathématiques<br>13,90 / 20</p></div>
<div><h2>Études</h2><p><b>Licence d'architecture — 3e année</b><br>Institut d'architecture de la Mitidja (fictif) · 2025-2026 → 2026-2027</p>
<p>Résultats : 1re année 12,60 · 2e année 13,10</p><h2>Ateliers &amp; projets</h2><ul><li>Réhabilitation d'une maison de la Casbah (atelier 2e année)</li><li>Concours étudiant « habitat bioclimatique », 2e prix régional</li></ul>
<h2>Expérience</h2><p>Juillet 2025 — stage d'observation, bureau d'architecture (fictif), Blida</p></div></div>""", TWO),
 "doc_kind": "cv", "persona": "two-column design",
 "expected": {"full_name": "Imane CHERIF", "bac_year": 2023, "bac_stream": "maths", "bac_avg": 13.90, "level": "L3", "major": "architecture",
              "institution": "Institut d'architecture de la Mitidja (fictif)", "yearly_avgs": [{"year": "L1", "avg": 12.60}, {"year": "L2", "avg": 13.10}],
              "lang_fr": "B2", "lang_en": "A2"}, "tests": "bac info in a sidebar; reading order across columns"})

# 9 — will be photographed
EXP.append({"file": pdf("cv_09_walid_khelifi_source", head("Walid KHELIFI", "Étudiant en Licence 3 Informatique", "Sétif · walid.khelifi@example.com · 0550 00 00 09") + """
<h2>Formation</h2><ul><li>2026-2027 : L3 Informatique (en cours) — Université des Hauts-Plateaux (fictive)</li>
<li>2025-2026 : L2 Informatique — moyenne 12,90</li><li>2024-2025 : L1 MI — moyenne 12,45</li>
<li>2024 : Baccalauréat Techniques mathématiques (génie électrique) — 14,50</li></ul>
<h2>Langues</h2><ul><li>Français : TCF B2 (2026)</li><li>Anglais : lu, écrit</li></ul>
<h2>Compétences</h2><p>C++, Java, développement web (HTML/CSS/JS), Linux</p>"""),
 "doc_kind": "cv", "persona": "photo source", "expected": None, "tests": "source of the photo; not used in the eval"})

# 10 — no language section at all
EXP.append({"file": pdf("cv_10_sofiane_ait_ahmed", head("Sofiane AÏT AHMED", "Master 1 Mathématiques appliquées", "Tizi Ouzou · sofiane.aitahmed@example.com") + """
<h2>Formation</h2><ul><li>2026-2027 : Master 1 Mathématiques appliquées et statistique (en cours) — Université du Djurdjura (fictive)</li>
<li>2023-2026 : Licence Mathématiques — moyenne de L3 : 14,10</li><li>2020 : Baccalauréat Mathématiques — 15,60</li></ul>
<h2>Compétences</h2><p>R, Python (NumPy, SciPy), LaTeX, statistique inférentielle</p>
<h2>Expérience</h2><p>2021-2023 : cours de soutien en mathématiques (lycéens)</p>"""),
 "doc_kind": "cv", "persona": "no languages",
 "expected": {"full_name": "Sofiane AÏT AHMED", "bac_year": 2020, "bac_stream": "maths", "bac_avg": 15.60, "level": "M1", "major": "mathématiques appliquées",
              "institution": "Université du Djurdjura (fictive)", "yearly_avgs": [{"year": "L3", "avg": 14.10}], "lang_fr": None, "lang_en": None},
 "tests": "no language section → lang_fr/lang_en must be null, not invented; gap 2020-2023 is fine"})

# photo of CV 9 (vision path)
src = os.path.join(D, "cv_09_walid_khelifi_source.pdf")
pg = pymupdf.open(src)[0].get_pixmap(dpi=110)
img = Image.frombytes("RGB", (pg.width, pg.height), pg.samples)
w, h = img.size
bg = Image.new("RGB", (int(w * 1.18), int(h * 1.12)), (118, 96, 74))  # wooden table
paper = img.rotate(-3.2, expand=True, fillcolor=(118, 96, 74))
bg.paste(paper, (int(w * 0.07), int(h * 0.04)))
shade = Image.new("L", bg.size, 0); dr = ImageDraw.Draw(shade)
for i in range(bg.size[0]):
    dr.line([(i, 0), (i, bg.size[1])], fill=int(70 * i / bg.size[0]))
bg = Image.composite(Image.new("RGB", bg.size, (0, 0, 0)), bg, shade.point(lambda v: v // 2))
bg = ImageEnhance.Contrast(bg).enhance(0.9).filter(ImageFilter.GaussianBlur(0.6))
random.seed(9)
px = bg.load()
for _ in range(25000):
    x, y = random.randrange(bg.size[0]), random.randrange(bg.size[1]); r, g, b = px[x, y]; n = random.randint(-18, 18)
    px[x, y] = (max(0, min(255, r + n)), max(0, min(255, g + n)), max(0, min(255, b + n)))
bg.save(os.path.join(D, "cv_09_walid_khelifi_photo.jpg"), quality=72)
EXP.append({"file": "cv_09_walid_khelifi_photo.jpg", "doc_kind": "cv", "persona": "phone photo",
 "expected": {"full_name": "Walid KHELIFI", "bac_year": 2024, "bac_stream": "tech_maths", "bac_avg": 14.50, "level": "L3", "major": "informatique",
              "institution": "Université des Hauts-Plateaux (fictive)", "yearly_avgs": [{"year": "L1", "avg": 12.45}, {"year": "L2", "avg": 12.90}],
              "lang_fr": "B2", "lang_en": None}, "tests": "phone photo (tilt, shadow, noise); only used if AI-00 confirms vision; 'lu, écrit' → null"})

# bac transcript — Amine (US-03). Coefficients of the Mathématiques stream; weighted average = 14.20.
SUBJ = [("Mathématiques", 7, 17.50), ("Sciences physiques", 6, 14.75), ("Sciences naturelles", 2, 12.00), ("Langue arabe", 3, 12.50),
        ("Langue française", 2, 11.00), ("Langue anglaise", 2, 12.50), ("Philosophie", 2, 10.65), ("Histoire-Géographie", 2, 13.00),
        ("Sciences islamiques", 2, 14.50), ("Éducation physique", 1, 16.00)]
tot = sum(c * n for _, c, n in SUBJ); coef = sum(c for _, c, _ in SUBJ); avg = round(tot / coef, 2)
rows = "".join(f"<tr><td>{s}</td><td>{c}</td><td>{n:.2f}</td><td>{c*n:.2f}</td></tr>" for s, c, n in SUBJ)
EXP.append({"file": pdf("bac_transcript_amine_haddad", f"""
<div style='border:3px double #333;padding:14px'><div style='text-align:center'><b>RELEVÉ DE NOTES DU BACCALAURÉAT — SESSION JUIN 2026</b><br>
<span style='color:#b00;font-weight:bold'>SPÉCIMEN — DOCUMENT FICTIF DE TEST — SANS VALEUR</span></div><br>
<table><tr><td>Nom et prénom :</td><td><b>HADDAD Amine</b></td></tr><tr><td>Date de naissance :</td><td>07/02/2008 à Sétif</td></tr>
<tr><td>Série :</td><td><b>Mathématiques</b></td></tr><tr><td>Centre d'examen :</td><td>Lycée des Hauts-Plateaux (fictif), Sétif</td></tr>
<tr><td>N° d'inscription :</td><td>TEST-2026-0000</td></tr></table><br>
<table border=1 style='border-collapse:collapse;width:100%'><tr><th>Matière</th><th>Coefficient</th><th>Note /20</th><th>Note × coef.</th></tr>{rows}
<tr><td><b>Total</b></td><td><b>{coef}</b></td><td></td><td><b>{tot:.2f}</b></td></tr></table><br>
<p><b>Moyenne générale : {avg:.2f} / 20 — Mention : Bien — ADMIS</b></p></div>"""),
 "doc_kind": "bac_transcript", "persona": "Amine (demo, no CV)",
 "expected": {"full_name": "Amine HADDAD", "bac_year": 2026, "bac_stream": "maths", "bac_avg": avg, "level": "bac", "major": None, "institution": None,
              "yearly_avgs": [], "lang_fr": None, "lang_en": None}, "tests": "US-03 transcript path; weighted average must equal the printed one"})

json.dump({"note": "Ground truth for the CV/transcript extraction eval (AI-02). null = not stated in the document.", "items": EXP},
          open(os.path.join(D, "expected.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(EXP), "files; Amine bac average =", avg)
