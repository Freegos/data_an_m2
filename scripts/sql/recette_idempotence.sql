-- Recette : idempotence du bronze (rejouer la chaîne donne le même résultat)
--
-- Mode opératoire
--   1. Exécuter fme/01_bronze.fmw, puis copier data/bronze/bronze.sqlite en data/bronze/bronze_run1.sqlite
--   2. Réexécuter fme/01_bronze.fmw, sans rien changer
--   3. Ouvrir data/bronze/bronze.sqlite (DB Browser for SQLite, ou tout client SQLite) et exécuter ce script
--
-- Attendu : pour chaque table, nb_run2 = nb_run1, et 0 ligne présente d'un seul côté.
-- date_chargement est exclue de la comparaison : elle change à chaque exécution, c'est voulu.
-- (EXCEPT compare des ensembles ; l'égalité des comptages couvre les doublons.)

ATTACH DATABASE 'bronze_run1.sqlite' AS run1;

WITH
d AS (SELECT identifiant, prenom, nom, region, departement, num_circonscription, profession,
             groupe_complet, groupe_abrege, source_fichier FROM main.B_DEPUTE),
d1 AS (SELECT identifiant, prenom, nom, region, departement, num_circonscription, profession,
              groupe_complet, groupe_abrege, source_fichier FROM run1.B_DEPUTE),
s AS (SELECT uid, date_seance, date_seance_jour, num_seance_jour, num_seance, session, source_fichier FROM main.B_SEANCE),
s1 AS (SELECT uid, date_seance, date_seance_jour, num_seance_jour, num_seance, session, source_fichier FROM run1.B_SEANCE),
r AS (SELECT uid, seance_ref, source_fichier FROM main.B_SEANCE_REF),
r1 AS (SELECT uid, seance_ref, source_fichier FROM run1.B_SEANCE_REF),
p AS (SELECT uid_compte_rendu, xml_id, id_syceron, ordre_absolu_seance, valeur_ptsodj, ordinal_prise, id_acteur,
             id_mandat, code_grammaire, code_style, roledebat, texte, texte_stime, source_fichier FROM main.B_PARAGRAPHE),
p1 AS (SELECT uid_compte_rendu, xml_id, id_syceron, ordre_absolu_seance, valeur_ptsodj, ordinal_prise, id_acteur,
              id_mandat, code_grammaire, code_style, roledebat, texte, texte_stime, source_fichier FROM run1.B_PARAGRAPHE),
o AS (SELECT uid_compte_rendu, xml_parent_id, rang, nom, id, qualite, source_fichier FROM main.B_ORATEUR),
o1 AS (SELECT uid_compte_rendu, xml_parent_id, rang, nom, id, qualite, source_fichier FROM run1.B_ORATEUR),
sc AS (SELECT uid, numero, seance_ref, session_ref, date_scrutin, code_type_vote, libelle_type_vote, sort_code, titre,
              nombre_votants, suffrages_exprimes, decompte_pour, decompte_contre, decompte_abstentions,
              decompte_non_votants, source_fichier FROM main.B_SCRUTIN),
sc1 AS (SELECT uid, numero, seance_ref, session_ref, date_scrutin, code_type_vote, libelle_type_vote, sort_code, titre,
               nombre_votants, suffrages_exprimes, decompte_pour, decompte_contre, decompte_abstentions,
               decompte_non_votants, source_fichier FROM run1.B_SCRUTIN),
g AS (SELECT scrutin_uid, organe_ref, nombre_membres_groupe, position_majoritaire, decompte_pour, decompte_contre,
             decompte_abstentions, decompte_non_votants, source_fichier FROM main.B_SCRUTIN_GROUPE),
g1 AS (SELECT scrutin_uid, organe_ref, nombre_membres_groupe, position_majoritaire, decompte_pour, decompte_contre,
              decompte_abstentions, decompte_non_votants, source_fichier FROM run1.B_SCRUTIN_GROUPE),
v AS (SELECT scrutin_uid, organe_ref, position, acteur_ref, mandat_ref, par_delegation, cause_position_vote,
             num_place, votant_format, source_fichier FROM main.B_VOTANT),
v1 AS (SELECT scrutin_uid, organe_ref, position, acteur_ref, mandat_ref, par_delegation, cause_position_vote,
              num_place, votant_format, source_fichier FROM run1.B_VOTANT)
SELECT 'B_DEPUTE' AS table_bronze, (SELECT count(*) FROM d1) AS nb_run1, (SELECT count(*) FROM d) AS nb_run2,
       (SELECT count(*) FROM (SELECT * FROM d EXCEPT SELECT * FROM d1)) AS seulement_run2,
       (SELECT count(*) FROM (SELECT * FROM d1 EXCEPT SELECT * FROM d)) AS seulement_run1
UNION ALL SELECT 'B_SEANCE', (SELECT count(*) FROM s1), (SELECT count(*) FROM s),
       (SELECT count(*) FROM (SELECT * FROM s EXCEPT SELECT * FROM s1)), (SELECT count(*) FROM (SELECT * FROM s1 EXCEPT SELECT * FROM s))
UNION ALL SELECT 'B_SEANCE_REF', (SELECT count(*) FROM r1), (SELECT count(*) FROM r),
       (SELECT count(*) FROM (SELECT * FROM r EXCEPT SELECT * FROM r1)), (SELECT count(*) FROM (SELECT * FROM r1 EXCEPT SELECT * FROM r))
UNION ALL SELECT 'B_PARAGRAPHE', (SELECT count(*) FROM p1), (SELECT count(*) FROM p),
       (SELECT count(*) FROM (SELECT * FROM p EXCEPT SELECT * FROM p1)), (SELECT count(*) FROM (SELECT * FROM p1 EXCEPT SELECT * FROM p))
UNION ALL SELECT 'B_ORATEUR', (SELECT count(*) FROM o1), (SELECT count(*) FROM o),
       (SELECT count(*) FROM (SELECT * FROM o EXCEPT SELECT * FROM o1)), (SELECT count(*) FROM (SELECT * FROM o1 EXCEPT SELECT * FROM o))
UNION ALL SELECT 'B_SCRUTIN', (SELECT count(*) FROM sc1), (SELECT count(*) FROM sc),
       (SELECT count(*) FROM (SELECT * FROM sc EXCEPT SELECT * FROM sc1)), (SELECT count(*) FROM (SELECT * FROM sc1 EXCEPT SELECT * FROM sc))
UNION ALL SELECT 'B_SCRUTIN_GROUPE', (SELECT count(*) FROM g1), (SELECT count(*) FROM g),
       (SELECT count(*) FROM (SELECT * FROM g EXCEPT SELECT * FROM g1)), (SELECT count(*) FROM (SELECT * FROM g1 EXCEPT SELECT * FROM g))
UNION ALL SELECT 'B_VOTANT', (SELECT count(*) FROM v1), (SELECT count(*) FROM v),
       (SELECT count(*) FROM (SELECT * FROM v EXCEPT SELECT * FROM v1)), (SELECT count(*) FROM (SELECT * FROM v1 EXCEPT SELECT * FROM v));
