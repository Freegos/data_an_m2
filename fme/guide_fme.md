# Guide FME pas à pas

> Un chapitre par workspace (D27). Le plus de traitements possible en transformers (D26).
> **Le prototype n'est qu'une référence** : si FME produit naturellement une forme un peu différente (nom de colonne, liste), on **adapte le contrat** (`scripts/python/bronze.py`) plutôt que de tordre le workspace. Toujours le signaler, puis mettre à jour ce guide.

## Réglages communs à tous les workspaces

- **Chemins relatifs** : dans chaque reader et writer, écrire les chemins sous la forme `$(FME_MF_DIR)..\data\...` (`FME_MF_DIR` = dossier du `.fmw`, c'est-à-dire `fme/`). Le projet tourne alors chez Adrien comme chez Thibault.
- **Writer SQLite** : format *SQLite Non-Spatial*, un writer par base. Pour chaque table : *Table Handling* = `Drop and Create`, tous les attributs en `text` en bronze.
- **Métadonnées d'ingestion** (sur chaque table bronze), dans l'`AttributeManager` de chaque branche :
  - `source_fichier` = **`fme_basename`**, le nom du fichier lu **sans extension** (`liste_deputes_excel`, `CRSANR5L17S2025O1N037`, `VTANR5L17V2657`). Pour l'obtenir : clic sur la feature type du reader → onglet *Format Attributes* → cocher `fme_basename`. Dans l'`AttributeManager`, ajouter la ligne `source_fichier` avec la valeur `@Value(fme_basename)`, ou renommer directement `fme_basename` en `source_fichier`. **Pas `fme_dataset`** : c'est le chemin absolu, qui diffère entre Adrien et Thibault.
  - `date_chargement` = heure locale ISO, sans fuseau : dans l'`AttributeManager`, ajouter `date_chargement` avec la valeur `@Left(@DateTimeFormat(@DateTimeNow(),%Y-%m-%dT%H:%M:%S),19)` (éditeur de texte → *Date/Time Functions*). Le `@Left(…,19)` est indispensable : dans FME 2026, `%S` ajoute les fractions de seconde (`13:41:56.3234822`). La valeur est calculée feature par feature : sur un long chargement, elle avance de quelques secondes, ce qui est acceptable pour un horodatage d'ingestion.
- Après chaque exécution, **comparer les comptages du log** aux comptages de référence (fin de chapitre).

---

## 1. `01_bronze.fmw` : data/raw → data/bronze/bronze.sqlite

Bronze = **copie fidèle**. On ne nettoie rien : pas de conversion de date, pas de préfixe `PA`, pas de retrait des balises. On ne fait que **lire, aplatir, renommer** et ajouter les deux colonnes d'ingestion.

Ordre conseillé, du plus simple au plus long : **CSV → JSON → XML**.

### 1.1 Députés (CSV) → `B_DEPUTE`

1. Reader **CSV** sur `data/raw/liste_deputes_excel.csv`.
   - Séparateur : `;`. Ligne d'en-tête : 1.
   - **Encodage : `ISO-8859-1` (Latin-1)**. C'est le premier défaut de qualité (format) : vérifier dans l'Inspector que « Émeline » et « Réunion » s'affichent bien.
2. `AttributeManager` : renommer les colonnes et ajouter l'ingestion.

| Source CSV | Colonne bronze |
|---|---|
| identifiant | `identifiant` |
| Prénom | `prenom` |
| Nom | `nom` |
| Région | `region` |
| Département | `departement` |
| Numéro de circonscription | `num_circonscription` |
| Profession | `profession` |
| Groupe politique (complet) | `groupe_complet` |
| Groupe politique (abrégé) | `groupe_abrege` |
| `fme_basename` (Format Attributes) | `source_fichier` |
| `@Left(@DateTimeFormat(@DateTimeNow(),%Y-%m-%dT%H:%M:%S),19)` | `date_chargement` |

3. Writer SQLite → table `B_DEPUTE`. **Attendu : 574 lignes.**

### 1.2 Scrutins (JSON) → `B_SCRUTIN`, `B_SCRUTIN_GROUPE`, `B_VOTANT`

Construit par fichier le 11/12/2026 (skill `fmw`), vérifié par `fme.exe` sur 11 scrutins : identique au prototype (132 groupes, 2 003 votants dont 40 `votant` objet, 0 écart).

**Lecteur JSON** : dataset `$(FME_MF_DIR)..\data\raw\Scrutins.json.zip\json\*.json` (lecture dans le zip, D07). **Flatten Mode = One Level** : le lecteur n'expose qu'un attribut `scrutin` (texte JSON) et `fme_basename` (= uid du scrutin). Les `JSONFragmenter` font tout le découpage, avec **JSON Attribute = `scrutin`** et *Flatten Query Result into Attributes* = Yes. Chaque fragment est replacé dans `scrutin`, ce qui permet de le refragmenter à l'étape suivante.

```
JSONFeature ─┬─ JF_SCRUTIN  (json)                                   → AM_SCRUTIN → B_SCRUTIN
             └─ JF_GROUPE   (json["ventilationVotes"]["organe"]["groupes"]["groupe"][*])
                  ├─ AM_GROUPE → B_SCRUTIN_GROUPE
                  └─ JF_POSITION (json["vote"]["decompteNominatif"][*])  → AM_POSITION (position = json_index)
                        → TF_BLOC_VIDE (json_type = object ? ; « vide » écarté, D33)
                        → JF_VOTANT (json["votant"])  ─ FRAGMENTS + <REJECTED> ─→ TF_FORMAT_VOTANT (json_type)
                              objet → AM_VOTANT_OBJET (votant_format = objet) ───────────────→ B_VOTANT
                              liste → JF_VOTANT_LISTE (json[*]) → AM_VOTANT_LISTE (= liste) → B_VOTANT
                              <UNFILTERED> (blocs de position vides, null) : écartés
```

- **Défaut « `votant` objet ou liste » (règle visible)** : `[*]` appliqué à un **objet** parcourt ses champs (`acteurRef`, `mandatRef`…) et fabrique de faux votants. D'où l'aiguillage `TF_FORMAT_VOTANT` sur `json_type` : un objet est **un** votant, une liste est découpée par `JF_VOTANT_LISTE`.
- Les blocs de position `null` (pas de « contre » dans ce groupe, par exemple) sont rejetés par `JF_VOTANT`. Son port `<REJECTED>` est relié au `TestFilter`, qui les envoie vers `<UNFILTERED>` (non relié, donc écartés). Sans ce lien, le premier rejet **arrêterait la traduction**. Ces rejets apparaissent comme avertissements « does not contain any JSON text » dans le log.
- `position` = `json_index` de `JF_POSITION` (nom du bloc : `pours`, `contres`, `abstentions`, `nonVotants`), copié par `AM_POSITION` avant que `JF_VOTANT` ne l'écrase.
- Colonnes : `B_SCRUTIN` (uid, numero, seance_ref, session_ref, date_scrutin, code_type_vote, libelle_type_vote, sort_code, titre, nombre_votants, suffrages_exprimes, decompte_pour/contre/abstentions/non_votants) ; `B_SCRUTIN_GROUPE` (scrutin_uid, organe_ref, nombre_membres_groupe, position_majoritaire, decompte_*) ; `B_VOTANT` (scrutin_uid, organe_ref, position, acteur_ref, mandat_ref, par_delegation, cause_position_vote, num_place, votant_format). Plus `source_fichier` et `date_chargement` partout.

### 1.3 Débats (XML) → `B_SEANCE`, `B_PARAGRAPHE`, `B_ORATEUR`

Espace de noms par défaut : `http://schemas.assemblee-nationale.fr/referentiel`. 665 fichiers `xml/compteRendu/*.xml` dans le zip.

⚠️ **Dataset des readers XML** : `$(FME_MF_DIR)..\data\raw\debats_syseron.xml.zip\xml\compteRendu\*.xml`. **Pas le zip seul** : à cause de la double extension `.xml.zip`, FME le prend pour un XML compressé unique et échoue (DIF-10).

**Un seul reader XML** (validé le 10/12/2026 avec `fme.exe`) : *Elements to Match* = `metadonnees seanceRef paragraphe orateur`, *Enable Flattening* = Yes. On obtient 4 feature types.

1. **Séances**, une table par élément lu (bronze = aucune jointure ; la jointure se fait en silver) :
   - `metadonnees` → `AM_SEANCE` → **`B_SEANCE`** (665) : `uid` (= `fme_basename`), `date_seance` (brute : `20241106140000000`), `date_seance_jour`, `num_seance_jour`, `num_seance`, `session`.
   - `seanceRef` → `AM_SEANCE_REF` → **`B_SEANCE_REF`** (665) : `uid`, `seance_ref` (clé de liaison avec les scrutins).
2. **Paragraphes** → `B_PARAGRAPHE` (attendu : **363 589**). L'aplatissement préfixe les attributs XML : `paragraphe.id_syceron`, `paragraphe.code_grammaire`, etc. `AttributeManager` :
   - `uid_compte_rendu` = `fme_basename` ; **`xml_id`** (clé de liaison avec les orateurs) ; `id_syceron`, `ordre_absolu_seance`, `valeur_ptsodj`, `ordinal_prise`, `id_acteur`, `id_mandat`, `code_grammaire`, `code_style`, `roledebat` (sans le préfixe `paragraphe.`) ; `texte_stime` = `texte.stime`.
   - ⚠️ **`texte` n'existe pas après aplatissement** : l'élément mêle texte et balises (`<br/>`, `<italique>`…), et FME ne garde que les sous-éléments (`texte.italique`, `texte.br{}`). La phrase prononcée n'est que dans **`xml_fragment`** (XML brut du paragraphe). `texte` = contenu de `<texte>` extrait de `xml_fragment` par expression régulière, directement dans `AM_PARAGRAPHE` : `@ReplaceRegularExpression(@Value(xml_fragment),"(?s).*<texte[^>]*>(.*)</texte>.*","\1")`. Les entités XML restent telles quelles (`&amp;` dans 1 173 paragraphes) : décodage en silver. Les balises sont conservées (`<br></br>`, `<italique>…</italique>`) et retirées en silver. Puis supprimer `xml_fragment` (trop volumineux).
3. **Orateurs** → `AM_ORATEUR` → `B_ORATEUR` (attendu : **330 397**, dont 4 présidents placés hors de tout paragraphe, avec `xml_parent_id` vide, à écarter en silver) : l'élément `orateur` est lu **comme feature type à part entière**. Pas de liste ni de `ListExploder`, et pas de différence entre un et plusieurs orateurs (avec l'aplatissement, un orateur seul donne `orateurs.orateur.nom` alors que plusieurs donnent une liste `orateurs.orateur{}.nom`).
   - Colonnes : `uid_compte_rendu` (= `fme_basename`), `xml_parent_id` (= `xml_id` du paragraphe : **jointure en silver**), `rang` (= `xml_parent_child_pos`, à partir de 0), `nom`, `id`, `qualite`.
   - Vérifié sur `CRSANR5L17S2025E1N001` : 952 orateurs, tous rattachés à leur paragraphe ; le paragraphe 3826170 donne Balanant (rang 0) et Mignola (rang 1).

> **Contrat adapté à FME** (10/12/2026) : `B_PARAGRAPHE` gagne `xml_id` et perd `nb_orateurs` (calculable en silver) ; `B_ORATEUR` se rattache par (`uid_compte_rendu`, `xml_parent_id`) au lieu de `id_syceron`. Le prototype Python garde l'ancienne forme pour ces colonnes : la référence devient la base produite par FME.

### Comptages de référence (prototype, 10/12/2026)

| Table | Lignes | Contrôles |
|---|---|---|
| `B_DEPUTE` | 574 | 12 groupes distincts |
| `B_SEANCE` | 665 | 665 `seance_ref` distincts ; dates `20240718150000000` → `20261117150000000` |
| `B_PARAGRAPHE` | 363 589 | 79 952 `code_grammaire` en `INTERRUPTION%` ; 34 306 sans orateur |
| `B_ORATEUR` | 330 393 | 329 283 paragraphes distincts |
| `B_SCRUTIN` | 9 969 | dates `2024-10-08` → `2026-11-17` |
| `B_SCRUTIN_GROUPE` | 119 628 | |
| `B_VOTANT` | 1 468 338 | 41 880 `votant_format = objet` |

---

### 1.4 Rejets → `bronze_rejets.sqlite` / `REJET_BRONZE` (D30)

Second writer SQLite (`DestDataset_SQLITE3_3` = `$(FME_MF_DIR)..\data\bronze\bronze_rejets.sqlite`), avec **Always Create Tables = Yes** : la table est recréée vide quand il n'y a aucun rejet, au lieu de laisser l'ancienne en place. **Règle : aucun port `<REJECTED>` ni `<UNFILTERED>` non relié.**

| Source | AttributeManager | niveau | Attendu |
|---|---|---|---|
| `<REJECTED>` de `JF_SCRUTIN`, `JF_GROUPE`, `JF_POSITION`, `JF_VOTANT_LISTE` | `AM_REJET_JSON` | `erreur` | **0** |
| `<UNFILTERED>` de `TF_FORMAT_VOTANT` (ni objet ni liste) | `AM_REJET_VIDE` | `erreur` | **0** (les blocs vides sont écartés avant, par `TF_BLOC_VIDE`, D33) |

Colonnes : `etape`, `niveau`, `motif` (`fme_rejection_code`), `json_type`, `scrutin_uid`, `organe_ref`, `position`, `source_fichier`, `date_chargement`.

⚠️ **Requêtes JSON** : dans la partie 1 du `.fmw`, `JSON_QUERY` doit être **encodé FME** (`json<openbracket><quote>votant<quote><closebracket>`). En clair, Workbench recopie la requête telle quelle en partie 2 et la casse au premier guillemet (DIF-23). Dans Workbench, il suffit de la saisir normalement dans la boîte du transformer.

⚠️ **Attributs produits par un `JSONFragmenter`** : Workbench ne les connaît pas. Dans l'`AttributeManager` suivant, créer chaque colonne par `SET_TO @Value(champ)` (et non par NO_OP ou renommage), sinon la colonne disparaît du writer à l'enregistrement.

## 2. `02_silver.fmw`

*À rédiger.*

## 3. `03_gold.fmw`

*À rédiger.*

## 4. `00_pipeline.fmw`

*À rédiger* : trois `WorkspaceRunner` en série (*Wait for Job to Complete* = Yes).

## 5. `90_verification_idempotence.fmw` (D29)

Compare deux bases SQLite **quelconques** : la même couche, exécutée deux fois. Attendu : tout en *Unchanged*.

**À poser dans Workbench** (Claude configure ensuite par fichier) :
1. Préparer : exécuter la couche, copier `data/bronze/bronze.sqlite` en `data/bronze/bronze_run1.sqlite`, réexécuter la couche.
2. Nouveau workspace, enregistré sous `fme/90_verification_idempotence.fmw`.
3. **Reader 1** : *SQLite Non-Spatial*, dataset `…\data\bronze\bronze_run1.sqlite`. Bouton *Parameters* → *Tables* : toutes. Puis, dans la boîte *Add Reader*, **Workflow Options → Single Merged Feature Type** : un seul bloc, avec la table d'origine dans `fme_feature_type`.
4. **Reader 2** : pareil sur `…\data\bronze\bronze.sqlite`.
5. Poser, sans configurer : un **ChangeDetector** et un **Aggregator**.
6. **Writer** : *CSV*, dossier `…\rapport`, nom de fichier `recette_idempotence`.
7. Enregistrer et fermer.

**Ce que Claude configure** : chemins relatifs et paramètres publiés (pour viser le silver ou le gold) ; `ChangeDetector` (Original = reader 1, Revised = reader 2, *Group By* = `fme_feature_type`, attributs comparés = tous sauf `date_chargement`) ; les 4 ports (*Unchanged*, *Inserted*, *Deleted*, *Updated*) étiquetés `statut` vers l'`Aggregator` (*Group By* `fme_feature_type`, `statut`, avec comptage) ; le writer CSV (`table`, `statut`, `nb`).
