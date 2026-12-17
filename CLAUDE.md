# CLAUDE.md — Projet Data Engineering M2 : « Qui parle à l'Assemblée ? »

> Fiche de reprise du projet, pour un membre du binôme ou un assistant (Claude Code…).
> Sources de vérité : ce fichier, le **journal des décisions** (`journal_decisions.md`, D01 à D25, résumé section 9) et le **journal des difficultés** (`DIFFICULTES.md`).
> Dernière mise à jour : 17/12/2026 — chaîne complète relancée avec succès (DIF-41) ; journal des échecs dans `00_pipeline.fmw` (D40, DIF-40) ; 14/12/2026 — gold complet (`03_gold.fmw` reconstruit, D39, recette 25/25) ; orchestrateur `00_pipeline.fmw` opérationnel (DIF-39) ; silver complet (recette 22/22) ; bronze complet ; feuille de route en section 11.

---

## 1. Le cadre en bref

| | |
|---|---|
| **Cours** | Data Engineering, M2 Mathématiques appliquées aux données, Université de Rennes |
| **Enseignant** | M. Emmanuel Paul (emmanuel.paul@univ-rennes.fr) |
| **Binôme** | Adrien Albaladejo et Thibault Hubert |
| **Outil imposé** | FME, architecture en médaillon (bronze, silver, gold) |
| **Livrables** | workspace FME, base cible SQLite, DDL, recette, tableau de bord (outil libre), rapport de 15 pages maximum |
| **Statut** | Sujet libre **accepté le 18/11/2026** (« techniquement conforme »). Le sujet est **figé** : tout changement de sources ou de faits doit être soumis à nouveau à M. Paul. |
| **Ambition** | Petit projet de M2 : **respecter la fiche, rien de plus**. Objectif : environ **4 h de travail à deux** (D17). |
| **Jalon connu** | Le modèle dimensionnel doit être « validé à J2 » (grille d'évaluation). |

## 2. Le sujet

**Titre** : *Qui parle à l'Assemblée ? Genre et activité parlementaire, 17e législature.*

**Problématique** : une fois élues, les députées pèsent-elles autant que les députés dans le travail parlementaire ?
On transpose à l'hémicycle le constat de l'Arcom et de l'INA sur les médias : les femmes y sont plus présentes qu'entendues (43 % des personnes en plateau, 34 % du temps de parole, Arcom 2023).

**Les trois questions métier** (une par fait) :
1. Les députées prennent-elles la parole en proportion de leur nombre, selon l'heure de la séance ?
2. Sont-elles plus souvent interrompues, et par qui ?
3. Participent-elles autant aux votes, et suivent-elles autant la position de leur groupe ?

**Axes d'analyse** : genre, groupe politique, région et département (de la circonscription), créneau horaire, mois.
**Écartés** (D18, D20) : tranche d'âge, profession, type de débat, bloc politique. À citer comme limites ou pistes dans le rapport.

## 3. Les données

Trois fichiers, tous de data.assemblee-nationale.fr, sous Licence ouverte, téléchargés le 18/11/2026 dans `data/raw/`. **Pas de 4e source** (D18).

| Fichier | Format | Contenu | Volume | Période |
|---|---|---|---|---|
| `liste_deputes_excel.csv` | CSV `;`, **Latin-1** | Députés en exercice : id (sans `PA`), prénom, nom, région, département, circonscription, profession, groupe (complet et abrégé). **Ni sexe ni date de naissance.** | 574 lignes, 12 groupes | état au 18/11/2026 |
| `debats_syseron.xml.zip` | XML, 1 fichier par séance | Comptes rendus des séances | 665 séances, 329 283 paragraphes avec orateur, dont 79 951 interruptions | 18/07/2024 → 17/11/2026 |
| `Scrutins.json.zip` | JSON, 1 fichier par scrutin | Scrutins et votes nominatifs | 9 969 scrutins, 1 468 338 votes | 08/10/2024 → 17/11/2026 |

- Liens : [députés](https://data.assemblee-nationale.fr/acteurs/deputes-en-exercice) · [débats](https://data.assemblee-nationale.fr/travaux-parlementaires/debats) · [votes](https://data.assemblee-nationale.fr/travaux-parlementaires/votes)
- **Taille** : 93 Mo compressés, environ 560 Mo décompressés. **FME lit directement dans les zip** (D07, validé le 10/12/2026). ⚠️ Le XML se désigne par `…\debats_syseron.xml.zip\xml\compteRendu\*.xml` : le zip seul échoue (double extension `.xml.zip`, voir DIF-10).
- **Ne jamais modifier `data/raw/`.**

### Structure des fichiers

**XML des débats** (`compteRendu`, espace de noms par défaut `http://schemas.assemblee-nationale.fr/referentiel`)
- `metadonnees` : `dateSeance` au format brut `20240718150000000`, `numSeance`, `session`, `seanceRef` (format `RUANR5L17S2024IDS28537`, le même que dans les scrutins : **clé de liaison séance**).
- `contenu` : des `point` imbriqués (`nivpoint="99"` pour les suspensions).
- `paragraphe` : attributs `id_acteur="PA…"`, `id_mandat`, `code_grammaire` (`PAROLE`, `DISC`, `SCRUT`, `INTERRUPTION…`), `roledebat="president"` (pas toujours présent), `valeur_ptsodj`, `ordre_absolu_seance`.
- `orateurs/orateur/nom` (« Mme Sophia Chikirou », « M. le président ») : **la civilité donne le genre** (D09). `orateurs/orateur/id` est **sans** `PA`.
- `texte` contient des balises mêlées au texte (`<italique>` pour les didascalies, `<br/>`, `<exposant>`).

**JSON des scrutins**
- `scrutin` → `ventilationVotes.organe.groupes.groupe[]` : `organeRef` (`PO…`), `nombreMembresGroupe`, `vote.positionMajoritaire`, puis `vote.decompteNominatif.{pours, contres, abstentions, nonVotants}.votant` (`acteurRef`, `mandatRef`, `parDelegation`, `causePositionVote` : `MG` membre du gouvernement, `PSE` président de séance).
- **Les absents ne sont pas listés** : la participation se calcule par rapport à `nombreMembresGroupe`.
- **Piège** : `votant` est un objet, et non une liste, dans 41 880 cas.
- « A voté comme son groupe » se calcule **à l'intérieur de chaque bloc de groupe du JSON** : position du votant contre `positionMajoritaire` (D19).

**Clés de liaison** : identifiant député `PA…` (à préfixer côté CSV et `orateur/id`), identifiant séance `seanceRef`.

## 4. Le modèle (version minimale)

### Base relationnelle source (SQLite) — D21
**6 tables, 6 clés étrangères** :
`GROUPE` · `DEPUTE → GROUPE` · `SEANCE` · `INTERVENTION → SEANCE, DEPUTE` · `SCRUTIN → SEANCE` · `VOTE → SCRUTIN, DEPUTE`.
Région, département et circonscription sont des **colonnes** de DEPUTE. Les interruptions sont les lignes d'INTERVENTION dont le `code_grammaire` commence par `INTERRUPTION`.

### Entrepôt gold (schéma en étoile)

| Fait | Grain | Mesures (additives) | Dimensions |
|---|---|---|---|
| **F_INTERVENTION** | une prise de parole d'un député dans une séance | nb d'interventions (=1), nb de mots | DATE_HEURE, DEPUTE, GROUPE |
| **F_INTERRUPTION** | une interruption d'un député pendant la parole d'un autre | nb d'interruptions (=1), nb de mots | DATE_HEURE, DEPUTE **interrompant**, DEPUTE **interrompu**, GROUPE (de l'interrompant) |
| **F_VOTE** | un député sur un scrutin | a voté (0/1), a voté comme son groupe (0/1) | DATE_HEURE, DEPUTE, GROUPE |

Les mesures non additives (part de parole, taux de participation, interruptions par député) sont **calculées dans le tableau de bord**, pas stockées (D22). Pas de durée estimée par `stime`.

**Dimensions** (D20) :
- **DATE_HEURE** : date, heure, **créneau** (matin, après-midi, soir), jour de la semaine, mois, session. C'est la réponse au conseil du prof sur la séance : la séance relève du temps.
- **DEPUTE** (dénormalisée, conseil du prof) : clé de substitution, **genre** (M, F, « non déterminé »), groupe actuel, circonscription, **département → région**. **Pas de nom ni de prénom en gold** (pseudonymisation). Membre « inconnu » pour les orateurs hors référentiel.
- **GROUPE** : les 12 groupes du CSV. Redondante avec DEPUTE, mais gardée comme dimension partagée pour filtrer les trois faits.
- **Groupe actuel partout** (D19) : pas d'historique, pas de correspondance `PO`. Limite citée dans le rapport.

**Dimensions partagées** : DATE_HEURE, DEPUTE, GROUPE.

**Difficultés de modélisation revendiquées** :
- **rôle multiple** : DEPUTE interrompant et DEPUTE interrompu ;
- **membre inconnu** : orateurs collectifs (« Plusieurs députés »), anciens députés et ministres absents du CSV, genre non déterminé ;
- **hiérarchie** département → région dans DEPUTE ;
- XML et JSON à aplatir.

**Règle « interrompu »** : l'orateur du dernier paragraphe `PAROLE` qui précède l'interruption dans la même séance (tri sur `ordre_absolu_seance` ; dans FME : `Sorter` puis `AttributeManager` avec valeurs des features précédentes, ou équivalent).

**Analyse par région des protagonistes** : grâce au rôle multiple, on peut ventiler les interruptions par région de celui qui interrompt et de celui qui est interrompu. Toujours **rapporter au nombre de députés** de la région, **contrôler à groupe égal** (la région est liée à la couleur politique) et signaler les **petites régions** (Corse, outre-mer, Français de l'étranger).

## 5. Défauts de qualité (déjà mesurés, à traiter en silver)

La fiche demande au moins 15 types de défauts, sur au moins 2 sources, dans 4 catégories, avec un profilage. **15 sont traités** ; 2 sont constatés mais hors périmètre.

| Catégorie | Défaut | Source | Traitement |
|---|---|---|---|
| Format | CSV en Latin-1 | CSV | Encodage du reader |
| Format | Dates brutes `yyyyMMddHHmmssSSS` | XML | ISO 8601, heure de Paris |
| Format | Nombres stockés en texte | XML, JSON | Conversion de type |
| Format | `votant` est un objet et non une liste (41 880 cas) | JSON | Normalisé en liste |
| Format | Balises mêlées au texte | XML | Retirées avant le comptage des mots |
| Format | Libellé de session écrit de deux façons (« 2024-2025 » et « 2024 -2025 ») | XML | Normalisé |
| Référence | Identifiant sans `PA` (CSV, `orateur/id`) ou avec (ailleurs) | CSV, XML | Préfixe `PA` ajouté |
| Référence | 79 votants et 170 orateurs absents du CSV (anciens députés, ministres) | JSON, XML | Membre inconnu + rejet tracé |
| Référence | 10 députés du CSV n'ont jamais pris la parole (hors présidence) | CSV, XML | Genre « non déterminé » |
| Valeur | 2 678 prises de parole sans `id_acteur` (« Plusieurs députés », « Un député ») | XML | Membre inconnu |
| Valeur | Orateurs désignés par leur fonction (« M. le président ») | XML | Exclus des faits (rôle de présidence) |
| Valeur | `roledebat` parfois absent pour le président | XML | Détecté par le nom de l'orateur |
| Valeur | Nombreuses valeurs `null` | JSON | Valeurs par défaut ou rejet |
| Valeur | `positionMajoritaire` vaut « pour » partout dans les motions de censure | JSON | « A voté comme son groupe » non calculé pour les MOC |
| Doublon | Interventions coupées en plusieurs paragraphes quand elles sont interrompues (texte finissant par « … ») | XML | Fusion des morceaux d'une même intervention |
| *Format* | *Espace insécable (U+00A0) dans 942 noms d'orateurs (« M. X »)* | *XML* | *Remplacée par une espace avant l'extraction de la civilité (DIF-13)* |
| *Référence* | *`id_acteur="PA0"` fictif dans 603 paragraphes* | *XML* | *Traité comme vide, repli sur `orateur/id` (DIF-14)* |
| *Doublon* | *`ordre_absolu_seance` non unique (14 paires)* | *XML* | *Tri sur `ordre_absolu_seance` puis `id_syceron` (DIF-15)* |
| *Valeur* | *Deux civilités pour 4 députés (erreurs isolées : 1 à 5 occurrences contre plus de 100)* | *XML* | *Civilité majoritaire (DIF-32)* |
| *Référence* | *`orateur/id` à `0` (2 393, orateurs collectifs) ou négatif (318, personnes extérieures)* | *XML* | *`0` traité comme vide ; négatifs en membre inconnu (DIF-29)* |
| *Valeur* | *Plusieurs orateurs dans 1 040 paragraphes* | *XML* | *Tous gardés en bronze (`B_ORATEUR`) ; règle silver à trancher (DIF-12)* |
| *Référence* | *Groupe identifié par libellé (CSV) et par `PO…` (JSON), plusieurs `PO` pour un même groupe* | *CSV, JSON* | *Constaté ; contourné par D19* |
| *Format* | *Entités XML (`&amp;`) dans 1 173 textes* | *XML* | *Décodées en silver (DIF-18)* |
| *Valeur* | *4 `<orateur>` (présidents) hors de tout paragraphe* | *XML* | *Écartés en silver (DIF-18)* |
| *Référence* | *`organeRef` fictif `PO0` pour tous les groupes de 12 scrutins (146 blocs `PO0` dans 14 scrutins, 1 916 votants)* | *JSON* | *Alignement NULL, jointure sur blocs uniques (DIF-26)* |
| *Valeur* | *Intitulés de points incohérents (casse, « (suite) »)* | *XML* | *Constaté ; hors périmètre (pas de TYPE_DEBAT)* |

*En italique : les défauts découverts le 10/12/2026 par le prototype bronze et le bronze FME (en réserve, ou traités en plus si c'est bon marché), puis les 2 défauts constatés hors périmètre.*

## 6. Médaillon et FME (D26, D27)

**Principe (D26) : le plus de FME possible, le moins de Python et de SQL.** Toute transformation faisable raisonnablement avec des transformers FME (renommage, typage, dates, chaînes, jointures, tri, agrégats, tests, rejets) **se fait dans FME**. Le SQL ne sert qu'à ce qui l'exige : les DDL (livrables), la recette et le profilage, et un `SQLExecutor` uniquement si un traitement est vraiment impraticable en transformers (le justifier dans `DIFFICULTES.md`). Le Python se limite au prototype bronze, un **outil de préparation** qui ne fait pas partie de la chaîne livrée.

**Un workspace par couche, plus un lanceur (D27, remplace D23)**, dans `fme/` :

| Fichier | Lit | Écrit | Contenu |
|---|---|---|---|
| `00_pipeline.fmw` | — | — | 3 `WorkspaceRunner` qui enchaînent les couches dans l'ordre (tout relancer d'un clic) |
| `01_bronze.fmw` | `data/raw/` (dans les zip) | `data/bronze/bronze.sqlite` | 3 readers (CSV ; XML ; JSON), aplatissement, copie fidèle + métadonnées d'ingestion (fichier, date de chargement) |
| `02_silver.fmw` | `bronze.sqlite` | `data/silver/silver.sqlite` | Nettoyage en transformers : `DateTimeConverter` (dates), préfixe `PA`, retrait des balises, fusion des interventions coupées, genre par la civilité, `Tester` vers la table `REJET` (ligne, règle, motif) ; base relationnelle 6 tables, 6 FK |
| `03_gold.fmw` | `silver.sqlite` | `data/gold/gold.sqlite` | Dimensions et faits de l'étoile (jointures, clés de substitution, membre inconnu, règle « interrompu ») |

- **Pourquoi plusieurs fichiers** : les lectures bronze sont longues (665 XML, 9 969 JSON) et ne sont pas relancées à chaque essai sur silver ou gold ; git ne fusionne pas les `.fmw`, donc **un fichier = un seul éditeur à la fois** (Adrien et Thibault travaillent en parallèle sur deux couches) ; le médaillon est lisible dans l'arborescence.
- **Chemins relatifs** (paramètres publiés ou `$(FME_MF_DIR)`), car le dossier OneDrive n'a pas le même chemin chez les deux membres du binôme.
- Le journal d'exécution, ce sont les logs FME (non versionnés).
- **Contrat bronze** : les noms des tables et des colonnes bronze sont fixés par le prototype `scripts/python/bronze.py` (dictionnaire `CONTRAT`) ; `01_bronze.fmw` doit produire les mêmes tables et colonnes, et les mêmes comptages, qui servent de recette. Si FME produit naturellement une forme différente, **on adapte le contrat**, pas le workspace. 8 tables, plus `source_fichier` et `date_chargement` (une table par élément lu, **aucune jointure en bronze**) : `B_DEPUTE` (574), `B_SEANCE` (665), `B_SEANCE_REF` (665), `B_PARAGRAPHE` (363 589), `B_ORATEUR` (330 397), `B_SCRUTIN` (9 969), `B_SCRUTIN_GROUPE` (119 628), `B_VOTANT` (1 468 338). **La référence est désormais la base produite par FME** (le prototype Python ne suit plus le contrat XML : pas de `B_SEANCE_REF` ; `xml_id` et `xml_parent_id` remplacent `id_syceron` pour rattacher les orateurs). Le détail, colonne par colonne, est dans `fme/guide_fme.md` §1.

### Pistes FME
- **XML** : Reader XML sur `*.xml` (dans le zip), élément = `paragraphe`, aplatissement activé ; second Reader sur `metadonnees`, joint par FeatureMerger sur `fme_basename`. Si le texte mêlé de balises est mal lu, passer par un XQueryExtractor.
- **JSON** : Reader JSON, puis JSONFragmenter jusqu'aux votants. Gérer le cas `votant` objet.
- **Lancer les lectures longues dès le début de la séance** (665 XML, 9 969 JSON).

## 7. Tableau de bord (D24)

- **6 visuels** : un indicateur et un graphique par fait ; le **profil horaire des prises de parole par genre** (visuel métier) ; la **série mensuelle** (pause d'été, pic budgétaire d'automne = effet calendaire).
- **Filtres** : genre et **région**.
- Les réponses aux trois questions métier.
- **Bonus** : interruptions par région des protagonistes, par député, avec les précautions de la section 4.
- **Aucune donnée personnelle identifiante** : uniquement des agrégats.
- Outil : **Streamlit**, déployé sur **Streamlit Community Cloud** (D34). Plan B : GitHub Pages + stlite. Analyses, formules et pages : **`dashboard/specification.md`** (D31).
- L'app lit `dashboard/data/` : des agrégats calculés à partir du gold par `dashboard/build_agregats.py` (fait × mois × créneau × genre × groupe × région ; pour les interruptions, région et genre de celui qui interrompt et de celui qui est interrompu). Elle ne lit jamais `gold.sqlite` directement.
- **Règle de confidentialité** : toute case qui contient moins de 5 députés est masquée. À mentionner dans le rapport.
- Ouvrir l'app avant le rendu pour la réveiller (veille après 12 h sans visite).

## 8. Arborescence

Organisation décidée le 10/12/2026 (D25) : les données sont rangées **par couche du médaillon**, les scripts **par langage**.

```
data_an_m2/
├── CLAUDE.md            ← ce fichier (fiche de reprise)
├── .claude/skills/fmw/  ← skill Claude Code : inspecter, modifier, exécuter les .fmw (D28)
├── DIFFICULTES.md       ← journal des difficultés, à remplir au fil de l'eau (voir ci-dessous)
├── journal_decisions.md ← journal complet des décisions (D01, D02…), résumé en section 9
├── explications.md      ← objectif, entrées et sorties de chaque couche, stratégie de rechargement
├── administratif/       ← lettre au prof, échanges
├── data/
│   ├── raw/             ← sources d'origine (zip + csv), ne jamais modifier
│   ├── bronze/          ← bronze.sqlite + bronze_rejets.sqlite (REJET_BRONZE, D30)  (non versionnés, régénérables)
│   ├── silver/          ← silver.sqlite  (non versionné, régénérable)
│   └── gold/            ← gold.sqlite    (VERSIONNÉ : lu par le tableau de bord, rendu au prof)
├── scripts/
│   ├── sql/             ← ddl_source.sql, ddl_gold.sql, recette.sql, profilage.sql (SQL réduit au strict nécessaire, D26)
│   └── python/          ← bronze.py : prototype du bronze (contrat bronze), outil de préparation hors chaîne livrée
├── fme/                 ← 00_pipeline, 01_bronze, 02_silver, 03_gold, 90_verification_idempotence (.fmw, D27, D29) + guide_fme.md
├── dashboard/           ← specification.md (analyses, D31), app.py (Streamlit), captures/
│   └── data/            ← agrégats commités, quelques Mo (D34)
└── rapport/             ← rapport (8 à 10 pages visées, 15 max)
```

- Chaque dossier contient un `README.md` qui décrit son contenu attendu.
- **Git** : `.gitignore` exclut tous les `*.sqlite` sauf `data/gold/gold.sqlite`. Bronze et silver se régénèrent avec FME (ou le prototype Python). Les zip de `data/raw/` sont versionnés (89 Mo ; aucun fichier ne dépasse la limite GitHub de 100 Mo).
- Chemins dans FME et les scripts : **relatifs à la racine du dépôt**, pour que le projet tourne chez les deux membres du binôme (le dossier est sous OneDrive, chemins absolus différents).

### `DIFFICULTES.md` : le journal des difficultés

Fichier à la racine qui recense **toutes les difficultés rencontrées**, pour **justifier notre travail dans le rapport** (choix de modélisation, contournements, limites assumées).

- **Quand l'alimenter** : dès qu'un obstacle apparaît, même petit ou non résolu (donnée manquante ou incohérente, transformer FME qui ne se comporte pas comme prévu, requête trop lente, choix entre deux options, retour du prof…). Une entrée vite écrite vaut mieux qu'un souvenir flou au moment de rédiger.
- **Qui** : Adrien, Thibault ou l'assistant. L'assistant **doit** y ajouter une entrée à chaque difficulté rencontrée pendant une session.
- **Format** : une entrée `DIF-NN` (numérotation continue) rangée dans l'une des 4 catégories (sources et qualité des données, modélisation, FME et outillage, organisation et périmètre), avec date et auteur, couche, problème (chiffré si possible), impact, solution ou contournement **et pourquoi**, statut (résolu, contourné, limite assumée, ouvert), liens (décision D.., défaut §5, fichier, section du rapport). Le modèle est en tête du fichier.
- **Articulation** : la section 5 de ce fichier liste les *défauts de qualité* (exigence de la fiche) ; `DIFFICULTES.md` raconte *le problème et la justification du choix*. Une décision du journal (D..) qui naît d'une difficulté y est référencée.
- **Usage final** : à la rédaction, les entrées alimentent les parties « difficultés rencontrées », « choix de modélisation » et « limites et pistes » du rapport.

Conventions : tables en MAJUSCULES (`D_DEPUTE`, `F_VOTE`, `REJET`) ; colonnes en snake_case ; dates en ISO 8601.

## 9. Journal des décisions (résumé)

| N° | Décision | Statut |
|---|---|---|
| D01–D03 | Sujet : Assemblée nationale, 17e législature | Clos |
| D04 | Sources : CSV députés, XML débats, JSON scrutins | Clos (figé) |
| D05 | Faits : F_INTERVENTION, F_INTERRUPTION, F_VOTE | Clos (figé) |
| D07 | Lecture dans les zip pour rester sous 500 Mo | Clos (validé dans FME le 10/12/2026) |
| D08 | Sujet accepté par M. Paul | Clos |
| D09 | Le genre va dans DEPUTE, tiré de la civilité dans les débats | Clos |
| D16 | Pas de dimension SEANCE : le créneau va dans DATE_HEURE | Clos (TYPE_DEBAT abandonné) |
| **D17** | **Version minimale conforme à la fiche, ~4 h à deux, kit préparé par Claude** | Clos |
| D18 | Abandon de Datan, de l'âge et de la profession | Clos |
| D19 | Groupe actuel (CSV) dans les trois faits | Clos |
| D20 | Dimensions DATE_HEURE, DEPUTE (genre, groupe, département → région), GROUPE | Clos |
| D21 | Base relationnelle : 6 tables, 6 clés étrangères | Clos |
| D22 | 2 mesures additives par fait ; pas de durée ni de mesure non additive stockée | Clos |
| D23 | Un seul workspace FME, silver et gold en SQL via SQLExecutor | **Remplacée par D26 et D27** |
| D24 | Tableau de bord : 6 visuels, filtres genre et région | Précisée par D31 |
| D25 | Arborescence : `data/{raw,bronze,silver,gold}`, `scripts/{sql,python}`, `fme/`, `dashboard/`, `rapport/` ; seule `gold.sqlite` versionnée ; `DIFFICULTES.md` et `journal_decisions.md` à la racine | Clos |
| **D26** | **Le plus de FME possible** : transformations en transformers ; SQL limité aux DDL, à la recette, au profilage (et aux cas impraticables justifiés) ; Python limité au prototype bronze | Clos |
| D27 | Un workspace par couche (`01_bronze`, `02_silver`, `03_gold`) + lanceur `00_pipeline` (WorkspaceRunner) | Clos |
| D28 | Skill `fmw` : l'assistant modifie et exécute les `.fmw` par fichier ; readers, writers et nouveaux types de transformers posés dans Workbench | Clos |
| D29 | Idempotence vérifiée par `fme/90_verification_idempotence.fmw` (générique, `ChangeDetector`), appelé plus tard par `00_pipeline` | Clos |
| D30 | Base des rejets `data/bronze/bronze_rejets.sqlite` (`REJET_BRONZE`) : tous les ports de rejet reliés, aucune erreur silencieuse | Clos |
| D31 | Tableau de bord : Streamlit sur Hugging Face Space public, **agrégats seulement** ; indice de représentation, distributions, à groupe égal, IC bootstrap (`dashboard/specification.md`) | Clos ; hébergement remplacé par D34 |
| D32 | Interruption à plusieurs : une ligne par orateur interrompant | Clos |
| D33 | Blocs de position vides écartés en bronze (`TF_BLOC_VIDE`) ; complétude prouvée par rapprochement avec les décomptes officiels | Clos |
| D34 | Conserver `type_scrutin` (`SPO`, `SPS`, `MOC`) en dimension dégénérée de `F_VOTE` (ex-Q1) | Clos |
| D35 | Grain de `F_VOTE` limité aux votes listés (pas de génération des absents, ex-Q2) | Clos |
| D36 | `a_vote_comme_groupe` à `NULL` pour non-votants, abstentions, `MOC` et `PO0` ambigus (ex-Q3) | Clos |
| D37 | Contrat d'entrée Silver strict (6 tables D21 / `maquette_gold.py`) pour la spécification `03_gold.fmw` | Remplacée par D39 |
| D38 | Tunnels (`Junction`) pour la lisibilité des jointures en étoile de `03_gold.fmw` | Clos |
| **D39** | **Gold reconstruit sur le silver réel** : règles du silver reprises, une jointure date par fait, membre inconnu par expression, clé de repli `aucun`, rejets = arrêt | Clos |
| D34 | Déploiement : **Streamlit Community Cloud** (plan B : GitHub Pages + stlite ; Hugging Face écarté) ; agrégats dans `dashboard/data/` ; cases de moins de 5 députés masquées | Proposé, à valider à deux |
| D35 | Orchestrateur `00_pipeline.fmw` : séquentiel, recette après chaque couche, `Terminator` si échec, table `EXECUTION` ; agrégats du tableau de bord **hors** orchestrateur | Clos ; précisée par D40 |
| D40 | Échecs journalisés dans `EXECUTION` (`statut = ko`) ; writer remplacé par un `FeatureWriter` ; un seul `Terminator`, après l'écriture | Clos |

Journal complet : [journal_decisions.md](journal_decisions.md), à la racine du dépôt (contexte, options, justification, conséquences de chaque décision). Toute nouvelle décision s'y ajoute (D36, D37…) **et** sa ligne de résumé ici. Les **questions ouvertes** (Q1, Q2…) sont en fin de journal ; une fois tranchées, elles deviennent des décisions. D06 et D10 à D15 sont à compléter.

## 10. Points ouverts

1. ~~**Lecture dans les zip** (D07)~~ : validée le 10/12/2026 (DIF-10).
2. **Déploiement (D34)** : à valider à deux ; vérifier si la fiche exige une app en ligne.
3. **Licence FME** : vérifier que les deux membres du binôme y ont accès.
4. **Date de rendu** et date du jalon J2 : à confirmer.
5. **Lettre au prof** : elle évoquait l'âge et la profession comme ventilations. Ce ne sont ni des sources ni des faits : une phrase dans le rapport suffit (option prudente : une ligne au prof).
6. `data/raw/sources.txt` est incomplet : ajouter les liens des débats et des votes, et la licence.
7. **Journal des décisions** : D06 et D10 à D15 ne sont documentées nulle part dans le dépôt ; les retrouver (échanges du binôme) et compléter `journal_decisions.md`. Les entrées D01 à D24 ont été reconstituées le 10/12/2026 à partir de ce fichier : à relire par le binôme.
8. **Chemins relatifs dans FME** : le dossier est sous OneDrive, avec des chemins absolus différents chez Adrien et Thibault.
9. ~~**Interruptions à plusieurs**~~ : une par orateur (D32).
10. ~~**Taille de bronze.sqlite**~~ (DIF-16) : 445 Mo pour le bronze FME complet, sous les 500 Mo.
11. ~~**Texte mêlé de balises dans FME**~~ : résolu le 10/12/2026, texte extrait de `xml_fragment` (DIF-18).
12. ~~**Lisibilité de `01_bronze.fmw`**~~ (DIF-19) : résolu le 11/12/2026.

## 11. Méthode de travail (« speedrun », D17)

- **Avant la séance, Claude prépare un kit** (en cours), rangé selon la section 8 : prototype `scripts/python/bronze.py` qui produit `data/bronze/bronze.sqlite` avec exactement les colonnes que FME produira ; DDL, profilage et recette (`scripts/sql/`) ; **guide FME pas à pas, couche par couche, transformer par transformer** (`fme/guide_fme.md`), qui porte l'essentiel des règles silver et gold (D26) ; app du tableau de bord (`dashboard/`) ; brouillon du rapport (`rapport/`).
- **Pendant la séance de 4 h**, en parallèle, chacun sur son `.fmw` (D27) : Adrien construit `01_bronze` puis `03_gold` ; Thibault construit `02_silver`, puis exécute la recette et le tableau de bord. Puis relecture du rapport à deux et rendu. *(Répartition indicative, à ajuster.)*
- **Règle d'or** : si une solution demande une jointure sur intervalles, un historique ou une nouvelle source, on documente la limite au lieu de la construire.

### Feuille de route jusqu'au rendu (au 11/12/2026)

| # | Étape | Qui | Statut |
|---|---|---|---|
| 1 | Bronze CSV + XML (5 tables), vérifié par `fme.exe` | Adrien + Claude | ✅ fait (commit `b657780`) |
| 2 | Bronze lisible : schémas XML réduits, colonnes du writer verrouillées (DIF-19) | Claude (par fichier) | ✅ fait (11/12) |
| 3 | Bronze JSON : poser un reader JSON et **un** `JSONFragmenter` | Adrien, dans Workbench | ✅ fait (11/12) |
| 4 | Bronze JSON : 3 tables (`B_SCRUTIN`, `B_SCRUTIN_GROUPE`, `B_VOTANT`), `TF_FORMAT_VOTANT` ; bookmarks par fichier | Claude (par fichier) | ✅ construit et testé sur 11 scrutins (DIF-20) ; **exécution complète à faire par Adrien** |
| 4 bis | **Bronze validé** : exécution complète (Adrien, 11/12, 17 min) ; recette 14/14 (`scripts/sql/recette_bronze.sql`) ; puis filtre des blocs vides (D33) | Adrien + Claude | ✅ ; **relancer une fois** pour profiter de D33 (plus rapide, 0 avertissement) |
| 5 | **Contrat silver ↔ gold** : `ddl_gold.sql` ✅ (provisoire sur Q1 à Q3) ; `ddl_source.sql` (6 tables + `REJET`) et liste des transformers à poser (guide §2 et §3) | Claude | `ddl_source.sql` à faire |
| 6 | `02_silver.fmw` (**personne S**) : poser reader SQLite bronze, writer SQLite silver, un exemplaire de `AttributeManager`, `DateTimeConverter`, `StringReplacer`, `TestFilter`, `FeatureJoiner`, `Sorter`, `Aggregator` ; Claude configure les règles §5 | personne S + Claude | ✅ fait (12/12) : 7 tables, recette 22/22 (`scripts/sql/recette_silver.sql`) |
| 7 | `03_gold.fmw` : posé par la personne G (13/12), **reconstruit par fichier le 14/12 sur le silver réel (D39, DIF-38)** : 43 transformers, 8 min 23 s, recette 25/25 (`scripts/sql/recette_gold.sql`), idempotent ; `data/gold/gold.sqlite` produit | personne G + Claude | ✅ (enregistré dans Workbench le 14/12) |
| 8 | Recette (`recette.sql`, idempotence par couche) et profilage | Claude | au fil de l'eau |
| 8 bis | `90_verification_idempotence.fmw` : poser 2 readers SQLite (*Single Merged Feature Type*), `ChangeDetector`, `Aggregator`, writer CSV (guide §5) | Adrien dans Workbench, puis Claude | à faire |
| 9 | `00_pipeline.fmw` (D35) : **reconstruit par fichier le 14/12 (DIF-39)** ; bronze → silver → gold, recette après chaque couche, `Terminator` si échec, table `EXECUTION` ; exécution complète 69 min, recettes 14/14, 22/22, 25/25 ; **journal des échecs le 17/12 (D40)** : `FeatureWriter` posé dans Workbench, branches `KO_*`, arrêt unique `STOP_PIPELINE`, 3 scénarios d'échec vérifiés | binôme puis Claude | ✅ (enregistré le 14/12) ; version D40 : **exécution complète réussie le 17/12** (33 min 34 s, recettes 14/14, 22/22, 25/25, gold identique ; DIF-41) ; vérifier qu'elle a bien été enregistrée dans Workbench avant commit |
| 10 | Tableau de bord : spécification ✅ ; `maquette_gold.py` (gold provisoire depuis le bronze FME) ✅ ; `build_agregats.py` (agrégats + IC) ✅ ; **`app.py` ✅ (lancé en local, testé)** ; **rebranché sur le vrai gold le 15/12** (`dashboard/data/agregats.sqlite` régénéré, plus de bandeau provisoire) ; déploiement Hugging Face Space ; brouillon du rapport | Claude, relecture binôme | en cours |
| 11 | **À valider avec la personne du gold** : questions ouvertes **Q1 à Q4** en fin de `journal_decisions.md` (type de scrutin dans `F_VOTE`, mesure « a voté », alignement nul, matrice qui interrompt qui) | binôme | Q1–Q3 tranchées (D34–D36) ; Q4 ouverte |

Principe constant (D28) : **le binôme pose les briques dans Workbench, Claude les configure et vérifie par fichier**, un `.fmw` à la fois, fermé pendant les modifications.

**Travail en parallèle silver / gold** : chacun ne touche **que son** `.fmw` (S : `02_silver`, G : `03_gold`) ; `git pull` avant de l'ouvrir, commit et push juste après l'avoir fermé. Le contrat commun est `scripts/sql/ddl_source.sql` : on ne le modifie pas sans prévenir l'autre. G travaille sur le `silver.sqlite` partiel produit par S (régénérable à tout moment).

### Consignes pour un assistant
- Répondre et documenter **en français**.
- Ne **jamais** modifier `data/raw/`.
- Toute modification de sources ou de faits est un **changement de sujet** : la signaler, elle doit passer par M. Paul.
- **Workspaces FME (D28)** : les readers, les writers et la première instance de chaque type de transformer se posent **dans Workbench** (par le binôme). L'assistant peut ensuite **inspecter, configurer, cloner, relier, exécuter (`fme.exe`) et vérifier** les `.fmw` par fichier avec le skill **`fmw`** (`.claude/skills/fmw/SKILL.md`), en modifiant toujours les deux parties du fichier. Il ne touche jamais un `.fmw` ouvert dans Workbench (présence d'un `.fmw.recover`), et tout `.fmw` modifié est rouvert et enregistré dans Workbench par un humain avant d'être commité.
- **Privilégier FME (D26)** : ne pas proposer de SQL ou de Python pour une transformation faisable en transformers FME ; la décrire dans `fme/guide_fme.md` (transformer, paramètres, ordre).
- Chaque nouveau défaut s'ajoute à la section 5 ; chaque décision, à `journal_decisions.md` et à son résumé (section 9) ; **chaque difficulté rencontrée, à `DIFFICULTES.md`** (voir section 8).
- **Tenir ce fichier à jour** au fil du travail (arborescence, chemins, statuts, points ouverts) et mettre à jour la date en tête.
- Respecter l'arborescence de la section 8 : fichiers SQL dans `scripts/sql/`, Python dans `scripts/python/`, bases dans `data/<couche>/`.
- Commiter par petites étapes, avec un message en français.
- **Numérotation partagée** (DIF-NN, Dnn, Qn) : faire `git pull` **juste avant** d'ajouter une entrée, et pousser peu après, pour ne pas prendre un numéro déjà utilisé par l'autre membre du binôme (collisions DIF-27 et DIF-30 le 11/12/2026).
- Rester dans la version minimale : ne rien ajouter qui ne soit pas exigé par la fiche sans le demander au binôme.
