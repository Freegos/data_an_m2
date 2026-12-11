-- Recette du bronze : à exécuter sur data/bronze/bronze.sqlite après fme/01_bronze.fmw
-- Attendu : colonne « ok » = 1 sur toutes les lignes.

ATTACH DATABASE 'bronze_rejets.sqlite' AS rej;

-- 1. Comptages de référence (une ligne par table)
SELECT 'comptage B_DEPUTE' AS controle, (SELECT count(*) FROM B_DEPUTE) AS obtenu, 574 AS attendu, (SELECT count(*) FROM B_DEPUTE) = 574 AS ok
UNION ALL SELECT 'comptage B_SEANCE', (SELECT count(*) FROM B_SEANCE), 665, (SELECT count(*) FROM B_SEANCE) = 665
UNION ALL SELECT 'comptage B_SEANCE_REF', (SELECT count(*) FROM B_SEANCE_REF), 665, (SELECT count(*) FROM B_SEANCE_REF) = 665
UNION ALL SELECT 'comptage B_PARAGRAPHE', (SELECT count(*) FROM B_PARAGRAPHE), 363589, (SELECT count(*) FROM B_PARAGRAPHE) = 363589
UNION ALL SELECT 'comptage B_ORATEUR', (SELECT count(*) FROM B_ORATEUR), 330397, (SELECT count(*) FROM B_ORATEUR) = 330397
UNION ALL SELECT 'comptage B_SCRUTIN', (SELECT count(*) FROM B_SCRUTIN), 9969, (SELECT count(*) FROM B_SCRUTIN) = 9969
UNION ALL SELECT 'comptage B_SCRUTIN_GROUPE', (SELECT count(*) FROM B_SCRUTIN_GROUPE), 119628, (SELECT count(*) FROM B_SCRUTIN_GROUPE) = 119628
UNION ALL SELECT 'comptage B_VOTANT', (SELECT count(*) FROM B_VOTANT), 1468338, (SELECT count(*) FROM B_VOTANT) = 1468338
-- 2. Défaut « votant objet » : tous retrouvés
UNION ALL SELECT 'votants au format objet', (SELECT count(*) FROM B_VOTANT WHERE votant_format = 'objet'), 41880,
                 (SELECT count(*) FROM B_VOTANT WHERE votant_format = 'objet') = 41880
-- 3. Aucune erreur silencieuse : rejets de niveau « erreur »
UNION ALL SELECT 'rejets niveau erreur', (SELECT count(*) FROM rej.REJET_BRONZE WHERE niveau = 'erreur'), 0,
                 (SELECT count(*) FROM rej.REJET_BRONZE WHERE niveau = 'erreur') = 0
-- 4. Rapprochement : votants listés = décompte officiel de chaque groupe, par position
--    (blocs de position vides écartés en bronze : la somme prouve qu'aucun votant n'est perdu ;
--     organeRef fictif PO0 exclu : 12 scrutins, DIF-26)
UNION ALL SELECT 'rapprochement ' || p.position, p.listes, p.decompte, p.listes = p.decompte
FROM (
    SELECT 'pours' AS position,
           (SELECT count(*) FROM B_VOTANT WHERE position = 'pours' AND organe_ref <> 'PO0') AS listes,
           (SELECT sum(CAST(decompte_pour AS INTEGER)) FROM B_SCRUTIN_GROUPE WHERE organe_ref <> 'PO0') AS decompte
    UNION ALL SELECT 'contres', (SELECT count(*) FROM B_VOTANT WHERE position = 'contres' AND organe_ref <> 'PO0'),
           (SELECT sum(CAST(decompte_contre AS INTEGER)) FROM B_SCRUTIN_GROUPE WHERE organe_ref <> 'PO0')
    UNION ALL SELECT 'abstentions', (SELECT count(*) FROM B_VOTANT WHERE position = 'abstentions' AND organe_ref <> 'PO0'),
           (SELECT sum(CAST(decompte_abstentions AS INTEGER)) FROM B_SCRUTIN_GROUPE WHERE organe_ref <> 'PO0')
    UNION ALL SELECT 'nonVotants', (SELECT count(*) FROM B_VOTANT WHERE position = 'nonVotants' AND organe_ref <> 'PO0'),
           (SELECT sum(CAST(decompte_non_votants AS INTEGER)) FROM B_SCRUTIN_GROUPE WHERE organe_ref <> 'PO0')
) p;
