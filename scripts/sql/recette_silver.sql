-- Recette du silver : à exécuter sur data/silver/silver.sqlite après fme/02_silver.fmw
-- Attendu : colonne « ok » = 1 sur toutes les lignes.
-- Comptages de référence : exécution complète du 11/12/2026 (fme/guide_fme.md §2).

-- 1. Comptages
SELECT 'comptage GROUPE' AS controle, (SELECT count(*) FROM GROUPE) AS obtenu, 12 AS attendu, (SELECT count(*) FROM GROUPE) = 12 AS ok
UNION ALL SELECT 'comptage DEPUTE', (SELECT count(*) FROM DEPUTE), 574, (SELECT count(*) FROM DEPUTE) = 574
UNION ALL SELECT 'comptage SEANCE', (SELECT count(*) FROM SEANCE), 665, (SELECT count(*) FROM SEANCE) = 665
UNION ALL SELECT 'comptage SCRUTIN', (SELECT count(*) FROM SCRUTIN), 9969, (SELECT count(*) FROM SCRUTIN) = 9969
UNION ALL SELECT 'comptage VOTE (= votants du bronze)', (SELECT count(*) FROM VOTE), 1468338, (SELECT count(*) FROM VOTE) = 1468338
UNION ALL SELECT 'comptage INTERVENTION', (SELECT count(*) FROM INTERVENTION), 319285, (SELECT count(*) FROM INTERVENTION) = 319285
-- 2. Intégrité référentielle (les 6 clés étrangères du DDL)
UNION ALL SELECT 'FK DEPUTE -> GROUPE', (SELECT count(*) FROM DEPUTE d LEFT JOIN GROUPE g USING (id_groupe) WHERE g.id_groupe IS NULL), 0,
                 (SELECT count(*) FROM DEPUTE d LEFT JOIN GROUPE g USING (id_groupe) WHERE g.id_groupe IS NULL) = 0
UNION ALL SELECT 'FK INTERVENTION -> SEANCE', (SELECT count(*) FROM INTERVENTION i LEFT JOIN SEANCE s USING (id_seance) WHERE s.id_seance IS NULL), 0,
                 (SELECT count(*) FROM INTERVENTION i LEFT JOIN SEANCE s USING (id_seance) WHERE s.id_seance IS NULL) = 0
UNION ALL SELECT 'FK INTERVENTION -> DEPUTE', (SELECT count(*) FROM INTERVENTION i LEFT JOIN DEPUTE d USING (id_depute) WHERE i.id_depute IS NOT NULL AND d.id_depute IS NULL), 0,
                 (SELECT count(*) FROM INTERVENTION i LEFT JOIN DEPUTE d USING (id_depute) WHERE i.id_depute IS NOT NULL AND d.id_depute IS NULL) = 0
UNION ALL SELECT 'FK SCRUTIN -> SEANCE', (SELECT count(*) FROM SCRUTIN c LEFT JOIN SEANCE s USING (id_seance) WHERE c.id_seance IS NOT NULL AND s.id_seance IS NULL), 0,
                 (SELECT count(*) FROM SCRUTIN c LEFT JOIN SEANCE s USING (id_seance) WHERE c.id_seance IS NOT NULL AND s.id_seance IS NULL) = 0
UNION ALL SELECT 'FK VOTE -> SCRUTIN', (SELECT count(*) FROM VOTE v LEFT JOIN SCRUTIN c USING (id_scrutin) WHERE c.id_scrutin IS NULL), 0,
                 (SELECT count(*) FROM VOTE v LEFT JOIN SCRUTIN c USING (id_scrutin) WHERE c.id_scrutin IS NULL) = 0
UNION ALL SELECT 'FK VOTE -> DEPUTE', (SELECT count(*) FROM VOTE v LEFT JOIN DEPUTE d USING (id_depute) WHERE v.id_depute IS NOT NULL AND d.id_depute IS NULL), 0,
                 (SELECT count(*) FROM VOTE v LEFT JOIN DEPUTE d USING (id_depute) WHERE v.id_depute IS NOT NULL AND d.id_depute IS NULL) = 0
-- 3. Règles de qualité
UNION ALL SELECT 'clés primaires renseignées', (SELECT count(*) FROM SEANCE WHERE id_seance IS NULL) + (SELECT count(*) FROM SCRUTIN WHERE id_scrutin IS NULL) + (SELECT count(*) FROM DEPUTE WHERE id_depute IS NULL), 0,
                 (SELECT count(*) FROM SEANCE WHERE id_seance IS NULL) + (SELECT count(*) FROM SCRUTIN WHERE id_scrutin IS NULL) + (SELECT count(*) FROM DEPUTE WHERE id_depute IS NULL) = 0
UNION ALL SELECT 'identifiants préfixés PA', (SELECT count(*) FROM DEPUTE WHERE id_depute NOT LIKE 'PA%'), 0, (SELECT count(*) FROM DEPUTE WHERE id_depute NOT LIKE 'PA%') = 0
UNION ALL SELECT 'dates des séances en ISO 8601', (SELECT count(*) FROM SEANCE WHERE date_heure NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]'), 0,
                 (SELECT count(*) FROM SEANCE WHERE date_heure NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]') = 0
UNION ALL SELECT 'session normalisée (pas de « -2025 » isolé)', (SELECT count(*) FROM SEANCE WHERE session LIKE '% -%'), 0, (SELECT count(*) FROM SEANCE WHERE session LIKE '% -%') = 0
UNION ALL SELECT 'genre : 10 députés non déterminés (DIF-32)', (SELECT count(*) FROM DEPUTE WHERE genre = 'non déterminé'), 10,
                 (SELECT count(*) FROM DEPUTE WHERE genre = 'non déterminé') = 10
UNION ALL SELECT 'vote_comme_groupe vide pour les motions de censure', (SELECT count(*) FROM VOTE v JOIN SCRUTIN c USING (id_scrutin) WHERE c.code_type_vote = 'MOC' AND v.vote_comme_groupe IS NOT NULL), 0,
                 (SELECT count(*) FROM VOTE v JOIN SCRUTIN c USING (id_scrutin) WHERE c.code_type_vote = 'MOC' AND v.vote_comme_groupe IS NOT NULL) = 0
UNION ALL SELECT 'vote_comme_groupe vide pour PO0 (DIF-26)', (SELECT count(*) FROM VOTE WHERE organe_ref = 'PO0' AND vote_comme_groupe IS NOT NULL), 0,
                 (SELECT count(*) FROM VOTE WHERE organe_ref = 'PO0' AND vote_comme_groupe IS NOT NULL) = 0
UNION ALL SELECT 'a_vote = 0 seulement pour les non-votants', (SELECT count(*) FROM VOTE WHERE (a_vote = 0) <> (position = 'non-votant')), 0,
                 (SELECT count(*) FROM VOTE WHERE (a_vote = 0) <> (position = 'non-votant')) = 0
-- 4. Traçabilité : chaque ligne gardée en membre inconnu a sa trace dans REJET
UNION ALL SELECT 'votes hors CSV tracés', (SELECT count(*) FROM VOTE WHERE id_depute IS NULL), (SELECT count(*) FROM REJET WHERE regle = 'VOTANT_HORS_CSV'),
                 (SELECT count(*) FROM VOTE WHERE id_depute IS NULL) = (SELECT count(*) FROM REJET WHERE regle = 'VOTANT_HORS_CSV')
UNION ALL SELECT 'scrutins sans séance tracés', (SELECT count(*) FROM SCRUTIN WHERE id_seance IS NULL), (SELECT count(*) FROM REJET WHERE regle = 'SEANCE_ABSENTE_DES_DEBATS'),
                 (SELECT count(*) FROM SCRUTIN WHERE id_seance IS NULL) = (SELECT count(*) FROM REJET WHERE regle = 'SEANCE_ABSENTE_DES_DEBATS');
