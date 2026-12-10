# scripts/sql

| Fichier | Rôle |
|---|---|
| `ddl_source.sql` | DDL de la base relationnelle source (silver) |
| `ddl_gold.sql` | DDL de l'entrepôt en étoile |
| `silver.sql` | Nettoyage bronze → silver (lancé par `SQLExecutor`) |
| `gold.sql` | Chargement silver → gold (lancé par `SQLExecutor`) |
| `profilage.sql` | Mesure des défauts de qualité |
| `recette.sql` | Contrôles de cohérence (comptages, clés, totaux) |
