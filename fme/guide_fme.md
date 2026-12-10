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

1. Reader **JSON**, dataset tapé à la main : `$(FME_MF_DIR)..\data\raw\Scrutins.json.zip\json\*.json` (9 969 fichiers, lus directement dans le zip : D07 validé).
   - Requête de fragmentation (*JSON Query*) : `json["scrutin"]`. On obtient une feature par scrutin.
2. **Branche scrutin** : `AttributeManager` → `B_SCRUTIN` (attendu : **9 969**).

| Chemin JSON (sous `scrutin`) | Colonne |
|---|---|
| uid | `uid` |
| numero | `numero` |
| seanceRef | `seance_ref` |
| sessionRef | `session_ref` |
| dateScrutin | `date_scrutin` |
| typeVote.codeTypeVote | `code_type_vote` |
| typeVote.libelleTypeVote | `libelle_type_vote` |
| sort.code | `sort_code` |
| titre | `titre` |
| syntheseVote.nombreVotants | `nombre_votants` |
| syntheseVote.suffragesExprimes | `suffrages_exprimes` |
| syntheseVote.decompte.pour / contre / abstentions / nonVotants | `decompte_pour` / `decompte_contre` / `decompte_abstentions` / `decompte_non_votants` |

3. **Branche groupes** : `JSONFragmenter` (requête `json["scrutin"]["ventilationVotes"]["organe"]["groupes"]["groupe"][*]`, aplatissement activé), en gardant `uid` comme `scrutin_uid` → `B_SCRUTIN_GROUPE` (attendu : **119 628**).
   - Colonnes : `scrutin_uid`, `organe_ref`, `nombre_membres_groupe`, `position_majoritaire` (`vote.positionMajoritaire`), `decompte_pour` / `decompte_contre` / `decompte_abstentions` / `decompte_non_votants` (sous `vote.decompteVoix`).
4. **Branche votants** : à partir des groupes, un `JSONFragmenter` par position : `["vote"]["decompteNominatif"]["pours"]["votant"]`, puis `contres`, `abstentions` et `nonVotants`.
   - Ajouter `position` = `pours`, `contres`, `abstentions` ou `nonVotants` (une constante par branche).
   - **Défaut `votant` objet ou liste** (41 880 cas) : si `votant` est un objet, il n'y a pas d'indice. Écrire `votant_format` = `objet` ou `liste`, selon que le fragment vient d'un tableau ou non : `[*]` renvoie rien sur un objet, il faut donc **deux requêtes ou un Tester** sur le type JSON. **C'est la règle FME « vitrine » de ce défaut.**
   - Colonnes : `scrutin_uid`, `organe_ref`, `position`, `acteur_ref`, `mandat_ref`, `par_delegation`, `cause_position_vote`, `num_place`, `votant_format`.
   - `B_VOTANT` attendu : **1 468 338** lignes, dont **41 880** `objet`.

### 1.3 Débats (XML) → `B_SEANCE`, `B_PARAGRAPHE`, `B_ORATEUR`

Espace de noms par défaut : `http://schemas.assemblee-nationale.fr/referentiel`. 665 fichiers `xml/compteRendu/*.xml` dans le zip.

⚠️ **Dataset des readers XML** : `$(FME_MF_DIR)..\data\raw\debats_syseron.xml.zip\xml\compteRendu\*.xml`. **Pas le zip seul** : à cause de la double extension `.xml.zip`, FME le prend pour un XML compressé unique et échoue (DIF-10).

1. **Séances** : Reader **XML** sur le zip, *Elements to Match* = `compteRendu`, aplatissement activé. Garder `uid`, `seanceRef`, `sessionRef` et, sous `metadonnees`, `dateSeance`, `dateSeanceJour`, `numSeanceJour`, `numSeance`, `session`. → `B_SEANCE` (attendu : **665**).
   - Colonnes : `uid`, `seance_ref`, `session_ref`, `date_seance` (brute : `20241106140000000`), `date_seance_jour`, `num_seance_jour`, `num_seance`, `session`.
   - Si l'aplatissement de `compteRendu` est trop lourd (il embarque tout le contenu), limiter les attributs exposés à ceux-là.
2. **Paragraphes** : second Reader **XML** (ou un `FeatureReader`), *Elements to Match* = `paragraphe`, aplatissement activé. → `B_PARAGRAPHE` (attendu : **363 589**).
   - Attributs XML de `paragraphe` : `id_syceron`, `ordre_absolu_seance`, `valeur_ptsodj`, `ordinal_prise`, `id_acteur`, `id_mandat`, `code_grammaire`, `code_style`, `roledebat`.
   - `uid_compte_rendu` : nom du fichier sans extension (`fme_basename`), qui est égal à `compteRendu/uid`.
   - `nb_orateurs` : longueur de la liste `orateurs.orateur{}` (`ListElementCounter`), 0 si absente.
   - `texte` et `texte_stime` (attribut `stime` de `texte`).
   - ⚠️ **Texte mêlé de balises** (`<br/>`, `<italique>`, `<exposant>`, `<indice>`) : regarder dans l'Inspector ce que l'aplatissement fait de `texte`. Le prototype garde le contenu **avec** ses balises. Si FME les perd ou les éclate en sous-attributs, passer par un `XMLFragmenter` (`paragraphe`) puis un `XQueryExtractor` sur `texte`. Sinon, **accepter la forme FME et me le dire** : on adapte le contrat.
   - Clé : (`uid_compte_rendu`, `id_syceron`). `ordre_absolu_seance` **n'est pas unique** (14 doublons).
3. **Orateurs** : à partir des paragraphes, `ListExploder` sur `orateurs.orateur{}` → `B_ORATEUR` (attendu : **330 393** lignes, pour 329 283 paragraphes ; 1 040 paragraphes ont 2 ou 3 orateurs).
   - Colonnes : `uid_compte_rendu`, `id_syceron`, `rang` (index de liste, `_element_index`, à partir de 0), `nom`, `id`, `qualite`.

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

## 2. `02_silver.fmw`

*À rédiger.*

## 3. `03_gold.fmw`

*À rédiger.*

## 4. `00_pipeline.fmw`

*À rédiger* : trois `WorkspaceRunner` en série (*Wait for Job to Complete* = Yes).
