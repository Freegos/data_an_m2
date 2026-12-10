# scripts/python

`bronze.py` : prototype du bronze, **outil de préparation hors chaîne livrée** (D26).
Il produit `data/bronze/bronze.sqlite` avec exactement les tables et colonnes que `fme/01_bronze.fmw` devra produire
(contrat bronze), pour préparer le profilage, la recette et le guide FME avant que le workspace existe,
et fournir les comptages de référence de la recette.

Lancement (depuis la racine du dépôt, Python 3, bibliothèque standard uniquement) :

    py scripts/python/bronze.py
