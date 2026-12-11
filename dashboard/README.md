# dashboard

Tableau de bord « Qui parle à l'Assemblée ? » (D31). Spécification : `specification.md`.

## Principe : le tableau de bord lit le **gold**, via des agrégats

```
data/gold/gold.sqlite  (fme/03_gold.fmw, CIBLE)                 ┐
dashboard/provisoire/gold_maquette.sqlite  (maquette_gold.py,     ├─▶ build_agregats.py ─▶ data/agregats.sqlite ─▶ app.py
                         TEMPORAIRE, calculée depuis le bronze)  ┘
```

- `app.py` ne lit **que** `data/agregats.sqlite` (commité, déployé sur Streamlit Community Cloud, D34) : sommes par genre × groupe × région × mois × créneau, quantiles, indices et IC
  (bootstrap sur les députés). **Aucune ligne par député** n'est publiée.
- `build_agregats.py` accepte **n'importe quel gold conforme à `scripts/sql/ddl_gold.sql`**. Passer de la maquette au vrai
  gold, c'est changer son premier argument.
- `maquette_gold.py` est un **échafaudage provisoire** (hors chaîne livrée) : il applique en Python, de façon simplifiée,
  les règles du silver et du gold au bronze FME, pour développer le tableau de bord avant `03_gold.fmw`. Un bandeau
  « Données provisoires » s'affiche tant que les agrégats en viennent.

## Commandes (depuis la racine du dépôt)

```bash
# en attendant le gold FME (environ 3 min)
py dashboard/maquette_gold.py data/bronze/bronze.sqlite dashboard/provisoire/gold_maquette.sqlite
py dashboard/build_agregats.py dashboard/provisoire/gold_maquette.sqlite dashboard/data/agregats.sqlite provisoire

# CIBLE, dès que fme/03_gold.fmw a produit data/gold/gold.sqlite
py dashboard/build_agregats.py data/gold/gold.sqlite dashboard/data/agregats.sqlite

# lancer le tableau de bord (http://localhost:8501)
py -m streamlit run dashboard/app.py
```

Déploiement : **Streamlit Community Cloud** (D34), fichier principal `dashboard/app.py` ; chaque push sur `main` redéploie. Confidentialité : aucune case de moins de 5 députés (genre × groupe × région) n'est publiée.
