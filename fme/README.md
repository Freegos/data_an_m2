# fme

Un workspace par couche du médaillon, plus un lanceur (D27). Le plus de traitements possible en transformers FME (D26).

| Fichier | Lit | Écrit |
|---|---|---|
| `00_pipeline.fmw` | — | enchaîne les trois suivants (`WorkspaceRunner`) |
| `01_bronze.fmw` | `data/raw/` (dans les zip) | `data/bronze/bronze.sqlite` |
| `02_silver.fmw` | `data/bronze/bronze.sqlite` | `data/silver/silver.sqlite` |
| `03_gold.fmw` | `data/silver/silver.sqlite` | `data/gold/gold.sqlite` |

- `guide_fme.md` : guide pas à pas, couche par couche.
- **Un seul éditeur par `.fmw` à la fois** : git ne sait pas fusionner deux versions d'un workspace. Prévenir le binôme avant d'en ouvrir un, commiter et pousser juste après.
- **Chemins relatifs** (`$(FME_MF_DIR)../data/...`) : le dossier OneDrive n'a pas le même chemin chez Adrien et Thibault.
