# Qui parle à l'Assemblée ?
## Genre et activité parlementaire, 17e législature

**Rapport d'évaluation, Data Engineering, M2 Mathématiques appliquées aux données, Université de Rennes**
Adrien Albaladejo, Thibault Hubert et Nicolas Stéphan, décembre 2026.

> Version du 17/12/2026. Les passages marqués **[À COMPLÉTER]** attendent une capture, une mesure ou une décision du trinôme. La liste est récapitulée en fin de document.

---

## Introduction

**Problématique.** Une fois élues, les députées pèsent-elles autant que les députés dans le travail parlementaire ? Nous transposons à l'hémicycle un constat de l'Arcom sur les médias : en 2023, les femmes y représentaient 43 % des personnes présentes en plateau, mais seulement 34 % du temps de parole. Elles sont plus présentes qu'entendues.

**Trois questions métier**, une par fait de l'entrepôt :

1. **Parole.** Les députées prennent-elles la parole en proportion de leur nombre, et cela dépend-il de l'heure de la séance ?
2. **Interruptions.** Sont-elles plus souvent interrompues, et par qui ?
3. **Votes.** Participent-elles autant aux votes, et suivent-elles autant la position de leur groupe ?

**Cadre.** Le sujet libre a été accepté le 18/11/2026 (« techniquement conforme »). Il est figé : trois sources, trois faits. La chaîne est construite avec FME 2026.3 en architecture médaillon (bronze, silver, gold) sur des bases SQLite. Elle est restituée par un tableau de bord Streamlit.

**Méthode de travail.** Nous avons tenu deux journaux au fil du projet : un journal des décisions (D01 à D40) et un journal des difficultés (DIF-01 à DIF-41). Ils sont cités entre parenthèses dans le texte et fournis en annexe dans le dépôt. Le principe directeur (D26) est de faire **le plus possible en FME** : chaque règle de qualité est un transformer visible. Le SQL est réservé aux DDL, à la recette et au profilage.

---

## 1. Analyse et profilage des sources

### 1.1 Les trois sources

Les trois fichiers viennent de data.assemblee-nationale.fr, sous Licence ouverte (Etalab), qui autorise l'usage pédagogique. Ils ont été téléchargés le 18/11/2026.

| Source | Format | Contenu | Volume | Période |
|---|---|---|---|---|
| `liste_deputes_excel.csv` | CSV `;`, Latin-1 | Députés en exercice : identifiant, prénom, nom, région, département, circonscription, profession, groupe | 574 lignes, 12 groupes | état au 18/11/2026 |
| `debats_syseron.xml.zip` | XML, un fichier par séance | Comptes rendus intégraux des séances publiques | 665 séances, 363 589 paragraphes, 330 397 orateurs | 18/07/2024 → 17/11/2026 |
| `Scrutins.json.zip` | JSON, un fichier par scrutin | Scrutins et votes nominatifs, ventilés par groupe | 9 969 scrutins, 1 468 338 votes | 08/10/2024 → 17/11/2026 |

Le projet remplit les critères de la fiche :

- **Formats** : trois formats techniques différents, dont deux hiérarchiques (XML et JSON).
- **Volume** : plusieurs tables dépassent 100 000 lignes (1,47 million de votes, 363 589 paragraphes).
- **Période** : 28 mois de débats et 25 mois de scrutins, soit plus que les 12 mois exigés pour une série temporelle.
- **Taille** : les sources pèsent 93 Mo compressées et environ 560 Mo décompressées. Pour rester sous 500 Mo, FME lit **directement dans les archives zip** (D07) : les sources restent compressées dans le dépôt, et FME ne les décompresse que le temps de la lecture, dans son dossier temporaire (DIF-41). La base bronze complète pèse 447 Mo (DIF-16).

**Source relationnelle.** La source relationnelle multitable exigée par la fiche est la base SQLite que nous construisons en silver à partir des trois fichiers : 6 tables reliées par 6 clés étrangères (D21, §3.1). C'est sur cette base que le sujet a été accepté.

### 1.2 Structure et clés de liaison

- **XML des débats.**
  - Chaque compte rendu contient des `metadonnees`. On y trouve la date au format brut `20240718150000000` et l'identifiant de séance `seanceRef`.
  - Il contient aussi des `paragraphe` imbriqués dans des `point`. Chaque paragraphe a un code (`PAROLE`, `INTERRUPTION…`), un identifiant d'acteur `id_acteur` et un ordre dans la séance. Il contient un ou plusieurs `orateur`, dont le nom porte la civilité (« Mme … »), et un texte mêlé de balises.
- **JSON des scrutins.**
  - Chaque scrutin est ventilé par groupe : identifiant `organeRef`, effectif, position majoritaire.
  - Dans chaque groupe, les votants sont listés par position (pour, contre, abstention, non-votant). **Les absents ne sont pas listés.**
- **CSV des députés.** Il ne contient **ni le sexe ni la date de naissance**, alors que le genre est l'axe du sujet.
  - Nous déduisons donc le genre de la civilité utilisée dans les débats (D09, DIF-01).

Les sources se rapprochent par deux clés :

- l'**identifiant de député** `PA…`, sans le préfixe `PA` dans le CSV et dans `orateur/id` ;
- l'**identifiant de séance** `seanceRef`, présent dans le XML et dans le JSON.

### 1.3 Profilage

Le profilage a été mesuré sur la base bronze, copie fidèle des sources : comptages de valeurs manquantes, de doublons, de formats et de références orphelines. La recette bronze (§5) fige les comptages de référence. Principaux constats :

| Mesure | Résultat |
|---|---|
| Paragraphes avec orateur / sans orateur | 330 397 orateurs pour 363 589 paragraphes |
| Paragraphes d'interruption | 79 951 |
| Prises de parole sans `id_acteur` (orateurs collectifs) | 2 678 |
| `id_acteur` fictif `PA0` | 603 paragraphes |
| `orateur/id` à 0 / négatif | 2 393 / 318 |
| Paragraphes à plusieurs orateurs | 1 040 |
| Doublons de (séance, `ordre_absolu_seance`) | 14 paires |
| Noms d'orateurs avec espace insécable | 942 |
| Textes contenant des entités XML (`&amp;`) | 1 173 |
| `votant` objet au lieu d'une liste | 41 880 cas |
| Blocs de groupe à `organeRef = PO0` | 146 blocs, 14 scrutins, 1 916 votants |
| Votants / orateurs absents du référentiel CSV | 79 / 170 personnes distinctes |
| Députés du CSV sans aucune prise de parole (hors présidence) | 10 |

> **[À COMPLÉTER]** Le fichier `scripts/sql/profilage.sql` prévu par l'arborescence n'existe pas encore : les chiffres ci-dessus proviennent du prototype bronze et des recettes. Regrouper ces requêtes dans `profilage.sql` et joindre son résultat en annexe.

---

## 2. Défauts constatés et règles de traitement

La fiche demande au moins 15 types de défauts, répartis sur au moins deux sources et couvrant quatre catégories (format, valeur, doublon, référence). Nous en traitons **15** sur les trois sources, plus 8 découverts pendant la construction. Le tableau ci-dessous donne le défaut, sa mesure et la règle appliquée en silver. Chaque règle est un ou plusieurs transformers de `fme/02_silver.fmw`.

| # | Catégorie | Défaut | Source | Mesure | Règle de traitement (silver) |
|---|---|---|---|---|---|
| 1 | Format | Fichier encodé en Latin-1 | CSV | tout le fichier | Encodage déclaré dans le reader (« Émeline », « Réunion » corrects) |
| 2 | Format | Dates brutes `yyyyMMddHHmmssSSS` | XML | 665 séances | `DateTimeConverter` → ISO 8601, heure de Paris |
| 3 | Format | Nombres stockés en texte, ou entiers typés à tort (DIF-31) | XML, JSON | 3 colonnes bronze | Conversion de type explicite |
| 4 | Format | `votant` objet au lieu d'une liste | JSON | 41 880 | Aiguillage `TF_FORMAT_VOTANT` dès le bronze, sinon FME fabrique de faux votants (DIF-20) |
| 5 | Format | Balises mêlées au texte (`<italique>`, `<br/>`) et entités XML | XML | 1 173 textes avec entités | Retrait des balises, `TextDecoder`, avant le comptage des mots (DIF-18) |
| 6 | Format | Session écrite de deux façons (« 2024-2025 » / « 2024 -2025 ») | XML | — | Normalisation par `StringReplacer` |
| 7 | Format | Espace insécable dans la civilité (« M. X ») | XML | 942 noms | Remplacée par une espace avant l'extraction du genre (DIF-13) |
| 8 | Référence | Identifiant sans `PA` (CSV, `orateur/id`) ou avec (ailleurs) | CSV, XML | 574 + 330 397 | Préfixe `PA` ajouté |
| 9 | Référence | Votants et orateurs absents du CSV (anciens députés, ministres) | JSON, XML | 87 684 votes, 46 179 interventions | Membre inconnu en gold, trace dans `REJET` |
| 10 | Référence | `id_acteur = PA0` fictif ; `orateur/id` à 0 ou négatif | XML | 603 ; 2 393 / 318 | `PA0` et 0 traités comme vides, repli sur l'autre identifiant, sinon inconnu (DIF-14, DIF-29) |
| 11 | Référence | `organeRef = PO0` pour tous les groupes d'un scrutin | JSON | 146 blocs, 1 916 votants | Jointure sur les blocs uniques, alignement non calculé (DIF-26) |
| 12 | Référence | 45 scrutins rattachés à une séance absente des débats | JSON, XML | 45 | Date du scrutin conservée, séance inconnue, trace dans `REJET` |
| 13 | Valeur | Prises de parole collectives sans identifiant (« Plusieurs députés ») | XML | 2 678 | Membre inconnu |
| 14 | Valeur | Orateurs désignés par leur fonction ; `roledebat` absent pour la présidence | XML | 113 766 interventions de présidence | Présidence détectée par le rôle **ou** le nom, puis exclue des faits (DIF-07) |
| 15 | Valeur | `positionMajoritaire` = « pour » partout dans les motions de censure | JSON | 23 scrutins `MOC` | « A voté comme son groupe » non calculé (DIF-04) |
| 16 | Valeur | Deux civilités pour un même député (erreur de saisie) | XML | 4 députés (1 à 5 occurrences contre plus de 100) | Civilité majoritaire : `Aggregator` + `Sorter` + `DuplicateFilter` (DIF-32) |
| 17 | Valeur | Députés jamais orateurs : genre inconnaissable | CSV, XML | 10 députés | Genre « non déterminé » |
| 18 | Valeur | 4 balises `<orateur>` hors de tout paragraphe | XML | 4 | Écartées et tracées (`ORATEUR_HORS_PARAGRAPHE`) |
| 19 | Doublon | Interventions coupées en plusieurs paragraphes quand elles sont interrompues (texte finissant par « … ») | XML | 9 563 morceaux recollés | Fusion des morceaux d'une même intervention : lecture de la feature précédente (DIF-05, DIF-28) |
| 20 | Doublon | `ordre_absolu_seance` non unique | XML | 14 paires | Tri sur l'ordre **puis** `id_syceron` (DIF-15) |
| 21 | Doublon | Plusieurs orateurs dans un même paragraphe | XML | 1 040 | Une ligne par orateur (`B_ORATEUR`) ; une interruption par orateur interrompant (D32) |
| 22 | Référence | Un même groupe identifié par libellé (CSV) et par plusieurs `PO…` (JSON) | CSV, JSON | — | Constaté ; contourné par le groupe actuel du CSV (D19) |
| 23 | Valeur | Intitulés de points incohérents (casse, « (suite) ») | XML | — | Constaté, hors périmètre (pas de dimension « type de débat ») |

**Table des rejets.** La base silver contient une table `REJET` de 136 302 lignes. Chaque ligne conserve la table cible, la clé d'origine, la règle, le motif, l'action et le fichier source.

| Règle | Lignes | Action |
|---|---|---|
| `VOTANT_HORS_CSV` | 87 684 | gardé en membre inconnu |
| `ORATEUR_HORS_CSV` | 46 179 | gardé en membre inconnu |
| `ORATEUR_SANS_IDENTIFIANT` | 2 390 | gardé en membre inconnu |
| `SEANCE_ABSENTE_DES_DEBATS` | 45 | gardé, séance inconnue |
| `ORATEUR_HORS_PARAGRAPHE` | 4 | écarté |

Ces lignes ne sont pas supprimées. Elles restent dans les faits sous le membre inconnu, pour que **les totaux restent exacts**. Le rejet sert de trace, il ne retire pas la ligne.

En bronze, une base dédiée `bronze_rejets.sqlite` reçoit **tous** les ports de rejet de FME (D30). Au dernier chargement, elle compte 0 erreur.

> **[À COMPLÉTER]** La fiche demande que la table de rejets conserve « la ligne d'origine, le motif et l'exécution ». La ligne d'origine est retrouvable par `cle_source` et `source_fichier`, mais il n'y a pas d'identifiant d'exécution. Ajouter une colonne `id_execution`, ou le justifier comme limite.

**Un choix de traitement à justifier : les blocs vides du JSON.** Au premier chargement complet, 324 742 blocs de position vides (« personne n'a voté contre dans ce groupe ») produisaient autant de rejets et 649 484 avertissements (DIF-25). Ce n'est pas un défaut : c'est une absence normale. Nous les écartons donc dès le bronze (D33). Nous prouvons qu'aucun vote n'est perdu par **rapprochement** avec les décomptes officiels de chaque groupe : 632 714 pour, 719 743 contre, 88 311 abstentions et 25 654 non-votants, avec une égalité exacte (§5).

---

## 3. Modèle dimensionnel

### 3.1 Base relationnelle (silver)

`data/silver/silver.sqlite` contient 6 tables métier et 6 clés étrangères (D21), plus la table `REJET`. Le DDL est dans `scripts/sql/ddl_source.sql`.

```
GROUPE (12) ◀── DEPUTE (574) ◀──┬── INTERVENTION (319 285) ──▶ SEANCE (665)
                                └── VOTE (1 468 338) ──▶ SCRUTIN (9 969) ──▶ SEANCE
```

Région, département et circonscription sont des colonnes de `DEPUTE`. Les interruptions sont les lignes d'`INTERVENTION` marquées `est_interruption = 1`. Le silver calcule aussi :

- `est_presidence` ;
- `a_vote` ;
- `vote_comme_groupe`, en comparant la position du votant à la position majoritaire **à l'intérieur de son bloc de groupe** (D19).

### 3.2 Entrepôt (gold) : schéma en étoile

`data/gold/gold.sqlite` contient 3 dimensions et 3 faits. Le DDL est dans `scripts/sql/ddl_gold.sql`.

| Fait | Grain (une ligne =) | Mesures | Dimensions | Lignes |
|---|---|---|---|---|
| `F_INTERVENTION` | une prise de parole d'un député dans une séance, hors présidence | `nb_interventions` (= 1), `nb_mots` | DATE_HEURE, DEPUTE, GROUPE | 127 091 |
| `F_INTERRUPTION` | une interruption par un orateur, pendant la parole d'un autre | `nb_interruptions` (= 1), `nb_mots` | DATE_HEURE, DEPUTE **interrompant**, DEPUTE **interrompu**, GROUPE (de l'interrompant) | 78 428 |
| `F_VOTE` | un député sur un scrutin | `a_vote` (0/1), `a_vote_comme_groupe` (0/1/NULL) ; `type_scrutin` en dimension dégénérée | DATE_HEURE, DEPUTE, GROUPE | 1 468 338 |

| Dimension | Contenu | Lignes |
|---|---|---|
| `D_DATE_HEURE` | date, heure, **créneau** (matin < 14 h, après-midi 14 h–21 h, soir ≥ 21 h), jour de la semaine, mois, session | 668 |
| `D_DEPUTE` | clé de substitution, **genre** (F, M, non déterminé), groupe actuel, circonscription, **département → région** ; **ni nom ni prénom** | 575 |
| `D_GROUPE` | les 12 groupes (abrégé, libellé complet) | 13 |

Chaque dimension contient un **membre inconnu**, de clé 0 : c'est la ligne supplémentaire dans les comptages ci-dessus. Les trois faits partagent les dimensions DATE_HEURE, DEPUTE et GROUPE. Les volumes respectent les seuils de la fiche : chaque fait dépasse 5 000 lignes, et `F_VOTE` dépasse 100 000.

### 3.3 Choix justifiés

- **Grain.**
  - `F_INTERVENTION` compte des prises de parole **reconstituées** : les morceaux d'une intervention coupée par une interruption sont recollés (défaut 19). Sinon, les députés souvent interrompus seraient surcomptés, ce qui biaiserait directement la question 2.
  - `F_VOTE` reste au grain des votes **listés** (D35). Générer les absents (produit député × scrutin, environ 5,7 millions de lignes) aurait créé des lignes artificielles. La participation se calcule donc au tableau de bord, en rapportant les votes au nombre de députés × scrutins.
- **Additivité** (D22).
  - Seules des mesures additives sont stockées. Les nombres et les mots s'additionnent sur toutes les dimensions.
  - `a_vote` et `a_vote_comme_groupe` s'additionnent en nombre de votes. Leur moyenne donne un taux, qui n'est **pas** additif : on ne somme pas des taux de groupes.
  - `a_vote_comme_groupe` est NULL quand la comparaison n'a pas de sens : non-votants, motions de censure, blocs `PO0` (D36). La moyenne SQL l'ignore alors automatiquement.
  - Les parts de parole, taux de participation et indices sont calculés au tableau de bord, jamais stockés.
- **Pas de dimension SÉANCE** (D16). Une séance relève du temps : son heure d'ouverture donne le créneau dans `D_DATE_HEURE`. Ce choix fait suite à un conseil reçu pendant le cours.
- **`D_DEPUTE` dénormalisée.** Le genre, le groupe et la hiérarchie département → région y sont portés directement, pour filtrer les trois faits sans jointure supplémentaire. `D_GROUPE` est redondante avec `D_DEPUTE`, mais nous la gardons comme dimension partagée : elle filtre les trois faits de façon homogène.
- **Groupe actuel partout** (D19). Le JSON identifie un même groupe par plusieurs `PO…`, et le CSV par son libellé. Rattacher chaque vote au groupe de l'époque exigerait un historique des appartenances. Nous utilisons le groupe actuel du CSV, et c'est une limite assumée (§7).

### 3.4 Difficultés de modélisation traitées

1. **Rôle multiple.** `D_DEPUTE` joue deux rôles dans `F_INTERRUPTION`, interrompant et interrompu.
   - La source ne dit pas qui est interrompu (DIF-09). Règle retenue : l'interrompu est l'orateur du dernier paragraphe `PAROLE` qui précède, dans la même séance (tri sur l'ordre puis `id_syceron`).
   - Dans FME, un seul attribut `locuteur`, recopié de la feature précédente (`feature[-1]`), propage l'orateur à travers une suite d'interruptions. Nous avons vérifié la règle contre un recalcul SQL indépendant : 78 428 interruptions sur 78 428 concordent (DIF-33).
   - Une interruption lancée à plusieurs (« M. X et M. Y ») compte une fois par orateur (D32).
2. **Membre inconnu.** Il couvre les orateurs collectifs, les anciens députés et les ministres absents du CSV, les personnes extérieures, les scrutins sans séance et le genre non déterminé : 30 631 interventions, 22 232 interrompus et 87 684 votes.
3. **Hiérarchie** département → région dans `D_DEPUTE`.
4. **Sources hiérarchiques à aplatir.** Le XML est aplati sur quatre éléments (séance, référence, paragraphe, orateur). Le JSON est découpé sur trois niveaux (scrutin → groupe → votant).
5. **Pseudonymisation.**
   - Le gold ne contient ni nom ni prénom : seulement une clé de substitution, le genre, le groupe et la circonscription. La recette le contrôle (§5).
   - Une ligne par député, avec sa circonscription et son groupe, reste ré-identifiable. C'est pourquoi le tableau de bord ne publie que des **agrégats** (§6).

> **[À COMPLÉTER]** Date de validation du modèle à J2, et retours éventuels de M. Paul.

---

## 4. Architecture du flux FME

### 4.1 Un workspace par couche, plus un orchestrateur

| Workspace | Lit | Écrit | Transformers |
|---|---|---|---|
| `01_bronze.fmw` | les 3 sources, dans les zip | `bronze.sqlite` (8 tables) + `bronze_rejets.sqlite` | 19 |
| `02_silver.fmw` | `bronze.sqlite` | `silver.sqlite` (6 tables + `REJET`) | 31 |
| `03_gold.fmw` | `silver.sqlite` | `gold.sqlite` (3 dimensions, 3 faits) | 43 |
| `00_pipeline.fmw` | — | `execution.sqlite` (journal) | 22 |

Nous avons séparé les couches (D27) pour trois raisons :

- les lectures bronze sont longues (665 XML, 9 969 JSON) et n'ont pas à être relancées à chaque essai sur le silver ou le gold ;
- git ne fusionne pas les `.fmw` : un fichier par couche permet à deux personnes de travailler en parallèle ;
- chaque couche se relance seule.

Tous les chemins sont des **paramètres publiés**, relatifs au dossier du workspace (`$(FME_MF_DIR)..\data\…`) : le projet tourne sur nos deux postes, dont les chemins absolus diffèrent.

> **[À COMPLÉTER]** Une capture de chaque workspace (canevas rangé), à placer ici.

### 4.2 Bronze : copie fidèle

- **Lecture.** Le bronze lit, aplatit et renomme les sources (snake_case), puis ajoute deux métadonnées d'ingestion, `source_fichier` et `date_chargement`. Il ne fait aucune correction et aucune jointure. Il produit une table par élément lu : `B_DEPUTE`, `B_SEANCE`, `B_SEANCE_REF`, `B_PARAGRAPHE`, `B_ORATEUR`, `B_SCRUTIN`, `B_SCRUTIN_GROUPE`, `B_VOTANT`.
- **Mise au point.** Trois points ont demandé du travail :
  - **XML** : le texte d'un élément qui mêle texte et balises disparaît à l'aplatissement. Il est récupéré dans le fragment XML brut (DIF-18).
  - **JSON** : un `votant` objet parcouru comme une liste produit de faux votants. L'objet et la liste sont donc aiguillés séparément (DIF-20).
  - **Schéma exposé** : l'aplatissement exposait 308 attributs. Nous l'avons réduit aux seuls attributs utiles, pour garder un canevas lisible et un schéma de sortie stable (DIF-19).

> **[À COMPLÉTER]** La fiche demande un **contrôle de conformité de structure à l'entrée** (colonnes et éléments attendus, types plausibles ; fichier non conforme refusé et journalisé) et un **identifiant d'exécution** dans les métadonnées d'ingestion. Aujourd'hui, seuls les rejets JSON sont journalisés, et la conformité est vérifiée après coup par la recette. À ajouter (par exemple un `AttributeValidator` par source, relié à `REJET_BRONZE`), ou à présenter comme limite.

### 4.3 Silver : qualité

Chaque défaut du §2 est traité par des transformers :

- `DateTimeConverter` pour les dates ;
- `StringReplacer` et `TextDecoder` pour le texte ;
- `FeatureMerger` pour les jointures vers les référentiels, avec trace des orphelins dans `REJET` ;
- `Sorter` et `AttributeManager` (lecture de la feature précédente) pour recoller les interventions coupées ;
- `Aggregator`, `Sorter` et `DuplicateFilter` pour la civilité majoritaire.

Le writer crée les 6 tables avec leurs clés étrangères à partir du DDL (DIF-27).

### 4.4 Gold : étoile

- **Dimensions.** Les clés de substitution sont produites par `Counter`. Le membre inconnu est injecté par un `Creator`.
- **Faits.** Les jointures vers les dimensions passent par des `FeatureJoiner`, et la règle « interrompu » par le tri des interventions.
- **Clés.** Une clé absente est remplacée par la clé de repli `aucun`, qui ne correspond à rien : la ligne passe sans correspondance et prend la clé 0. Ce n'est pas un détail : FME **rejette** une clé de jointure nulle au lieu de la laisser passer (DIF-38).
- **Pseudonymisation.** Les `AttributeManager` de fin de branche suppriment explicitement les clés naturelles et les noms avant le writer.
- **Reconstruction.** Le gold a été reconstruit le 14/12 sur le silver réellement livré (D39). La première version, conçue sur un contrat supposé, ne s'exécutait pas (DIF-38).

### 4.5 Orchestrateur et journal d'exécution

`00_pipeline.fmw` enchaîne les couches (D35) :

```
DEMARRAGE ─▶ WR_BRONZE ─▶ RECETTE_BRONZE ─▶ TEST_BRONZE ─▶ LOG_BRONZE (ok) ─┬▶ ECRIRE_EXECUTION
                │ échec                         │ KO                         └▶ WR_SILVER ─▶ … ─▶ WR_GOLD ─▶ …
                ▼                               ▼
        KO_BRONZE_ECHEC (ko)           KO_BRONZE_RECETTE (ko)  ─▶ ECRIRE_EXECUTION

ECRIRE_EXECUTION ─▶ TEST_KO (une ligne ko ?) ─▶ STOP_PIPELINE (Terminator)
```

1. Chaque `WorkspaceRunner` attend la fin de sa couche.
2. Un `SQLExecutor` exécute alors la recette de la couche (§5), résumée en une ligne : nombre de contrôles, nombre d'échecs, contrôles en échec.
3. Un `Tester` exige 0 échec.
4. Chaque couche écrit une ligne dans la table `EXECUTION` de `data/execution.sqlite` : `ok` si elle et sa recette réussissent, `ko` sinon, avec le motif. Après un échec, les couches suivantes ne sont pas lancées.
5. Le journal est écrit par un `FeatureWriter`, qui valide ses écritures avant de ressortir les lignes. Un seul `Terminator`, placé après lui, arrête la chaîne en échec dès qu'une ligne est `ko`. Une première version arrêtait la chaîne au milieu, avant la validation de l'écriture : les échecs n'apparaissaient que dans le log FME, et les lignes `ok` déjà envoyées étaient perdues (DIF-40). Nous avons vérifié la correction en provoquant trois échecs volontaires : la ligne `ko` est écrite, les lignes `ok` qui la précèdent sont conservées, et FME rend un code d'échec.

Pourquoi une recette dans l'orchestrateur ? Le port « succès » d'un `WorkspaceRunner` signifie seulement que FME n'a pas planté. Or les défauts rencontrés pendant le projet étaient **silencieux** : par exemple, un jointeur JSON rejetait 100 % des scrutins sans erreur visible (DIF-23). Seuls des contrôles sur les données les détectent.

**Dernière exécution complète, le 17/12/2026 : 33 min 34 s** (bronze 16 min 41 s, silver 12 min 53 s, gold 3 min 39 s), 0 avertissement dans les trois couches. La même chaîne avait pris 69 minutes le 14/12 : la durée dépend surtout de la charge du poste.

Le lancement précédent, le matin du 17/12, avait échoué : il ne restait que 3,1 Go dans le dossier temporaire où FME décompresse les zip, et 8 485 fichiers de scrutins sur 9 969 n'ont pas pu être lus (DIF-41). C'est le premier échec réel de la chaîne, et le journal a fonctionné comme prévu : une ligne `bronze ko`, puis l'arrêt avant le silver. Après avoir libéré de la place sur le disque, nous avons relancé la chaîne, qui a réussi. Prérequis : prévoir quelques Go libres dans le dossier temporaire.

| etape | statut | horodatage | nb_controles | message |
|---|---|---|---|---|
| bronze | ko | 2026-12-17T10:16:59 | — | 01_bronze.fmw a échoué : voir fme/01_bronze.log |
| bronze | ok | 2026-12-17T11:18:32 | 14 | recette bronze : 14 contrôles sur 14 réussis |
| silver | ok | 2026-12-17T11:31:34 | 22 | recette silver : 22 contrôles sur 22 réussis |
| gold | ok | 2026-12-17T11:35:17 | 25 | recette gold : 25 contrôles sur 25 réussis |

> **[À COMPLÉTER]** La fiche demande une journalisation **par couche et par table** : lignes lues, écrites et rejetées, heure de début et de fin. La table `EXECUTION` donne une ligne par couche et le résultat de la recette, mais pas les comptages par table. Piste peu coûteuse : enrichir la requête de recette pour qu'elle renvoie une ligne par table (lignes écrites, rejets) et ajouter l'heure de début.

### 4.6 Idempotence

Chaque table est supprimée puis recréée à chaque exécution (*Drop and Create*). Il n'y a ni upsert ni chargement incrémental. Les sources sont des instantanés complets (le CSV donne l'état du jour, les zip toute la législature), et un rechargement complet ne coûte que quelques minutes par couche.

Preuve obtenue à deux reprises, en comparant les tables ligne à ligne dans les deux sens (`EXCEPT`) :

- le gold produit par la chaîne complète du 14/12 après-midi est **identique sur les 6 tables** à celui produit le matin même par une exécution séparée ;
- le gold produit le 17/12 est identique à celui du 14/12, qui est la version déposée dans le dépôt.

Dans les deux cas, le bronze et le silver avaient été entièrement régénérés à partir des sources entre les deux exécutions.

> **[À COMPLÉTER]** Démontrer l'idempotence du bronze et du silver de la même façon : `scripts/sql/recette_idempotence.sql` existe ; le workspace générique `90_verification_idempotence.fmw` (D29, `ChangeDetector`) reste à construire.

---

## 5. Résultats de la recette

Trois scripts SQL, un par couche, renvoient chacun une ligne par contrôle (`controle`, `obtenu`, `attendu`, `ok`). L'orchestrateur les exécute après chaque couche. Ils se relancent aussi à la main.

| Couche | Script | Contrôles | Résultat |
|---|---|---|---|
| Bronze | `scripts/sql/recette_bronze.sql` | 14 | **14 / 14** |
| Silver | `scripts/sql/recette_silver.sql` | 22 | **22 / 22** |
| Gold | `scripts/sql/recette_gold.sql` | 25 | **25 / 25** |

**Bronze.** Les comptages des 8 tables sont égaux aux comptages de référence :

- 574 députés, 665 séances, 363 589 paragraphes, 330 397 orateurs ;
- 9 969 scrutins, 119 628 blocs de groupe, 1 468 338 votants.

Les autres contrôles :

- 41 880 votants au format objet ;
- 0 rejet de niveau « erreur » ;
- rapprochement exact des votants listés avec les décomptes officiels, pour les quatre positions.

**Silver.**

- Comptages conservés : chaque vote du bronze se retrouve dans `VOTE`.
- 0 clé étrangère orpheline sur les 6 relations.
- Identifiants tous préfixés `PA`, dates en ISO 8601, session normalisée.
- 10 députés de genre non déterminé.
- Alignement vide pour les motions de censure et les blocs `PO0`.
- 87 684 votes hors CSV et 45 scrutins sans séance tracés dans `REJET`.

**Gold.**

- Chaque table est rapprochée du silver :
  - dimensions = référentiel + membre inconnu ;
  - `F_INTERVENTION` = prises de parole hors présidence (127 091) ;
  - `F_INTERRUPTION` = interruptions hors présidence (78 428) ;
  - `F_VOTE` = votes (1 468 338).
- Sommes conservées : 16 239 540 mots d'intervention, 404 662 mots d'interruption, 1 442 663 votes exprimés, 1 339 371 votes alignés.
- 0 orphelin entre faits et dimensions, 0 clé nulle, clés primaires uniques.
- Créneau cohérent avec l'heure, jour de la semaine exact.
- Aucune motion de censure « alignée », mesures unitaires égales à 1.
- **Aucune colonne de nom ou de prénom.**

**Vérification indépendante de la règle « interrompu ».** Nous avons recalculé la règle en SQL, sans FME : 78 428 interruptions sur 78 428 identiques.

> **[À COMPLÉTER]** Tableau complet des 61 contrôles en annexe (sortie des trois scripts).

---

## 6. Tableau de bord et lecture métier

### 6.1 Outil, accès et confidentialité

- **Outil.** Le tableau de bord est une application Streamlit (`dashboard/app.py`), déployée sur Streamlit Community Cloud (D34).
- **Données lues.** L'application ne lit pas directement `gold.sqlite`. Elle lit des **agrégats** calculés à partir du gold par `dashboard/build_agregats.py` : fait × mois × créneau × genre × groupe × région.
  - Les données restent bien issues du gold.
  - Aucune ligne par député n'est publiée.
  - Toute case de moins de 5 députés est masquée, pour qu'on ne puisse pas reconnaître, par exemple, la seule députée d'un groupe dans une région.
- **Mode d'emploi.** Ouvrir l'application en ligne, <https://place-des-femmes-an-17-legislature.streamlit.app>, ou la lancer en local avec `py -m streamlit run dashboard/app.py`. L'application se met en veille après 12 h sans visite : le premier affichage peut prendre une minute.

> **[À COMPLÉTER]** Captures d'écran des pages (accueil, parole, interruptions, votes, méthode).

**Lecture.** L'indicateur central est l'**indice de représentation** : part des femmes dans l'activité ÷ part des femmes parmi les députés. Un indice de 1 signifie que les députées pèsent exactement leur nombre. Chaque indice est accompagné d'un **intervalle de confiance à 95 %** obtenu par bootstrap sur les députés (1 000 rééchantillonnages). On rééchantillonne les députés et non les interventions, parce que les interventions d'un même député ne sont pas indépendantes. Les indices sont aussi calculés **à groupe égal**, car un écart global peut ne refléter que la composition des groupes.

**Visuels.** L'application compte quatre pages d'analyse et deux filtres, genre et région :

- un indicateur et un graphique pour chaque fait ;
- le **profil horaire** de la parole par genre, qui est le visuel métier propre au sujet ;
- la **série mensuelle**.

### 6.2 Réponses aux trois questions

Les députées occupent **38 %** des sièges des députés dont le genre est connu (213 femmes, 351 hommes).

| Question | Indicateur | Indice | IC 95 % | Lecture |
|---|---|---|---|---|
| 1. Parole | interventions | **0,85** | 0,73 – 0,97 | Les députées font 32 % des interventions pour 38 % des sièges : elles parlent **15 % de moins** que leur nombre. |
| 1. Parole | mots | 0,94 | 0,82 – 1,04 | En mots (35 %), l'écart n'est pas significatif : elles interviennent moins souvent, mais plus longuement. |
| 2. Interruptions | interruptions subies, rapportées à leur part des interventions | **0,91** | 0,85 – 0,96 | Rapportées à leur temps de parole, les députées sont **moins** interrompues que les députés. |
| 3. Votes | participation aux scrutins solennels | 0,98 | 0,96 – 1,00 | Participation presque égale, légèrement inférieure. |
| 3. Votes | participation, tous scrutins | 1,05 | 0,99 – 1,11 | Pas d'écart significatif. |
| 3. Votes | alignement sur le groupe | 1,00 | 0,99 – 1,01 | Discipline de vote identique. |

**Profil horaire** (question 1). L'indice des interventions vaut :

| Créneau | Indice | IC 95 % | Significatif ? |
|---|---|---|---|
| matin | 0,88 | 0,74 – 1,01 | non |
| après-midi | 0,84 | 0,72 – 0,95 | oui |
| soir | 0,86 | 0,72 – 1,00 | à la limite |

La sous-représentation est donc la plus nette l'après-midi. C'est le créneau des questions au gouvernement et des débats les plus exposés, qui concentre aussi plus de la moitié des interventions (69 219 sur 127 091).

**À groupe égal.** L'écart global cache de fortes différences entre groupes :

- l'indice des interventions est significativement inférieur à 1 dans des groupes comme le RN (0,63) et EPR (0,74) ;
- il est supérieur à 1 dans le groupe écologiste (1,23).

La question de la représentation se pose donc **à l'intérieur des groupes**, qui choisissent leurs orateurs, autant qu'entre femmes et hommes en général.

**Conclusion métier.** Le constat de l'Arcom se retrouve en partie à l'Assemblée. Les députées y sont moins entendues que leur nombre (indice 0,85 en interventions). En revanche, elles ne sont ni plus interrompues, ni moins disciplinées, ni moins présentes aux votes. L'écart porte sur l'**accès à la parole**, pas sur le travail de vote. Ces résultats sont **descriptifs et non causaux**.

### 6.3 Série mensuelle : effet calendaire

Le nombre de prises de parole par mois suit fidèlement le calendrier parlementaire :

- **aucune séance en août**, ni en septembre 2024 : c'est l'intersession d'été ;
- des **pics en octobre-novembre** (10 584 interventions en novembre 2025, 10 663 en octobre 2026), au moment de l'examen du budget ;
- des creux ponctuels, qui coïncident avec des événements politiques : décembre 2024 (1 443, censure du gouvernement le 4 décembre) ; mars 2026 (1 829, période des élections municipales).

> **[À COMPLÉTER]** Vérifier l'interprétation des creux de décembre 2024 et de mars 2026, et préciser si la part des femmes varie au fil des mois (graphique de la page Parole).

---

## 7. Limites et améliorations possibles

**Limites liées aux données**

- **Genre déduit de la civilité.** Il est fiable pour les orateurs (4 erreurs isolées corrigées), mais inconnu pour les 10 députés qui n'ont jamais parlé. Une source d'état civil (Datan, par exemple) aurait été une 4e source, ce que le cadre du sujet figé excluait (D18).
- **Groupe actuel** (D19). Un député qui a changé de groupe est compté dans son groupe au 18/11/2026 pour toute la législature.
- **Heure de séance et non heure d'intervention.** Le créneau est celui de l'ouverture de la séance : une séance ouverte à 15 h qui se prolonge le soir reste « après-midi ».
- **Participation.** Les absents ne sont pas listés. Les députés arrivés en cours de législature sont comptés sur toute la période (D35).
- **Abstentions.** Le silver compte une abstention comme un vote comparable à la position du groupe, alors que D36 prévoyait de l'exclure de l'alignement.

> **[À COMPLÉTER]** Trancher l'abstention : garder le choix du silver, ou exclure les abstentions de l'alignement.

- **Axes écartés** : l'âge, la profession, le type de débat et le bloc politique (D18, D20). Ils sont cités comme pistes.

**Limites liées à la chaîne**

- **Rechargement complet.** Il n'y a pas d'historique des chargements précédents. Une piste : un chargement incrémental qui ne lirait que les nouveaux comptes rendus et scrutins (repérés par leur nom de fichier), avec un historique daté des référentiels.
- **Conformité à l'entrée et journalisation par table** : à compléter (§4.2, §4.5).
- **Durée.** La chaîne complète prend de 34 à 69 minutes selon la charge du poste, dont 30 minutes sur 34 pour le bronze et le silver au dernier lancement. L'essentiel vient de la lecture des 665 XML et des 9 969 JSON, et de la reconstitution des interventions.
- **Espace disque.** La lecture dans les zip demande quelques Go libres dans le dossier temporaire de FME. Sans cette place, le bronze échoue ; l'échec est alors journalisé et la chaîne s'arrête (DIF-41).

**Difficultés rencontrées et enseignements.** Le journal en recense 41. Les plus coûteuses tenaient à FME lui-même :

- **Pertes silencieuses à l'aplatissement.** Le texte mêlé de balises et les `votant` objet disparaissaient ou se dédoublaient sans erreur (DIF-18, DIF-20).
- **Workbench qui réécrit le workspace.** À l'enregistrement, Workbench :
  - ajoutait des centaines de colonnes au writer automatique (DIF-19) ;
  - réécrivait en clair une requête JSON, ce qui a vidé une branche (DIF-23) ;
  - vidait les clés de jointure (DIF-30).
- **Comportements FME non documentés** :
  - un `FeatureJoiner` rejette une clé nulle au lieu de la laisser passer (DIF-38) ;
  - un `;` dans une chaîne SQL est pris pour un séparateur de requêtes (DIF-39).

Deux enseignements en découlent :

1. **Ne jamais croire un « succès » FME sans contrôler les données.** D'où une recette par couche, exécutée par l'orchestrateur.
2. **Tracer tout ce qui est écarté**, plutôt que de le filtrer en silence. D'où les bases de rejets et le rapprochement avec les décomptes officiels.

---

## Annexes (dans le dépôt)

- `journal_decisions.md` : décisions D01 à D40 (contexte, options, justification).
- `DIFFICULTES.md` : difficultés DIF-01 à DIF-41.
- `scripts/sql/` : DDL silver et gold, recettes des trois couches.
- `fme/guide_fme.md` : description des workspaces, transformer par transformer.
- `dashboard/specification.md` : définitions et formules du tableau de bord.

---

### Récapitulatif des points [À COMPLÉTER]

1. `scripts/sql/profilage.sql` et son résultat (§1.3).
2. Identifiant d'exécution dans les tables de rejets et les métadonnées d'ingestion (§2, §4.2).
3. Contrôle de conformité de structure à l'entrée du bronze (§4.2).
4. Journalisation par table : lignes lues, écrites, rejetées, début et fin (§4.5).
5. Idempotence du bronze et du silver (§4.6).
6. Captures des workspaces FME et du tableau de bord (§4.1, §6.1).
7. Date de validation du modèle à J2 (§3).
8. Abstentions : décision à prendre (§7).
9. Tableau complet des 61 contrôles de recette (§5).
10. Vérification de l'interprétation des creux de la série mensuelle (§6.3).
