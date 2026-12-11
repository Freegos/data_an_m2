FME_SQL_DELIMITER ;
ATTACH DATABASE '$(FME_MF_DIR)..\data\bronze\bronze_rejets.sqlite' AS rej;
SELECT 'comptage B_DEPUTE' AS controle, (SELECT count(*) FROM B_DEPUTE) AS obtenu, 574 AS attendu, (SELECT count(*) FROM B_DEPUTE) = 574 AS ok
UNION ALL SELECT 'comptage B_SEANCE', (SELECT count(*) FROM B_SEANCE), 665, (SELECT count(*) FROM B_SEANCE) = 665
UNION ALL SELECT 'comptage B_SEANCE_REF', (SELECT count(*) FROM B_SEANCE_REF), 665, (SELECT count(*) FROM B_SEANCE_REF) = 665
UNION ALL SELECT 'comptage B_PARAGRAPHE', (SELECT count(*) FROM B_PARAGRAPHE), 363589, (SELECT count(*) FROM B_PARAGRAPHE) = 363589
UNION ALL SELECT 'comptage B_ORATEUR', (SELECT count(*) FROM B_ORATEUR), 330397, (SELECT count(*) FROM B_ORATEUR) = 330397
UNION ALL SELECT 'comptage B_SCRUTIN', (SELECT count(*) FROM B_SCRUTIN), 9969, (SELECT count(*) FROM B_SCRUTIN) = 9969
UNION ALL SELECT 'comptage B_SCRUTIN_GROUPE', (SELECT count(*) FROM B_SCRUTIN_GROUPE), 119628, (SELECT count(*) FROM B_SCRUTIN_GROUPE) = 119628
UNION ALL SELECT 'comptage B_VOTANT', (SELECT count(*) FROM B_VOTANT), 1468338, (SELECT count(*) FROM B_VOTANT) = 1468338
UNION ALL SELECT 'votants au format objet', (SELECT count(*) FROM B_VOTANT WHERE votant_format = 'objet'), 41880, (SELECT count(*) FROM B_VOTANT WHERE votant_format = 'objet') = 41880
UNION ALL SELECT 'rejets niveau erreur', (SELECT count(*) FROM rej.REJET_BRONZE WHERE niveau = 'erreur'), 0, (SELECT count(*) FROM rej.REJET_BRONZE WHERE niveau = 'erreur') = 0
UNION ALL SELECT 'rapprochement pours', (SELECT count(*) FROM B_VOTANT WHERE position = 'pours' AND organe_ref <> 'PO0'), (SELECT sum(CAST(decompte_pour AS INTEGER)) FROM B_SCRUTIN_GROUPE WHERE organe_ref <> 'PO0'), (SELECT count(*) FROM B_VOTANT WHERE position = 'pours' AND organe_ref <> 'PO0') = (SELECT sum(CAST(decompte_pour AS INTEGER)) FROM B_SCRUTIN_GROUPE WHERE organe_ref <> 'PO0')
UNION ALL SELECT 'rapprochement contres', (SELECT count(*) FROM B_VOTANT WHERE position = 'contres' AND organe_ref <> 'PO0'), (SELECT sum(CAST(decompte_contre AS INTEGER)) FROM B_SCRUTIN_GROUPE WHERE organe_ref <> 'PO0'), (SELECT count(*) FROM B_VOTANT WHERE position = 'contres' AND organe_ref <> 'PO0') = (SELECT sum(CAST(decompte_contre AS INTEGER)) FROM B_SCRUTIN_GROUPE WHERE organe_ref <> 'PO0')
UNION ALL SELECT 'rapprochement abstentions', (SELECT count(*) FROM B_VOTANT WHERE position = 'abstentions' AND organe_ref <> 'PO0'), (SELECT sum(CAST(decompte_abstentions AS INTEGER)) FROM B_SCRUTIN_GROUPE WHERE organe_ref <> 'PO0'), (SELECT count(*) FROM B_VOTANT WHERE position = 'abstentions' AND organe_ref <> 'PO0') = (SELECT sum(CAST(decompte_abstentions AS INTEGER)) FROM B_SCRUTIN_GROUPE WHERE organe_ref <> 'PO0')
UNION ALL SELECT 'rapprochement nonVotants', (SELECT count(*) FROM B_VOTANT WHERE position = 'nonVotants' AND organe_ref <> 'PO0'), (SELECT sum(CAST(decompte_non_votants AS INTEGER)) FROM B_SCRUTIN_GROUPE WHERE organe_ref <> 'PO0'), (SELECT count(*) FROM B_VOTANT WHERE position = 'nonVotants' AND organe_ref <> 'PO0') = (SELECT sum(CAST(decompte_non_votants AS INTEGER)) FROM B_SCRUTIN_GROUPE WHERE organe_ref <> 'PO0');
