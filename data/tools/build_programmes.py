"""Builds data/programmes.csv — the master catalogue (DD-02 / DD-03).

Every row cites its programme page (`source_url`). Shared facts are cited once below.
Research date: 2026-11-20. Rates: ECB reference 2026-11-19 (USD→EUR 0.90975).

FRANCE (Études en France procedure, Campus France Algérie)
  * Non-DAP deadline (L2/L3/master): 22 Dec 2026 (extended from 30 Nov 2026 on 9 Nov 2026)
    https://www.algerie360.com/etudes-france-prolongation-candidatures-hors-dap-2026/
  * DAP deadline (first-year licence): 15 Dec 2026 — single press source, marked `projected`.
  * Tuition for non-EU students: differentiated fees 2 902 € (licence) / 3 950 € (master) in 2026-27,
    and "all non-EU students are liable in 2027-28 unless exempted"
    https://u-paris.fr/droits-dinscription-tarifs-exonerations
    + CVEC 105 € (2026-27) https://www.service-public.gouv.fr/particuliers/vosdroits/F2865
    → 3 007 € (licence) / 4 055 € (master) per year. Sorbonne Université, Lille and Grenoble-Alpes
    exempted non-EU students in 2026-27; their 2027-28 policy is not published (see notes).
  * Language: B2 French is the usual Études en France requirement (TCF/DELF) unless stated.
GERMANY: DAAD International Programmes database (each programme's DAAD entry is cited in notes);
  tuition_eur = 2 × (tuition per semester + semester contribution).
TÜRKİYE: METU 2026-27 international fees (per semester): Engineering/Science 1 200 USD, Economics 800 USD,
  graduate 375 USD — https://iso.metu.edu.tr/en/system/files/2026-2027_tuition_fees_14092026.pdf
  Bilkent 2026 intake 18 400 USD/year — https://w3.bilkent.edu.tr/bilkent/international-and-other-students-tuition-fees/
  Boğaziçi 2026-27 intake per semester: Engineering 5 000 USD, Science 4 000 USD, Econ. & Admin. 5 000 USD —
  https://mediastore.cc.bogazici.edu.tr/web/userfiles/files/T121621-tuition_fees_for_international_undergraduate_and_graduate_students_2026-2027_intake(1).pdf
  METU international application window 2026: 1 Jun – 12 Jul 2026 → 2027 projected.
"""
import csv, os

USD = 0.90975  # ECB 2026-11-19
OUT = os.path.join(os.path.dirname(__file__), "..", "programmes.csv")
VERIFIED = "2026-11-20"

FR_L, FR_M = 3007.00, 4055.00
FR_HORS, FR_DAP = "2026-12-22", "2026-12-15"
FR_NOTE_FEE = "Tuition = 2026-27 differentiated fee + CVEC; 2027-28 amounts not yet published."
FR_NOTE_EXEMPT = " University exempted non-EU students in 2026-27; 2027-28 policy not published (full fee shown)."
FR_NOTE_LANG = " B2 French assumed (usual Études en France requirement) — check programme page."
FR_NOTE_DAP = " Deadline = DAP deadline (single press source, to confirm on algerie.campusfrance.org)."
DE_VPD = " Algerian applicants usually need a uni-assist VPD; apply 6-8 weeks before the deadline."
DE_BAC = " Algerian bac alone usually gives access to Studienkolleg only (check anabin / uni-assist)."
TR_LANG = " English proof (TOEFL/IELTS) or English preparatory year at the university."

CS_L1 = "maths;tech_maths;sciences"
ENG = "maths;tech_maths;sciences"
ECO = "gestion;maths;sciences"
BIO = "sciences;maths"

# key, institution, type, country, city, title, level, lang, min_avg, min_basis, req_lang, streams, family,
# tuition, app_fee, deadline, deadline_basis, intake, url, in_seed, demo_role, notes
R = [
# ---------------- FRANCE: Paris ----------------
("FR01","Sorbonne Université","public","FR","Paris","Master Informatique","M1","fr",14,"estimated","B2",CS_L1,"computer_science",FR_M,0,FR_HORS,"published","2027-09",
 "https://sciences.sorbonne-universite.fr/en/study/degree-seeking/masters/master-computer-science","y","lowchance_sara",FR_NOTE_FEE+FR_NOTE_EXEMPT+FR_NOTE_LANG),
("FR02","Sorbonne Université","public","FR","Paris","Master Informatique — parcours Sciences et technologie du logiciel (STL)","M2","fr",14,"estimated","B2",CS_L1,"computer_science",FR_M,0,FR_HORS,"published","2027-09",
 "https://sciences.sorbonne-universite.fr/en/formation-sciences/masters/master-informatique/parcours-stl","y","",FR_NOTE_FEE+FR_NOTE_EXEMPT+FR_NOTE_LANG),
("FR03","Sorbonne Université","public","FR","Paris","Licence Mathématiques (portail Mathématiques-Informatique)","L1","fr",14,"estimated","B2","maths;tech_maths","maths_physics",FR_L,0,FR_DAP,"projected","2027-09",
 "https://sciences.sorbonne-universite.fr/formation-sciences/offre-de-formation/licences/cycle-dintegration-l1/portail-mathematiques","y","",FR_NOTE_FEE+FR_NOTE_EXEMPT+FR_NOTE_LANG+FR_NOTE_DAP),
("FR04","Sorbonne Université","public","FR","Paris","Licence Informatique (entrée en L3)","L3","fr",13,"estimated","B2",CS_L1,"computer_science",FR_L,0,FR_HORS,"published","2027-09",
 "https://sciences.sorbonne-universite.fr/formation-sciences/offre-de-formation/licences-0/licence-discipline/les-l2-l3-nos-huit-4","y","",FR_NOTE_FEE+FR_NOTE_EXEMPT+FR_NOTE_LANG),
("FR05","Université Paris Cité","public","FR","Paris","Master Informatique — parcours Machine learning pour la science des données","M1","fr",13,"estimated","B2","maths;tech_maths;sciences","computer_science",FR_M,0,FR_HORS,"published","2027-09",
 "https://odf.u-paris.fr/fr/offre-de-formation/master-XB/sciences-technologies-sante-STS/informatique-K2NDIF4R/master-informatique-parcours-machine-learning-pour-la-science-des-donnees-JT5O2SLA.html","y","",FR_NOTE_FEE+FR_NOTE_LANG),
("FR06","Université Paris Cité","public","FR","Paris","Licence Informatique — parcours Informatique fondamentale","L1","fr",13,"estimated","B2",CS_L1,"computer_science",FR_L,0,FR_DAP,"projected","2027-09",
 "https://odf.u-paris.fr/fr/offre-de-formation/licence-XA/sciences-technologies-sante-STS/informatique-K2VO937D/licence-informatique-parcours-informatique-fondamentale-JRKM8J1B.html","y","",FR_NOTE_FEE+FR_NOTE_LANG+FR_NOTE_DAP),
("FR07","Université Paris Cité","public","FR","Paris","Master Informatique — parcours Intelligence artificielle distribuée (IAD)","M2","fr",13,"estimated","B2",CS_L1,"computer_science",FR_M,0,FR_HORS,"published","2027-09",
 "https://odf.u-paris.fr/fr/offre-de-formation/master-XB/sciences-technologies-sante-STS/informatique-K2NDIF4R/master-informatique-parcours-intelligence-artificielle-distribuee-iad-JT5O1794.html","y","",FR_NOTE_FEE+FR_NOTE_LANG),
# ---------------- FRANCE: Lyon ----------------
("FR08","Université Claude Bernard Lyon 1","public","FR","Lyon","Master Informatique (M1 tronc commun)","M1","fr",12,"estimated","B2",CS_L1,"computer_science",FR_M,0,"2026-11-30","published","2027-09",
 "https://fst-informatique.univ-lyon1.fr/formation/masters","y","update_47;top_sara;deadline_email",FR_NOTE_FEE+FR_NOTE_LANG+" Seed keeps the original non-DAP deadline (30 Nov 2026); the week-47 file carries the extension to 22 Dec 2026."),
("FR09","Université Claude Bernard Lyon 1","public","FR","Lyon","Master Informatique — parcours Data Science (M2)","M2","fr",13,"estimated","B2",CS_L1,"computer_science",FR_M,0,FR_HORS,"published","2027-09",
 "https://fst-informatique.univ-lyon1.fr/formation/masters","y","",FR_NOTE_FEE+FR_NOTE_LANG),
("FR10","Université Claude Bernard Lyon 1","public","FR","Lyon","Licence Informatique","L1","fr",12,"estimated","B2",CS_L1,"computer_science",FR_L,0,FR_DAP,"projected","2027-09",
 "https://fst-informatique.univ-lyon1.fr/formation/licences","y","",FR_NOTE_FEE+FR_NOTE_LANG+FR_NOTE_DAP),
("FR11","Université Lumière Lyon 2","public","FR","Lyon","Master 1 Analyse et politique économique","M1","fr",12,"estimated","B2",ECO,"business_economics",FR_M,0,FR_HORS,"published","2027-09",
 "https://www.univ-lyon2.fr/master-1-analyse-et-politique-economique-3","y","",FR_NOTE_FEE+FR_NOTE_LANG),
("FR12","Université Lumière Lyon 2","public","FR","Lyon","Licence 3 Économie et gestion","L3","fr",11,"estimated","B2",ECO,"business_economics",FR_L,0,FR_HORS,"published","2027-09",
 "https://www.univ-lyon2.fr/licence-3-economie-et-gestion-3","y","",FR_NOTE_FEE+FR_NOTE_LANG),
# ---------------- FRANCE: Toulouse ----------------
("FR13","Université Toulouse III – Paul Sabatier","public","FR","Toulouse","Licence Informatique","L1","fr",11,"estimated","B2",CS_L1,"computer_science",FR_L,0,FR_DAP,"projected","2027-09",
 "https://formations.univ-toulouse.fr/fr/les-formations/licence-lmd-XA/informatique-IUE6ZOKU/licence-informatique-FRUAI0811293RPR21LINFO.html","y","",FR_NOTE_FEE+FR_NOTE_LANG+FR_NOTE_DAP),
("FR14","Université Toulouse III – Paul Sabatier","public","FR","Toulouse","Master mention Informatique","M1","fr",12,"estimated","B2",CS_L1,"computer_science",FR_M,0,FR_HORS,"published","2027-09",
 "https://formations.univ-toulouse.fr/fr/les-formations/master-lmd-XB/informatique-IWX7963M.html","y","",FR_NOTE_FEE+FR_NOTE_LANG),
("FR15","Université Toulouse III – Paul Sabatier","public","FR","Toulouse","Master Informatique — parcours Sciences du logiciel (SDL)","M2","fr",12,"estimated","B2",CS_L1,"computer_science",FR_M,0,FR_HORS,"published","2027-09",
 "https://departement-informatique.univ-tlse3.fr/master","y","",FR_NOTE_FEE+FR_NOTE_LANG),
("FR16","Université Toulouse III – Paul Sabatier","public","FR","Toulouse","Licence Informatique (entrée en L3)","L3","fr",11,"estimated","B2",CS_L1,"computer_science",FR_L,0,FR_HORS,"published","2027-09",
 "https://formations.univ-toulouse.fr/fr/les-formations/licence-lmd-XA/informatique-IUE6ZOKU/licence-informatique-FRUAI0811293RPR21LINFO.html","y","",FR_NOTE_FEE+FR_NOTE_LANG),
# ---------------- FRANCE: Montpellier ----------------
("FR17","Université de Montpellier","public","FR","Montpellier","Licence Informatique","L1","fr",11,"estimated","B2",CS_L1,"computer_science",FR_L,0,FR_DAP,"projected","2027-09",
 "https://informatique-fds.edu.umontpellier.fr/etudiants/offre-de-formation-licence/","y","",FR_NOTE_FEE+FR_NOTE_LANG+FR_NOTE_DAP),
("FR18","Université de Montpellier","public","FR","Montpellier","Master Informatique — parcours Intelligence artificielle et science des données (IA-SD)","M1","fr",12,"estimated","B2",CS_L1,"computer_science",FR_M,0,FR_HORS,"published","2027-09",
 "https://sciences.edu.umontpellier.fr/files/2026/01/Master-IA-SD-2025.pdf","y","",FR_NOTE_FEE+FR_NOTE_LANG),
("FR19","Université de Montpellier","public","FR","Montpellier","Master Informatique — parcours Génie logiciel","M1","fr",12,"estimated","B2",CS_L1,"computer_science",FR_M,0,FR_HORS,"published","2027-09",
 "https://formations.umontpellier.fr/plugins/odf-web/um1/_content/subprogram-pr476-fr/G%C3%A9nie%20logiciel.pdf","y","",FR_NOTE_FEE+FR_NOTE_LANG),
("FR20","Université de Montpellier","public","FR","Montpellier","Licence Sciences de la vie (L1 portail SVSE)","L1","fr",11,"estimated","B2",BIO,"biology_health",FR_L,0,FR_DAP,"projected","2027-09",
 "https://biologie-mv-fds.edu.umontpellier.fr/licence-sciences-de-la-vie-new/","y","",FR_NOTE_FEE+FR_NOTE_LANG+FR_NOTE_DAP),
# ---------------- FRANCE: Lille ----------------
("FR21","Université de Lille","public","FR","Lille","Licence Informatique","L1","fr",11,"estimated","B2",CS_L1,"computer_science",FR_L,0,FR_DAP,"projected","2027-09",
 "https://formation.univ-lille.fr/fr/offre-de-formation/licence-lmd-XA/licence-informatique-MG002001.html","y","",FR_NOTE_FEE+FR_NOTE_EXEMPT+FR_NOTE_LANG+FR_NOTE_DAP),
("FR22","Université de Lille","public","FR","Lille","Master Data Science (taught in English)","M1","en",12,"estimated","B2","maths;tech_maths;sciences","computer_science",FR_M,0,FR_HORS,"published","2027-09",
 "https://sciences-technologies.univ-lille.fr/informatique/formation/master-data-science","y","",FR_NOTE_FEE+FR_NOTE_EXEMPT+" English B2 required, no French required (programme page)."),
("FR23","Université de Lille","public","FR","Lille","Master Informatique","M1","fr",12,"estimated","B2",CS_L1,"computer_science",FR_M,0,FR_HORS,"published","2027-09",
 "https://sciences-technologies.univ-lille.fr/informatique/formation","y","",FR_NOTE_FEE+FR_NOTE_EXEMPT+FR_NOTE_LANG),
("FR24","Université de Lille","public","FR","Lille","Licence Économie et gestion (entrée en L3)","L3","fr",11,"estimated","B2",ECO,"business_economics",FR_L,0,FR_HORS,"published","2027-09",
 "https://formation.univ-lille.fr/fr/offre-de-formation/licence-lmd-XA/licence-economie-et-gestion-MG002369.html","y","",FR_NOTE_FEE+FR_NOTE_EXEMPT+FR_NOTE_LANG),
("FR25","Université de Lille","public","FR","Lille","Master Mathématiques et applications","M1","fr",12,"estimated","B2","maths;tech_maths;sciences","maths_physics",FR_M,0,FR_HORS,"published","2027-09",
 "https://sciences-technologies.univ-lille.fr/mathematiques/formation/master-mention-mathematiques-et-applications-1","y","",FR_NOTE_FEE+FR_NOTE_EXEMPT+FR_NOTE_LANG),
# ---------------- FRANCE: new city (week-47 file only) ----------------
("FR26","Université Grenoble Alpes","public","FR","Grenoble","Master Informatique — parcours MoSIG (Master of Science in Informatics at Grenoble)","M1","en",13,"estimated","B2",CS_L1,"computer_science",FR_M,0,FR_HORS,"published","2027-09",
 "https://im2ag.univ-grenoble-alpes.fr/formation/offre-de-formation/master-informatique/parcours-master-of-science-in-informatics-at-grenoble-mosig-/","n","new_city_47",FR_NOTE_FEE+FR_NOTE_EXEMPT+" Taught in English: TOEFL iBT 100 / IELTS 6.5 / B2 (mosig.imag.fr admissions). Grenoble has no cost data, so publishing triggers the AI cost research."),
# ---------------- GERMANY: Berlin ----------------
("DE01","Freie Universität Berlin","public","DE","Berlin","MSc Data Science","M1","en",12,"estimated","C1","maths;tech_maths;sciences","computer_science",717.60,75,"2027-05-31","projected","2027-10",
 "https://www.mi.fu-berlin.de/en/data-science/index.html","y","","DAAD 7066. No tuition; semester contribution 358.80 €. Application mid-April to end of May. Rebranding as 'Data Science in Life Sciences'."+DE_VPD),
("DE02","Freie Universität Berlin","public","DE","Berlin","MSc Bioinformatics","M1","en",12,"estimated","B2","sciences;maths","biology_health",717.60,75,"2027-05-31","projected","2027-10",
 "https://www.mi.fu-berlin.de/en/bioinf/stud/master/index.html","y","","DAAD 4724. No tuition; semester contribution 358.80 €. Application 15 April – 31 May (dates published each March)."+DE_VPD),
("DE03","Freie Universität Berlin","public","DE","Berlin","MSc Computational Sciences","M1","en",12,"estimated","B1","maths;tech_maths;sciences","maths_physics",717.60,75,"2027-05-31","projected","2027-10",
 "https://www.compsci.fu-berlin.de/en/index.html","y","","DAAD 7055. No tuition; semester contribution 358.80 €. English B1 required. Application mid-April to end of May."+DE_VPD),
("DE04","Humboldt-Universität zu Berlin","public","DE","Berlin","MSc Business Administration","M1","en",12,"estimated","C1",ECO,"business_economics",710.00,75,"2027-05-31","projected","2027-10",
 "https://www.wiwi.hu-berlin.de/en/study/studium/Master%20BWL.html-en","y","","DAAD 6100. No tuition; semester contribution ≈ 355 €. Application usually 1–31 May. Needs ≥ 100 ECTS in economics."+DE_VPD),
("DE05","Technische Universität Berlin","public","DE","Berlin","BSc Informatik (Computer Science)","L1","de",13,"estimated","C1",CS_L1,"computer_science",720.00,75,"2027-07-15","projected","2027-10",
 "https://www.tu.berlin/en/studying/study-programs/all-programs-offered/study-course/computer-science-b-sc","y","","Taught in German; DSH-2 / TestDaF 4×4 required (≈ C1). Restricted admission, window 1 Jun – 15 Jul in 2026. Semester contribution ≈ 360 €."+DE_BAC+DE_VPD),
# ---------------- GERMANY: Munich ----------------
("DE06","Technical University of Munich (TUM)","public","DE","Munich","MSc Communications and Electronics Engineering","M1","en",13,"estimated","B2",ENG,"engineering",12194.00,0,"2027-05-31","published","2027-10",
 "https://www.cit.tum.de/en/cit/studies/degree-programs/master-communications-electronics-engineering/","y","","DAAD 3768. Non-EU tuition 6 000 €/semester + semester contribution 97 €. Application 1 Feb – 31 May 2027. Apply directly via TUMonline."),
("DE07","Technical University of Munich (TUM)","public","DE","Munich","MSc Microelectronics and Chip Design","M1","en",13,"estimated","B2",ENG,"engineering",12194.00,0,"2027-05-31","published","2027-10",
 "https://www.cit.tum.de/cit/studium/studiengaenge/master-microelectronics-chip-design/","y","","DAAD 9918. Non-EU tuition 6 000 €/semester + semester contribution 97 €. Two-stage aptitude assessment (file + interview)."),
("DE08","Technical University of Munich (TUM)","public","DE","Munich","BSc Management and Technology","L1","en",13,"estimated","C1",ECO+";tech_maths","business_economics",4194.00,0,"2027-07-15","published","2027-10",
 "https://www.mgt.tum.de/programs/bachelor-management-technology/munich","y","","DAAD 4718. Non-EU tuition 2 000 €/semester + 97 €. Application 15 May – 15 July 2027. English C1 recommended."+DE_BAC),
("DE09","Ludwig-Maximilians-Universität München (LMU)","public","DE","Munich","MSc Economics","M1","en",13,"estimated","B2",ECO,"business_economics",280.00,0,"2027-04-30","published","2027-10",
 "https://www.en.master.econ.uni-muenchen.de/program/structure/index.html","y","","DAAD 4208. No tuition; semester contribution 140 €. Application 1–30 April 2027."),
("DE10","Ludwig-Maximilians-Universität München (LMU)","public","DE","Munich","MSc Management and Digital Technologies","M1","en",13,"estimated","C1",ECO,"business_economics",194.00,0,"2027-05-15","published","2027-10",
 "https://www.som.lmu.de/en/studies/study-offer/master-management-digital-technologies/","y","","DAAD 4800. No tuition; semester contribution ≈ 97 €. Application 1 Feb – 15 May 2027."),
# ---------------- GERMANY: Aachen ----------------
("DE11","RWTH Aachen University","public","DE","Aachen","MSc Data Science","M1","en",13,"estimated","B2","maths;tech_maths;sciences","computer_science",720.00,0,"2027-03-01","projected","2027-10",
 "https://sc.informatik.rwth-aachen.de/en/studium/master/master-data-science/","y","","DAAD 7636. No tuition; semester contribution ≈ 360 €. Non-EU deadline assumed 1 March (RWTH master rule for non-EU applicants)."),
("DE12","RWTH Aachen University","public","DE","Aachen","MSc Software Systems Engineering","M1","en",13,"estimated","B2",CS_L1,"computer_science",720.00,0,"2027-03-01","published","2027-10",
 "https://sc.informatik.rwth-aachen.de/de/studium/master/sse/","y","","DAAD 3696. No tuition; semester contribution ≈ 360 €. Non-EU applicants: until 1 March."),
("DE13","RWTH Aachen University","public","DE","Aachen","MSc Automotive Engineering","M1","en",13,"estimated","B2",ENG,"engineering",720.00,0,"2027-03-01","published","2027-10",
 "https://www.ika.rwth-aachen.de/en/studies/study-programs/automotive-engineering-msc.html","y","","DAAD 4599. No tuition; semester contribution ≈ 360 €. Non-EU: 1 Dec – 1 March."),
("DE14","RWTH Aachen University","public","DE","Aachen","MSc Robotic Systems Engineering (RoboSys)","M1","en",13,"estimated","B2",ENG,"engineering",12600.00,0,"2027-03-01","published","2027-10",
 "https://www2.daad.de/deutschland/studienangebote/international-programmes/en/detail/4819/","y","","DAAD 4819. Tuition 6 000 €/semester (all countries) + ≈ 300 € semester fee. Non-EU: 2 Dec – 1 March."),
("DE15","RWTH Aachen University","public","DE","Aachen","MSc Computer Engineering","M1","en",13,"estimated","B2",ENG,"computer_science",720.00,0,"2027-03-01","published","2027-04",
 "https://www2.daad.de/deutschland/studienangebote/international-programmes/en/detail/5226/","y","","DAAD 5226. No tuition; ≈ 360 € per semester. Non-EU: 1 Dec – 1 March for the winter semester; summer-semester intake also possible."),
# ---------------- TÜRKİYE: Ankara ----------------
("TR01","Middle East Technical University (METU)","public","TR","Ankara","BS Computer Engineering","L1","en",13,"estimated","B2",ENG,"computer_science",round(2400*USD,2),0,"2027-07-12","projected","2027-09",
 "https://iso.metu.edu.tr/en/international-students-quotas-undergraduate-programs","y","cheap_amine","1 200 USD/semester (2026-27 international fee). Application 1 Jun – 12 Jul 2026 → 2027 projected. Holistic evaluation; SAT/TR-YÖS accepted."+TR_LANG),
("TR02","Middle East Technical University (METU)","public","TR","Ankara","BS Electrical and Electronics Engineering","L1","en",13,"estimated","B2",ENG,"engineering",round(2400*USD,2),0,"2027-07-12","projected","2027-09",
 "https://eee.metu.edu.tr/","y","cheap_amine","1 200 USD/semester (2026-27 international fee). Application window projected from 2026."+TR_LANG),
("TR03","Middle East Technical University (METU)","public","TR","Ankara","BS Mechanical Engineering","L1","en",12,"estimated","B2",ENG,"engineering",round(2400*USD,2),0,"2027-07-12","projected","2027-09",
 "https://me.metu.edu.tr/","y","cheap_amine","1 200 USD/semester (2026-27 international fee). Application window projected from 2026."+TR_LANG),
("TR04","Middle East Technical University (METU)","public","TR","Ankara","BS Economics","L1","en",12,"estimated","B2",ECO,"business_economics",round(1600*USD,2),0,"2027-07-12","projected","2027-09",
 "https://econ.metu.edu.tr/","y","","800 USD/semester (Faculty of Economic and Administrative Sciences, 2026-27)."+TR_LANG),
("TR05","Middle East Technical University (METU)","public","TR","Ankara","MS Computer Engineering","M1","en",13,"estimated","B2",CS_L1,"computer_science",round(750*USD,2),0,"2027-05-15","projected","2027-09",
 "https://iso.metu.edu.tr/en/graduate-applications","y","","Graduate fee 375 USD/semester (2026-27). Deadline projected (METU graduate applications are usually in spring)."+TR_LANG),
("TR06","Bilkent University","private","TR","Ankara","BS Computer Engineering","L1","en",12,"estimated","B2",ENG,"computer_science",round(18400*USD,2),0,"2027-07-12","projected","2027-09",
 "https://w3.bilkent.edu.tr/bilkent/international-and-other-students-tuition-fees/","y","","18 400 USD/year incl. VAT for 2026 admits; partial/full scholarships exist. Deadline projected."+TR_LANG),
("TR07","Bilkent University","private","TR","Ankara","BA Economics","L1","en",12,"estimated","B2",ECO,"business_economics",round(18400*USD,2),0,"2027-07-12","projected","2027-09",
 "https://w3.bilkent.edu.tr/bilkent/international-and-other-students-tuition-fees/","y","","18 400 USD/year incl. VAT for 2026 admits. Deadline projected."+TR_LANG),
# ---------------- TÜRKİYE: Istanbul ----------------
("TR08","Boğaziçi University","public","TR","Istanbul","BS Computer Engineering","L1","en",14,"estimated","B2",ENG,"computer_science",round(10000*USD,2),100.00,"2027-07-12","projected","2027-09",
 "https://intl.bogazici.edu.tr/node/100022488","y","","5 000 USD/semester (Faculty of Engineering, 2026-27 intake). Application fee 100 €. No scholarships for international students. Deadline projected."+TR_LANG),
("TR09","Boğaziçi University","public","TR","Istanbul","BA Economics","L1","en",13,"estimated","B2",ECO,"business_economics",round(10000*USD,2),100.00,"2027-07-12","projected","2027-09",
 "https://intl.bogazici.edu.tr/node/100022488","y","","5 000 USD/semester (Economics and Administrative Sciences, 2026-27 intake). Application fee 100 €. Deadline projected."+TR_LANG),
("TR10","Boğaziçi University","public","TR","Istanbul","BS Molecular Biology and Genetics","L1","en",13,"estimated","B2",BIO,"biology_health",round(8000*USD,2),100.00,"2027-07-12","projected","2027-09",
 "https://mbg.bogazici.edu.tr/","y","","4 000 USD/semester (Faculty of Science, 2026-27 intake). Application fee 100 €. Deadline projected."+TR_LANG),
]

COLS = ["program_key","institution","institution_type","country","city","title","level","language","min_avg","min_avg_basis",
        "required_lang_level","eligible_streams","field_family","tuition_eur","application_fee_eur","deadline","deadline_basis",
        "intake","source_url","verified_at","in_seed","demo_role","notes"]

if __name__ == "__main__":
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        for r in R:
            r = list(r)
            row = r[:18] + [r[18], VERIFIED] + r[19:]
            row[13] = f"{float(row[13]):.2f}"; row[14] = f"{float(row[14]):.2f}"
            w.writerow(row)
    print(f"wrote {len(R)} rows -> {os.path.normpath(OUT)}")
