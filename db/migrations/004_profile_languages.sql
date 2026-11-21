-- Store the language skills needed to score German- and Turkish-taught programmes.
alter table student_profiles
  add column lang_de text check (lang_de in ('A1', 'A2', 'B1', 'B2', 'C1', 'C2')),
  add column lang_tr text check (lang_tr in ('A1', 'A2', 'B1', 'B2', 'C1', 'C2'));
