# Explications : objectif, couches, entrées et sorties

> Document de compréhension pour le binôme, réutilisable dans le rapport.
> Détail technique transformer par transformer : `fme/guide_fme.md`. Décisions : `journal_decisions.md`. Difficultés : `DIFFICULTES.md`.

## 1. Objectif

**Question de fond** : une fois élues, les députées pèsent-elles autant que les députés dans le travail parlementaire de la 17e législature ? On transpose à l'hémicycle le constat de l'Arcom sur les médias, où les femmes sont plus présentes qu'entendues.

**Trois questions métier**, une par fait de l'entrepôt :
1. **Parole** : les députées prennent-elles la parole en proportion de leur nombre, selon l'heure de la séance ?
2. **Interruptions** : sont-elles plus souvent interrompues, et par qui ?
3. **Votes** : participent-elles autant aux votes, et suivent-elles autant la position de leur groupe ?

**Objectif technique** (fiche du cours) : construire avec **FME** une chaîne en **médaillon** (bronze → silver → gold) qui part de trois fichiers ouverts de l'Assemblée nationale et aboutit à un **entrepôt en étoile SQLite** interrogé par un tableau de bord. Chaque couche a un rôle distinct :

| Couche | Rôle en une phrase |
|---|---|
| **Bronze** | Copier fidèlement les sources dans une base, sans rien corriger, pour ne plus relire les fichiers bruts. |
| **Silver** | Nettoyer, typer, relier et tracer les rejets : une base relationnelle propre et cohérente. |
| **Gold** | Mettre en forme pour l'analyse : dimensions et faits d'un schéma en étoile. |

## 2. Vue d'ensemble

```
data/raw/                     fme/01_bronze.fmw        fme/02_silver.fmw         fme/03_gold.fmw
 liste_deputes_excel.csv ─┐
 debats_syseron.xml.zip  ─┼──▶ data/bronze/      ───▶ data/silver/       ───▶ data/gold/        ───▶ tableau de bord
 Scrutins.json.zip       ─┘    bronze.sqlite           silver.sqlite            gold.sqlite
                               (8 tables B_*)          (6 tables + REJET)       (3 dimensions D_*, 3 faits F_*)
                                                              fme/00_pipeline.fmw enchaîne les trois
```

## 3. Bronze (`fme/01_bronze.fmw`) : copie fidèle

**Entrées** : les trois fichiers de `data/raw/`, lus **directement dans les zip** (D07).

| Source | Lu comme | Volume |
|---|---|---|
| `liste_deputes_excel.csv` | CSV `;`, encodage Latin-1 | 574 députés |
| `debats_syseron.xml.zip\xml\compteRendu\*.xml` | XML : 4 éléments lus (`metadonnees`, `seanceRef`, `paragraphe`, `orateur`) | 665 comptes rendus |
| `Scrutins.json.zip\json\*.json` | JSON, découpé en scrutin → groupes → votants | 9 969 scrutins |

**Traitements** : uniquement **lire, aplatir, renommer** (snake_case) et ajouter deux colonnes d'ingestion, `source_fichier` (fichier lu) et `date_chargement`. **Aucune correction ni jointure.** Les défauts sont gardés tels quels (dates brutes, identifiants sans `PA`, balises et entités `&amp;` dans le texte…) pour être mesurés puis traités en silver. Seule exception : le cas « `votant` objet ou liste » doit être aiguillé dès la lecture, sinon on fabrique de faux votants (DIF-20). Le format d'origine est conservé dans `votant_format`.

**Sorties** : `data/bronze/bronze.sqlite`, **8 tables**, une par élément lu, toutes les valeurs en texte.

| Table | Lignes | Contenu |
|---|---|---|
| `B_DEPUTE` | 574 | référentiel des députés en exercice |
| `B_SEANCE` | 665 | métadonnées de séance (date brute, numéro, session) |
| `B_SEANCE_REF` | 665 | identifiant de séance `seanceRef`, la clé vers les scrutins |
| `B_PARAGRAPHE` | 363 589 | paragraphes des débats (code, acteur, texte avec balises) |
| `B_ORATEUR` | 330 397 | orateurs (nom avec civilité, id), rattachés à leur paragraphe |
| `B_SCRUTIN` | 9 969 | scrutins (date, type, sort, décomptes) |
| `B_SCRUTIN_GROUPE` | 119 628 | position majoritaire et effectif de chaque groupe par scrutin |
| `B_VOTANT` | 1 468 338 | votes nominatifs (position, groupe, cause) |

**Rejets** (D30) : `data/bronze/bronze_rejets.sqlite`, table `REJET_BRONZE`. **Tous** les ports de rejet y sont reliés, donc **aucune perte silencieuse**. Niveau `erreur` : rejet inattendu d'un `JSONFragmenter`, qui doit compter 0 ligne. Niveau `info` : absence attendue, par exemple un bloc de position vide (« pas de vote contre dans ce groupe »). Chaque ligne indique l'étape, le motif, le scrutin, le groupe et la position.

## 4. Silver (`fme/02_silver.fmw`) : données propres et reliées *(à construire)*

**Entrées** : les 8 tables de `bronze.sqlite`.

**Traitements**, en transformers FME (D26) : les règles de qualité de CLAUDE.md §5. Notamment :
- les dates brutes passent en ISO 8601 ;
- le préfixe `PA` est ajouté aux identifiants ;
- les balises et les entités sont retirées du texte ;
- les interventions coupées sont fusionnées ;
- le **genre** est tiré de la civilité (« M. », « Mme ») ;
- les présidents de séance et les orateurs collectifs sont exclus ;
- les lignes rejetées sont tracées dans une table `REJET` (ligne, règle, motif).

**Sorties** : `data/silver/silver.sqlite`, une **base relationnelle de 6 tables et 6 clés étrangères** (D21) : `GROUPE`, `DEPUTE → GROUPE`, `SEANCE`, `INTERVENTION → SEANCE, DEPUTE`, `SCRUTIN → SEANCE`, `VOTE → SCRUTIN, DEPUTE`, plus la table `REJET`.

## 5. Gold (`fme/03_gold.fmw`) : entrepôt en étoile *(à construire)*

**Entrées** : les tables de `silver.sqlite`.

**Traitements** :
- construction des **dimensions** : `D_DATE_HEURE` (créneau, jour, mois, session), `D_DEPUTE` (genre, groupe, département → région, **sans nom**), `D_GROUPE` ;
- clés de substitution et **membre inconnu** ;
- règle « **interrompu** » : l'orateur précédent dans la séance.

**Sorties** : `data/gold/gold.sqlite`, la **seule base versionnée**, lue par le tableau de bord et rendue au professeur.

| Fait | Grain | Mesures |
|---|---|---|
| `F_INTERVENTION` | une prise de parole | nombre (= 1), nombre de mots |
| `F_INTERRUPTION` | une interruption | nombre (= 1), nombre de mots ; député **interrompant** et **interrompu** |
| `F_VOTE` | un député sur un scrutin | a voté (0/1), a voté comme son groupe (0/1) |

Les ratios (part de parole, taux de participation) sont calculés dans le tableau de bord, pas stockés (D22).

## 6. Que se passe-t-il quand on relance avec des fichiers à jour ?

**Rechargement complet, pas d'upsert.** À chaque exécution :
- chaque workspace **relit toutes ses entrées** : les fichiers bruts pour le bronze, la base de la couche précédente pour le silver et le gold ;
- chaque table de sortie est **supprimée puis recréée** (*Table Handling = Drop and Create* dans le writer SQLite) avant d'être remplie.

Concrètement, pour mettre les données à jour, on **remplace les fichiers dans `data/raw/`** par une nouvelle extraction de data.assemblee-nationale.fr, puis on relance `00_pipeline.fmw`, ou les trois couches dans l'ordre. Le bronze reflète alors exactement les nouveaux fichiers, et le silver et le gold sont reconstruits à partir de lui.

**Pourquoi ce choix plutôt qu'un upsert ou un chargement incrémental** :
- **Idempotence** : relancer deux fois donne exactement le même résultat. Il n'y a ni doublon, ni ligne orpheline, ni ligne supprimée à la source mais restée dans la base (par exemple un député qui a quitté l'Assemblée et disparu du CSV).
- **Les sources sont des instantanés complets** : le CSV donne l'état au jour du téléchargement, et les zip contiennent toute la législature. Un upsert n'apporterait rien, puisqu'on reçoit tout à chaque fois.
- **Le volume est modeste** : quelques minutes pour le bronze. Le coût d'un rechargement complet est négligeable.
- **Simplicité** (D17) : un upsert exigerait une clé unique par table (`uid`, (`uid_compte_rendu`, `id_syceron`)…), le mode *Upsert* du writer, la gestion des suppressions et le maintien de la cohérence entre couches. C'est de la complexité sans bénéfice ici.

**Comment vérifier l'idempotence** (recette, `scripts/sql/recette_idempotence.sql`) :
1. exécuter `01_bronze.fmw`, puis copier `bronze.sqlite` en `bronze_run1.sqlite` ;
2. réexécuter `01_bronze.fmw` sans rien changer ;
3. lancer la requête : pour chacune des 8 tables, elle compare le nombre de lignes des deux exécutions et compte les lignes présentes d'un seul côté. **Attendu : mêmes comptages, 0 ligne d'écart.** Seule `date_chargement` est exclue, puisqu'elle change par construction.

Même principe pour le silver et le gold, dès qu'ils existent. **Faut-il le justifier ?** Oui, brièvement : un paragraphe dans le rapport (choix du rechargement complet, raisons ci-dessus) et le **tableau de résultat de cette requête** comme preuve. C'est une propriété attendue d'une chaîne de données rejouable, et la démontrer coûte une exécution de plus.

**Traçabilité** : chaque ligne du bronze porte `source_fichier` (de quel fichier elle vient) et `date_chargement` (quand elle a été chargée). Comme les tables sont recréées, **on ne garde pas l'historique** des chargements précédents. C'est une limite assumée, au même titre que le « groupe actuel » (D19).

**Piste d'amélioration**, à citer dans le rapport et non à construire : un chargement incrémental ne lirait que les nouveaux scrutins et comptes rendus, repérés par leur nom de fichier (`fme_basename`) absent de la base, et les ajouterait en mode *Insert*. Il garderait aussi un historique daté des référentiels.
