# scripts/sql

SQL réduit au strict nécessaire (D26) : les transformations silver et gold se font dans FME.

| Fichier | Rôle |
|---|---|
| `ddl_source.sql` | DDL de la base relationnelle source (silver) : livrable |
| `ddl_gold.sql` | DDL de l'entrepôt en étoile : livrable |
| `profilage.sql` | Mesure des défauts de qualité sur bronze |
| `recette.sql` | Contrôles de cohérence (comptages, clés, totaux) entre couches |
| `recette_bronze.sql` | Recette du bronze : comptages, votants « objet », 0 rejet en erreur, rapprochement des votes |
| `recette_idempotence.sql` | Deux exécutions successives du bronze donnent les mêmes données (hors `date_chargement`) |

Un autre script SQL n'est ajouté que si un traitement est impraticable en transformers FME, avec une entrée justificative dans `DIFFICULTES.md`.
