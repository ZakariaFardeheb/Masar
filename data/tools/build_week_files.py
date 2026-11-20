"""Generates the admin's weekly offers files from programmes.csv (DD-03). Never edit the outputs by hand.

programmes_week_47.xlsx / .pdf : the 50 seed programmes (unchanged → importer marks them `skip`)
                                 + the `update_47` row with its real deadline extension (30 Nov → 22 Dec 2026)
                                 + the `new_city_47` row (Grenoble, not in the seed) = 51 rows.
programmes_week_48.xlsx        : week 47 + 3 changed deadlines. THESE 3 CHANGES ARE SYNTHETIC TEST VALUES
                                 for the importer's update detection — never publish week 48 outside the demo.
Headers and values are written the way a human admin would (French labels), on purpose: AI-06 has to map
headers and normalise values (see README.md, "Weekly file → schema mapping").
"""
import csv, os, subprocess, datetime as dt, html
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

D = os.path.join(os.path.dirname(__file__), "..")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

COUNTRY = {"FR": "France", "DE": "Allemagne", "TR": "Turquie"}
LEVEL = {"L1": "Licence 1", "L3": "Licence 3", "M1": "Master 1", "M2": "Master 2"}
LANG = {"fr": "Français", "en": "Anglais", "de": "Allemand", "tr": "Turc"}
STREAM = {"sciences": "Sciences exp.", "maths": "Mathématiques", "tech_maths": "Techniques maths", "gestion": "Gestion-économie",
          "lettres": "Lettres-philo", "langues": "Langues étrangères"}
FAMILY = {"computer_science": "Informatique", "engineering": "Ingénierie", "maths_physics": "Maths-physique",
          "biology_health": "Biologie-santé", "business_economics": "Économie-gestion", "law_politics": "Droit-sciences po",
          "languages_humanities": "Lettres-langues", "architecture_design": "Architecture-design"}
HEAD = ["Réf.", "Établissement", "Pays", "Ville", "Intitulé de la formation", "Niveau d'entrée", "Langue d'enseignement",
        "Moyenne min. (/20)", "Niveau de langue exigé", "Filières bac acceptées", "Domaine", "Frais de scolarité (€/an)",
        "Frais de dossier (€)", "Date limite", "Rentrée", "Lien officiel"]

W48_CHANGES = {"DE01": "2027-05-15", "DE02": "2027-05-15", "TR05": "2027-04-30"}  # synthetic test values


def load():
    return list(csv.DictReader(open(os.path.join(D, "programmes.csv"), encoding="utf-8")))


def week_rows(rows, week):
    out = []
    for r in rows:
        roles = r["demo_role"].split(";")
        if r["in_seed"] != "y" and "new_city_47" not in roles:
            continue
        r = dict(r)
        if "update_47" in roles:
            r["deadline"] = "2026-12-22"
        if week == 48 and r["program_key"] in W48_CHANGES:
            r["deadline"] = W48_CHANGES[r["program_key"]]
        out.append(r)
    return out


def human(r):
    return [r["program_key"], r["institution"], COUNTRY[r["country"]], r["city"], r["title"], LEVEL[r["level"]], LANG[r["language"]],
            float(r["min_avg"]), r["required_lang_level"], ", ".join(STREAM[s] for s in r["eligible_streams"].split(";")),
            FAMILY[r["field_family"]], float(r["tuition_eur"]), float(r["application_fee_eur"]),
            dt.date.fromisoformat(r["deadline"]), r["intake"], r["source_url"]]


def xlsx(rows, week, path):
    wb = Workbook(); ws = wb.active; ws.title = f"Offres S{week}"
    ws.append(HEAD)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="0B3B66"); c.alignment = Alignment(wrap_text=True, vertical="top")
    for r in rows:
        ws.append(human(r))
    widths = [6, 34, 10, 12, 52, 11, 11, 9, 9, 34, 16, 12, 10, 12, 9, 60]
    for i, wdt in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = wdt
    for row in ws.iter_rows(min_row=2):
        row[13].number_format = "DD/MM/YYYY"; row[11].number_format = "#,##0.00"; row[12].number_format = "#,##0.00"
    ws.freeze_panes = "B2"
    info = wb.create_sheet("À lire")
    for line in [f"Offres de la semaine {week} — fichier de démonstration Masar Barra (données préparées le 20/11/2026).",
                 "Une ligne = une formation. Les frais sont annuels, en euros, pour un étudiant non européen.",
                 "Moyenne min. : estimée sur 20 quand l'établissement ne publie pas de seuil.",
                 "Source et date de vérification : voir la colonne « Lien officiel »."] + (
                ["ATTENTION : 3 dates limites modifiées dans ce fichier sont des valeurs de TEST (DE01, DE02, TR05)."] if week == 48 else []):
        info.append([line])
    info.column_dimensions["A"].width = 110
    wb.save(path)


def pdf(rows, week, path):
    trs = "".join("<tr>" + "".join(f"<td>{html.escape(str(v if not isinstance(v, dt.date) else v.strftime('%d/%m/%Y')))}</td>"
                                   for v in human(r)[:15]) + "</tr>" for r in rows)
    doc = f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Offres semaine {week}</title><style>
@page {{ size: A4 landscape; margin: 10mm; @bottom-right {{ content: "page " counter(page) " / " counter(pages); font: 7pt Arial; }} }}
body {{ font: 7.2pt Arial, sans-serif; }} h1 {{ font-size: 12pt; margin: 0 0 1mm; }} p {{ margin: 0 0 2mm; }}
table {{ border-collapse: collapse; width: 100%; }} th, td {{ border: 1px solid #999; padding: 1px 3px; vertical-align: top; }}
th {{ background: #0b3b66; color: #fff; }} thead {{ display: table-header-group; }} tr {{ break-inside: avoid; }}
</style></head><body><h1>Offres de formations — semaine {week} (2026)</h1>
<p>Document de démonstration Masar Barra. Frais annuels en euros pour étudiants non européens. Liens officiels dans la version Excel.</p>
<table><thead><tr>{''.join(f'<th>{html.escape(h)}</th>' for h in HEAD[:15])}</tr></thead><tbody>{trs}</tbody></table></body></html>"""
    tmp = path.replace(".pdf", ".html")
    open(tmp, "w", encoding="utf-8").write(doc)
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={os.path.abspath(path)}",
                    "file:///" + os.path.abspath(tmp).replace("\\", "/")], capture_output=True, timeout=120)
    os.remove(tmp)


if __name__ == "__main__":
    rows = load()
    w47, w48 = week_rows(rows, 47), week_rows(rows, 48)
    xlsx(w47, 47, os.path.join(D, "programmes_week_47.xlsx"))
    pdf(w47, 47, os.path.join(D, "programmes_week_47.pdf"))
    xlsx(w48, 48, os.path.join(D, "programmes_week_48.xlsx"))
    print(f"week 47: {len(w47)} rows (xlsx + pdf); week 48: {len(w48)} rows")
