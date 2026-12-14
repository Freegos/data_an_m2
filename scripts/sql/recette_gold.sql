-- Recette du gold : à exécuter sur data/gold/gold.sqlite après fme/03_gold.fmw, avec le silver attaché :
--   sqlite3 data/gold/gold.sqlite "ATTACH 'data/silver/silver.sqlite' AS s" ".read scripts/sql/recette_gold.sql"
--   (sans sqlite3 : voir la commande Python de fme/guide_fme.md §3.5)
-- Attendu : colonne « ok » = 1 sur toutes les lignes.
-- Comptages de référence : exécution complète du 14/12/2026 sur le silver du 12/12/2026.

-- 1. Comptages : chaque table rapprochée de sa source silver
SELECT 'D_GROUPE = GROUPE + inconnu' AS controle, (SELECT count(*) FROM D_GROUPE) AS obtenu, (SELECT count(*) + 1 FROM s.GROUPE) AS attendu,
       (SELECT count(*) FROM D_GROUPE) = (SELECT count(*) + 1 FROM s.GROUPE) AS ok
UNION ALL SELECT 'D_DEPUTE = DEPUTE + inconnu', (SELECT count(*) FROM D_DEPUTE), (SELECT count(*) + 1 FROM s.DEPUTE),
       (SELECT count(*) FROM D_DEPUTE) = (SELECT count(*) + 1 FROM s.DEPUTE)
UNION ALL SELECT 'D_DATE_HEURE = séances + scrutins sans séance + inconnue', (SELECT count(*) FROM D_DATE_HEURE),
       (SELECT count(*) + 1 FROM (SELECT date_heure FROM s.SEANCE UNION SELECT date_scrutin || 'T00:00:00' FROM s.SCRUTIN WHERE id_seance IS NULL)),
       (SELECT count(*) FROM D_DATE_HEURE) = (SELECT count(*) + 1 FROM (SELECT date_heure FROM s.SEANCE UNION SELECT date_scrutin || 'T00:00:00' FROM s.SCRUTIN WHERE id_seance IS NULL))
UNION ALL SELECT 'F_INTERVENTION = prises de parole hors présidence', (SELECT count(*) FROM F_INTERVENTION),
       (SELECT count(*) FROM s.INTERVENTION WHERE est_interruption = 0 AND est_presidence = 0),
       (SELECT count(*) FROM F_INTERVENTION) = (SELECT count(*) FROM s.INTERVENTION WHERE est_interruption = 0 AND est_presidence = 0)
UNION ALL SELECT 'F_INTERRUPTION = interruptions hors présidence', (SELECT count(*) FROM F_INTERRUPTION),
       (SELECT count(*) FROM s.INTERVENTION WHERE est_interruption = 1 AND est_presidence = 0),
       (SELECT count(*) FROM F_INTERRUPTION) = (SELECT count(*) FROM s.INTERVENTION WHERE est_interruption = 1 AND est_presidence = 0)
UNION ALL SELECT 'F_VOTE = VOTE', (SELECT count(*) FROM F_VOTE), (SELECT count(*) FROM s.VOTE), (SELECT count(*) FROM F_VOTE) = (SELECT count(*) FROM s.VOTE)
-- 2. Mesures additives conservées
UNION ALL SELECT 'mots des interventions', (SELECT sum(nb_mots) FROM F_INTERVENTION),
       (SELECT sum(nb_mots) FROM s.INTERVENTION WHERE est_interruption = 0 AND est_presidence = 0),
       (SELECT sum(nb_mots) FROM F_INTERVENTION) = (SELECT sum(nb_mots) FROM s.INTERVENTION WHERE est_interruption = 0 AND est_presidence = 0)
UNION ALL SELECT 'mots des interruptions', (SELECT sum(nb_mots) FROM F_INTERRUPTION),
       (SELECT sum(nb_mots) FROM s.INTERVENTION WHERE est_interruption = 1 AND est_presidence = 0),
       (SELECT sum(nb_mots) FROM F_INTERRUPTION) = (SELECT sum(nb_mots) FROM s.INTERVENTION WHERE est_interruption = 1 AND est_presidence = 0)
UNION ALL SELECT 'a_vote', (SELECT sum(a_vote) FROM F_VOTE), (SELECT sum(a_vote) FROM s.VOTE), (SELECT sum(a_vote) FROM F_VOTE) = (SELECT sum(a_vote) FROM s.VOTE)
UNION ALL SELECT 'a_vote_comme_groupe (1)', (SELECT sum(a_vote_comme_groupe) FROM F_VOTE), (SELECT sum(vote_comme_groupe) FROM s.VOTE),
       (SELECT sum(a_vote_comme_groupe) FROM F_VOTE) = (SELECT sum(vote_comme_groupe) FROM s.VOTE)
UNION ALL SELECT 'a_vote_comme_groupe NULL (D36)', (SELECT count(*) FROM F_VOTE WHERE a_vote_comme_groupe IS NULL), (SELECT count(*) FROM s.VOTE WHERE vote_comme_groupe IS NULL),
       (SELECT count(*) FROM F_VOTE WHERE a_vote_comme_groupe IS NULL) = (SELECT count(*) FROM s.VOTE WHERE vote_comme_groupe IS NULL)
-- 3. Membres inconnus : présents (clé 0) et utilisés autant que le silver le prévoit
UNION ALL SELECT 'membre 0 dans les 3 dimensions', (SELECT count(*) FROM D_GROUPE WHERE groupe_id = 0) + (SELECT count(*) FROM D_DEPUTE WHERE depute_id = 0)
       + (SELECT count(*) FROM D_DATE_HEURE WHERE date_heure_id = 0), 3,
       (SELECT count(*) FROM D_GROUPE WHERE groupe_id = 0) + (SELECT count(*) FROM D_DEPUTE WHERE depute_id = 0) + (SELECT count(*) FROM D_DATE_HEURE WHERE date_heure_id = 0) = 3
UNION ALL SELECT 'orateurs hors CSV -> inconnu', (SELECT count(*) FROM F_INTERVENTION WHERE depute_id = 0),
       (SELECT count(*) FROM s.INTERVENTION WHERE est_interruption = 0 AND est_presidence = 0 AND id_depute IS NULL),
       (SELECT count(*) FROM F_INTERVENTION WHERE depute_id = 0) = (SELECT count(*) FROM s.INTERVENTION WHERE est_interruption = 0 AND est_presidence = 0 AND id_depute IS NULL)
UNION ALL SELECT 'votants hors CSV -> inconnu', (SELECT count(*) FROM F_VOTE WHERE depute_id = 0), (SELECT count(*) FROM s.VOTE WHERE id_depute IS NULL),
       (SELECT count(*) FROM F_VOTE WHERE depute_id = 0) = (SELECT count(*) FROM s.VOTE WHERE id_depute IS NULL)
UNION ALL SELECT 'aucune date inconnue dans les faits', (SELECT count(*) FROM F_INTERVENTION WHERE date_heure_id = 0) + (SELECT count(*) FROM F_INTERRUPTION WHERE date_heure_id = 0)
       + (SELECT count(*) FROM F_VOTE WHERE date_heure_id = 0), 0,
       (SELECT count(*) FROM F_INTERVENTION WHERE date_heure_id = 0) + (SELECT count(*) FROM F_INTERRUPTION WHERE date_heure_id = 0) + (SELECT count(*) FROM F_VOTE WHERE date_heure_id = 0) = 0
-- 4. Intégrité référentielle de l'étoile (10 clés étrangères du DDL + D_DEPUTE -> D_GROUPE)
UNION ALL SELECT 'FK faits -> dimensions (orphelins)',
       (SELECT count(*) FROM F_INTERVENTION f WHERE f.date_heure_id NOT IN (SELECT date_heure_id FROM D_DATE_HEURE) OR f.depute_id NOT IN (SELECT depute_id FROM D_DEPUTE) OR f.groupe_id NOT IN (SELECT groupe_id FROM D_GROUPE))
     + (SELECT count(*) FROM F_INTERRUPTION f WHERE f.date_heure_id NOT IN (SELECT date_heure_id FROM D_DATE_HEURE) OR f.depute_interrompant_id NOT IN (SELECT depute_id FROM D_DEPUTE)
          OR f.depute_interrompu_id NOT IN (SELECT depute_id FROM D_DEPUTE) OR f.groupe_id NOT IN (SELECT groupe_id FROM D_GROUPE))
     + (SELECT count(*) FROM F_VOTE f WHERE f.date_heure_id NOT IN (SELECT date_heure_id FROM D_DATE_HEURE) OR f.depute_id NOT IN (SELECT depute_id FROM D_DEPUTE) OR f.groupe_id NOT IN (SELECT groupe_id FROM D_GROUPE))
     + (SELECT count(*) FROM D_DEPUTE d WHERE d.groupe_id NOT IN (SELECT groupe_id FROM D_GROUPE)), 0,
       (SELECT count(*) FROM F_INTERVENTION f WHERE f.date_heure_id NOT IN (SELECT date_heure_id FROM D_DATE_HEURE) OR f.depute_id NOT IN (SELECT depute_id FROM D_DEPUTE) OR f.groupe_id NOT IN (SELECT groupe_id FROM D_GROUPE))
     + (SELECT count(*) FROM F_INTERRUPTION f WHERE f.date_heure_id NOT IN (SELECT date_heure_id FROM D_DATE_HEURE) OR f.depute_interrompant_id NOT IN (SELECT depute_id FROM D_DEPUTE)
          OR f.depute_interrompu_id NOT IN (SELECT depute_id FROM D_DEPUTE) OR f.groupe_id NOT IN (SELECT groupe_id FROM D_GROUPE))
     + (SELECT count(*) FROM F_VOTE f WHERE f.date_heure_id NOT IN (SELECT date_heure_id FROM D_DATE_HEURE) OR f.depute_id NOT IN (SELECT depute_id FROM D_DEPUTE) OR f.groupe_id NOT IN (SELECT groupe_id FROM D_GROUPE))
     + (SELECT count(*) FROM D_DEPUTE d WHERE d.groupe_id NOT IN (SELECT groupe_id FROM D_GROUPE)) = 0
UNION ALL SELECT 'clés NULL dans les faits', (SELECT count(*) FROM F_INTERVENTION WHERE date_heure_id IS NULL OR depute_id IS NULL OR groupe_id IS NULL)
       + (SELECT count(*) FROM F_INTERRUPTION WHERE date_heure_id IS NULL OR depute_interrompant_id IS NULL OR depute_interrompu_id IS NULL OR groupe_id IS NULL)
       + (SELECT count(*) FROM F_VOTE WHERE date_heure_id IS NULL OR depute_id IS NULL OR groupe_id IS NULL), 0,
       (SELECT count(*) FROM F_INTERVENTION WHERE date_heure_id IS NULL OR depute_id IS NULL OR groupe_id IS NULL)
       + (SELECT count(*) FROM F_INTERRUPTION WHERE date_heure_id IS NULL OR depute_interrompant_id IS NULL OR depute_interrompu_id IS NULL OR groupe_id IS NULL)
       + (SELECT count(*) FROM F_VOTE WHERE date_heure_id IS NULL OR depute_id IS NULL OR groupe_id IS NULL) = 0
UNION ALL SELECT 'clés primaires uniques', (SELECT count(*) - count(DISTINCT intervention_id) FROM F_INTERVENTION) + (SELECT count(*) - count(DISTINCT interruption_id) FROM F_INTERRUPTION)
       + (SELECT count(*) - count(DISTINCT vote_id) FROM F_VOTE) + (SELECT count(*) - count(DISTINCT depute_id) FROM D_DEPUTE) + (SELECT count(*) - count(DISTINCT date_heure_id) FROM D_DATE_HEURE), 0,
       (SELECT count(*) - count(DISTINCT intervention_id) FROM F_INTERVENTION) + (SELECT count(*) - count(DISTINCT interruption_id) FROM F_INTERRUPTION)
       + (SELECT count(*) - count(DISTINCT vote_id) FROM F_VOTE) + (SELECT count(*) - count(DISTINCT depute_id) FROM D_DEPUTE) + (SELECT count(*) - count(DISTINCT date_heure_id) FROM D_DATE_HEURE) = 0
-- 5. Règles métier et domaines du DDL
UNION ALL SELECT 'genre dans {F, M, non déterminé}', (SELECT count(*) FROM D_DEPUTE WHERE genre NOT IN ('F', 'M', 'non déterminé')), 0,
       (SELECT count(*) FROM D_DEPUTE WHERE genre NOT IN ('F', 'M', 'non déterminé')) = 0
UNION ALL SELECT 'genre repris du silver', (SELECT count(*) FROM D_DEPUTE WHERE genre = 'non déterminé' AND depute_id > 0), (SELECT count(*) FROM s.DEPUTE WHERE genre = 'non déterminé'),
       (SELECT count(*) FROM D_DEPUTE WHERE genre = 'non déterminé' AND depute_id > 0) = (SELECT count(*) FROM s.DEPUTE WHERE genre = 'non déterminé')
UNION ALL SELECT 'créneau cohérent avec l''heure', (SELECT count(*) FROM D_DATE_HEURE WHERE date_heure_id > 0 AND creneau <> CASE WHEN heure < 14 THEN 'matin' WHEN heure < 21 THEN 'après-midi' ELSE 'soir' END), 0,
       (SELECT count(*) FROM D_DATE_HEURE WHERE date_heure_id > 0 AND creneau <> CASE WHEN heure < 14 THEN 'matin' WHEN heure < 21 THEN 'après-midi' ELSE 'soir' END) = 0
UNION ALL SELECT 'jour de la semaine exact', (SELECT count(*) FROM D_DATE_HEURE WHERE date_heure_id > 0 AND jour_semaine <>
       CASE strftime('%w', date) WHEN '1' THEN 'lundi' WHEN '2' THEN 'mardi' WHEN '3' THEN 'mercredi' WHEN '4' THEN 'jeudi' WHEN '5' THEN 'vendredi' WHEN '6' THEN 'samedi' ELSE 'dimanche' END), 0,
       (SELECT count(*) FROM D_DATE_HEURE WHERE date_heure_id > 0 AND jour_semaine <>
       CASE strftime('%w', date) WHEN '1' THEN 'lundi' WHEN '2' THEN 'mardi' WHEN '3' THEN 'mercredi' WHEN '4' THEN 'jeudi' WHEN '5' THEN 'vendredi' WHEN '6' THEN 'samedi' ELSE 'dimanche' END) = 0
UNION ALL SELECT 'pas de MOC alignée (D36)', (SELECT count(*) FROM F_VOTE WHERE type_scrutin = 'MOC' AND a_vote_comme_groupe IS NOT NULL), 0,
       (SELECT count(*) FROM F_VOTE WHERE type_scrutin = 'MOC' AND a_vote_comme_groupe IS NOT NULL) = 0
UNION ALL SELECT 'mesures unitaires = 1', (SELECT count(*) FROM F_INTERVENTION WHERE nb_interventions <> 1) + (SELECT count(*) FROM F_INTERRUPTION WHERE nb_interruptions <> 1), 0,
       (SELECT count(*) FROM F_INTERVENTION WHERE nb_interventions <> 1) + (SELECT count(*) FROM F_INTERRUPTION WHERE nb_interruptions <> 1) = 0
-- 6. Pseudonymisation : aucune colonne nominative dans le gold
UNION ALL SELECT 'pas de nom ni de prénom', (SELECT count(*) FROM pragma_table_info('D_DEPUTE') WHERE name IN ('nom', 'prenom', 'id_depute', 'id_acteur')), 0,
       (SELECT count(*) FROM pragma_table_info('D_DEPUTE') WHERE name IN ('nom', 'prenom', 'id_depute', 'id_acteur')) = 0;
