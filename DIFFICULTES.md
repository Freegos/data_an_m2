# Journal des difficultés

> Matière première du rapport : chaque obstacle rencontré, ce qu'il a coûté et comment on l'a résolu ou contourné.
> **À compléter au fil de l'eau** par Adrien, Thibault ou l'assistant, dès qu'une difficulté apparaît (même petite, même non résolue).
> Les défauts de qualité restent listés dans CLAUDE.md section 5 ; ici, on raconte **le problème et la justification du choix**.

## Comment ajouter une entrée

Copier le modèle ci-dessous à la fin de la bonne catégorie, avec le numéro suivant (DIF-NN).

```markdown
### DIF-NN — Titre court
- **Date / auteur** : JJ/MM/AAAA, Prénom
- **Couche** : source | bronze | silver | gold | FME | tableau de bord | organisation
- **Problème** : ce qu'on a constaté (chiffres si possible).
- **Impact** : ce que ça empêchait ou faussait.
- **Solution / contournement** : ce qu'on a fait, et pourquoi plutôt qu'une autre option.
- **Statut** : résolu | contourné | limite assumée | ouvert
- **Liens** : décision (D..), défaut (CLAUDE.md §5), fichier, section du rapport.
```

Catégories : **Sources et qualité des données** · **Modélisation** · **FME et outillage** · **Organisation et périmètre**.

---

## Sources et qualité des données

### DIF-01 — Le référentiel des députés ne contient pas le sexe
- **Date / auteur** : 18/11/2026, binôme
- **Couche** : source
- **Problème** : `liste_deputes_excel.csv` ne donne ni le sexe ni la date de naissance, alors que le genre est l'axe central du sujet.
- **Impact** : impossible de répondre aux questions métier sans source supplémentaire.
- **Solution / contournement** : genre déduit de la civilité (« M. », « Mme ») de `orateurs/orateur/nom` dans les débats. Pas de 4e source (Datan abandonné). 9 députés n'ayant jamais parlé restent en genre « non déterminé ».
- **Statut** : contourné
- **Liens** : D09, D18 ; CLAUDE.md §5 (9 députés sans prise de parole).

### DIF-02 — `votant` est tantôt un objet, tantôt une liste
- **Date / auteur** : 18/11/2026, binôme
- **Couche** : source → silver
- **Problème** : dans le JSON des scrutins, `decompteNominatif.*.votant` est un objet (et non une liste) dans 41 880 cas, quand il n'y a qu'un seul votant.
- **Impact** : un aplatissement naïf perd ces votes ou plante.
- **Solution / contournement** : normalisation en liste avant le `JSONFragmenter`.
- **Statut** : à implémenter dans FME
- **Liens** : CLAUDE.md §5.

### DIF-03 — Les absents ne figurent pas dans les votes
- **Date / auteur** : 18/11/2026, binôme
- **Couche** : source → gold
- **Problème** : seuls les votants (pour, contre, abstention, non-votant) sont listés ; un député absent n'apparaît nulle part.
- **Impact** : la participation ne peut pas se compter ligne à ligne.
- **Solution / contournement** : taux de participation rapporté à `nombreMembresGroupe`, calculé dans le tableau de bord (mesure non additive).
- **Statut** : contourné
- **Liens** : D22.

### DIF-04 — `positionMajoritaire` inutilisable pour les motions de censure
- **Date / auteur** : 18/11/2026, binôme
- **Couche** : source → silver
- **Problème** : dans les motions de censure, `positionMajoritaire` vaut « pour » pour tous les groupes.
- **Impact** : « a voté comme son groupe » serait faux pour ces scrutins.
- **Solution / contournement** : indicateur non calculé pour les MOC.
- **Statut** : limite assumée
- **Liens** : D19 ; CLAUDE.md §5.

### DIF-05 — Interventions coupées en plusieurs paragraphes
- **Date / auteur** : 18/11/2026, binôme
- **Couche** : source → silver
- **Problème** : une prise de parole interrompue est découpée en plusieurs `paragraphe` (texte finissant par « … »).
- **Impact** : surcompte des interventions des orateurs souvent interrompus, donc biais directement lié à la question 2.
- **Solution / contournement** : fusion des morceaux d'une même intervention.
- **Statut** : à implémenter (`fme/02_silver.fmw`)
- **Liens** : CLAUDE.md §5.

### DIF-06 — Orateurs hors référentiel et orateurs collectifs
- **Date / auteur** : 18/11/2026, binôme
- **Couche** : silver → gold
- **Problème** : 170 orateurs et 79 votants absents du CSV (anciens députés, ministres) ; 2 678 paragraphes sans `id_acteur` (« Plusieurs députés »).
- **Impact** : clés étrangères orphelines.
- **Solution / contournement** : membre « inconnu » dans D_DEPUTE + trace dans la table `REJET`.
- **Statut** : contourné
- **Liens** : CLAUDE.md §4 et §5.

### DIF-07 — La présidence de séance n'est pas toujours marquée
- **Date / auteur** : 18/11/2026, binôme
- **Couche** : silver
- **Problème** : `roledebat="president"` est parfois absent.
- **Impact** : les interventions de présidence gonfleraient la parole du député qui préside.
- **Solution / contournement** : détection par le nom de l'orateur (« M. le président », « Mme la présidente »), exclusion des faits.
- **Statut** : à implémenter (`fme/02_silver.fmw`)
- **Liens** : CLAUDE.md §5.

## Modélisation

### DIF-08 — Un même groupe a plusieurs identifiants
- **Date / auteur** : 18/11/2026, binôme
- **Couche** : silver → gold
- **Problème** : le CSV identifie les groupes par libellé, le JSON par `PO…`, avec plusieurs `PO` pour un même groupe.
- **Impact** : la correspondance exigerait un historique des appartenances.
- **Solution / contournement** : groupe actuel (CSV) utilisé dans les trois faits.
- **Statut** : limite assumée (à citer dans le rapport)
- **Liens** : D19.

### DIF-09 — Identifier la personne interrompue
- **Date / auteur** : 18/11/2026, binôme
- **Couche** : gold
- **Problème** : le XML indique qui interrompt, pas qui est interrompu.
- **Impact** : la question 2 (« par qui ? ») est sans réponse sans règle explicite.
- **Solution / contournement** : interrompu = orateur du dernier paragraphe `PAROLE` précédent dans la séance (tri sur `ordre_absolu_seance`, valeur de la feature précédente dans FME). Rôle multiple de D_DEPUTE dans F_INTERRUPTION.
- **Statut** : résolu (règle)
- **Liens** : CLAUDE.md §4.

## FME et outillage

### DIF-10 — Volume décompressé au-dessus de 500 Mo
- **Date / auteur** : 18/11/2026, binôme
- **Couche** : FME
- **Problème** : 93 Mo compressés, environ 560 Mo décompressés (665 XML, 9 969 JSON).
- **Impact** : dépassement de la limite visée et lectures longues.
- **Solution / contournement** : lecture directe dans les zip par les readers FME.
- **Statut** : ouvert (à vérifier dans FME)
- **Liens** : D07.

## Organisation et périmètre

### DIF-11 — Ambition du projet à contenir
- **Date / auteur** : 10/12/2026, binôme
- **Couche** : organisation
- **Problème** : de nombreuses pistes (âge, profession, type de débat, durée de parole, 4e source) dépassaient le temps disponible.
- **Impact** : risque de ne pas finir.
- **Solution / contournement** : version minimale conforme à la fiche, ~4 h à deux ; pistes écartées citées comme limites.
- **Statut** : résolu
- **Liens** : D16, D17, D18, D20.
