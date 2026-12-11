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

## 2. `02_silver.fmw` : bronze.sqlite → data/silver/silver.sqlite

Silver = **nettoyage + base relationnelle** : 6 tables, 6 clés étrangères (D21) et la table technique `REJET`. Le schéma cible, qui sert aussi de **contrat silver** pour `03_gold.fmw`, est dans [`scripts/sql/ddl_source.sql`](../scripts/sql/ddl_source.sql).

Chaque défaut de qualité traité est signalé par **[Dxx §5]** (numéro de ligne du tableau de la section 5 de `CLAUDE.md`, dans l'ordre) : c'est ce qu'il faudra montrer dans le rapport.

### 2.0 Mise en place (15 min)

1. **Reader** *SQLite Non-Spatial* sur `$(FME_MF_DIR)..\data\bronze\bronze.sqlite`, en cochant les 8 tables `B_…` (une feature type par table).
2. **Writer** *SQLite Non-Spatial* sur `$(FME_MF_DIR)..\data\silver\silver.sqlite`, avec 7 feature types : `GROUPE`, `DEPUTE`, `SEANCE`, `INTERVENTION`, `SCRUTIN`, `VOTE`, `REJET`.
   - Paramètres du writer → *Advanced* → **`SQL To Run Before Write`** : le DDL de `ddl_source.sql` **sans ses commentaires**, précédé d'une première ligne **`FME_SQL_DELIMITER ;`** (il supprime et recrée les tables, avec leurs clés étrangères). Sans délimiteur, FME envoie tout comme une seule instruction ; avec les commentaires, il échoue (DIF-27). Toute modification de `ddl_source.sql` est à reporter ici.
   - Chaque feature type : *Table Handling* = **`Use Existing`**, définition des attributs **manuelle** (les colonnes du DDL, rien d'autre). Leçon de DIF-19 : en définition automatique, Workbench ajoute toutes les colonnes amont à chaque enregistrement.
3. Mise en page : une ligne par table cible, comme `01_bronze` (source → transformers → table). Un **signet** (*bookmark*) par table.

Ordre conseillé, du plus simple au plus long : **GROUPE et DEPUTE (sans genre) → SEANCE → INTERVENTION → genre de DEPUTE → SCRUTIN → VOTE**.

**Déboguer vite : la base réduite.** Une exécution complète prend environ 8 minutes ; sur `mini_bronze.sqlite`, c'est 3 secondes. Ce bronze réduit contient les tables de référence complètes (députés, séances), 2 séances de débats, 18 scrutins (dont des blocs `PO0` et des motions de censure) et 3 651 votants. Pour l'utiliser :
```
py -I scripts/python/mini_bronze.py
cd fme
"C:\Program Files\FME\fme.exe" 02_silver.fmw --SourceDataset_SQLITE3 "..\data\bronze\mini_bronze.sqlite" --DestDataset_SQLITE3 "..\data\silver\mini_silver.sqlite"
```
Dans Workbench, il suffit de changer le jeu de données source dans *Run → Prompt and Run*. On ne lance la base complète qu'une fois la branche juste. Résultat attendu sur la base réduite (11/12/2026) : `GROUPE` 12, `DEPUTE` 574, `SEANCE` 665, `INTERVENTION` 762, `REJET` 271, aucune violation de clé étrangère.

### 2.1 `GROUPE` (12 lignes)

`B_DEPUTE` → **`DuplicateFilter`** (clé : `groupe_abrege`) → `AttributeManager` (`id_groupe` = `groupe_abrege`, `libelle` = `groupe_complet`, supprimer le reste) → `GROUPE`.

### 2.2 `DEPUTE` (574 lignes)

`B_DEPUTE` → `AttributeManager` `AM_DEPUTE` :

| Colonne | Valeur | Défaut traité |
|---|---|---|
| `id_depute` | `PA@Value(identifiant)` | préfixe `PA` [Référence] |
| `prenom`, `nom`, `region`, `departement` | inchangés | Latin-1 déjà corrigé en bronze |
| `num_circonscription` | inchangé (type `integer` dans le writer) | nombre en texte [Format] |
| `id_groupe` | `groupe_abrege` | |

Le **genre** vient des débats (2.5) : `AM_DEPUTE` part dans un **`FeatureMerger`** (requestor) avant le writer.

### 2.3 `SEANCE` (665 lignes)

1. `B_SEANCE` et `B_SEANCE_REF` → **`FeatureMerger`** (requestor `B_SEANCE`, supplier `B_SEANCE_REF`, clé `uid` = `uid`). Contrôle : 0 feature en *Unmerged*.
2. **Date** [Format] : `AttributeManager`, `date_heure` = `@Left(@Value(date_seance),14)` (on retire les millisecondes), puis **`DateTimeConverter`** : *Input Format* `%Y%m%d%H%M%S`, *Output Format* `%Y-%m-%dT%H:%M:%S`. L'heure est déjà celle de Paris, pas de fuseau à ajouter. Les échecs sortent par *Rejected* → `REJET`.
3. **Session** [Format] : `StringReplacer` sur `session`, texte ` -` → `-` (« 2024 -2025 » → « 2024-2025 »).
4. `AttributeManager` : `id_seance` = `seance_ref`, `uid_compte_rendu` = `uid`, `num_seance`, `session`, `date_heure` ; supprimer le reste → `SEANCE`.

> **Construit le 11/12/2026** : les étapes 2 à 4 tiennent dans un seul `AM_SEANCE`, par expressions FME : `date_heure` = `@Left(@DateTimeFormat(@DateTimeParse(@Left(@Value(date_seance),14),%Y%m%d%H%M%S),%Y-%m-%dT%H:%M:%S),19)` et `session` = `@ReplaceRegularExpression(@Value(session)," +-","-")`. Vérifié : 665 séances, aucune date vide, 296 séances en « 2025-2026 » (dont 225 corrigées). Un `DateTimeConverter` et un `StringReplacer` donneraient le même résultat de façon plus visible sur le canevas : option possible pour le rapport.
>
> ⚠️ **Ordre des lignes d'un `AttributeManager`** : elles s'exécutent de haut en bas. Une ligne qui lit `@Value(identifiant)` doit être **au-dessus** de celle qui supprime `identifiant`, sinon elle lit une valeur vide (vu : `id_depute` = `PA` pour tous les députés, puis échec sur la clé primaire).

### 2.4 `INTERVENTION` (construit et vérifié le 11/12/2026)

**Règle D32 (DIF-12)** : **une ligne par orateur**. Une interruption lancée par « M. X et M. Y » donne deux lignes : la question 2 porte sur les personnes qui interrompent, en garder une seule perdrait des interrupteurs.

Chaîne construite dans `02_silver.fmw` :

| # | Transformer | Rôle | Défaut traité |
|---|---|---|---|
| 1 | `FM_ORATEUR` (FeatureMerger) | `B_ORATEUR` (requestor) ← `B_PARAGRAPHE` (supplier), clés (`uid_compte_rendu`, `xml_parent_id`) = (`uid_compte_rendu`, `xml_id`). *Unmerged* → `AM_REJET_ORATEUR` → `REJET` (`ORATEUR_HORS_PARAGRAPHE`, 4 lignes) | [Valeur] présidents hors paragraphe |
| 2 | `StringReplacer` (regex) | `nom` : `\x{00A0}` → espace ; `texte` : `(?s)<italique>.*?</italique>\|<[^>]+>` → espace | [Format] DIF-13, balises et didascalies |
| 3 | `TextDecoder` | `texte` : *XML Decode* (`&amp;` → `&`) | [Format] DIF-18 |
| 4 | `AM_INTERVENTION` | `id_para`, `id_acteur_source` (`orateur/id` préfixé `PA`, sinon `id_acteur` ; `0` et `PA0` = vide), `civilite`, `est_presidence` (`roledebat` **ou** nom exact « M. le président » / « Mme la présidente »), `est_interruption`, `nb_mots`, `fin_suspendue` (texte fini par « … ») | [Référence] DIF-14, [Valeur] présidence |
| 5 | `Sorter` | `uid_compte_rendu`, `ordre_absolu_seance` (num.), `id_syceron` (num.), `rang` (num.) | [Doublon] DIF-15 |
| 6 | `AM_FUSION` (1 feature précédente) | Mémorise la dernière prise de parole hors présidence et hors interruption (`mem_*`) ; `est_suite` = même séance, même orateur, précédent fini par « … » ; `id_intervention` = celui du premier morceau | [Doublon] DIF-05 |
| 7 | `Aggregator` | *Group By* `id_intervention`, *Attributes Only*, attributs d'une feature, **somme** `nb_mots`, compte → `nb_paragraphes` | |
| 8 | `FM_DEPUTE` | clé `id_acteur_source` = `id_depute`. *Unmerged* → `id_depute` vide (membre inconnu) **et** copie vers `AM_REJET_HORS_CSV` → `REJET` (`ORATEUR_HORS_CSV`, `ORATEUR_SANS_IDENTIFIANT`) | [Référence] [Valeur] |
| 9 | `FM_SEANCE` → `AM_FIN` | `id_seance` par `uid_compte_rendu` ; renommages finaux → `INTERVENTION` | |

Pas de `TestFilter` : la parole et les interruptions restent dans le même flux trié. Les interruptions (et la présidence) sont « transparentes » pour la mémoire d'`AM_FUSION`, si bien que la suite d'une intervention coupée retrouve son début malgré l'interruption intercalée.

**Résultats (base bronze complète, 8 min 24 s)** : 330 393 orateurs → **319 285 interventions** (9 563 interventions recollées à partir de 20 671 morceaux) ; 80 981 interruptions ; 113 766 lignes de présidence ; 48 569 sans député rattaché (ministres, anciens députés, collectifs) ; `REJET` : 46 179 `ORATEUR_HORS_CSV`, 2 390 `ORATEUR_SANS_IDENTIFIANT`, 4 `ORATEUR_HORS_PARAGRAPHE` ; 0 clé étrangère violée.

**Pièges FME rencontrés (DIF-28)** : dans un `@Evaluate`, un attribut nul ou absent rend tout le résultat nul (d'où les copies `#@Value(...)` et les choix par expression régulière) ; une expression `@Evaluate("…")` qui commence et finit par un guillemet perd ces guillemets (d'où `@Evaluate((…))`) ; un port relié à deux transformers doit être dupliqué ; la référence `@Value(texte)` d'un `TextDecoder` s'écrit comme dans Workbench.

### 2.5 Genre des députés [D09, DIF-01, DIF-32]

Mesure sur le silver complet : **4 députés ont deux civilités** (erreurs isolées), d'où la **civilité majoritaire** plutôt qu'un simple dédoublonnage. **10 députés** ne parlent jamais hors présidence.

| # | Transformer | Entrée | Réglage |
|---|---|---|---|
| 1 | `Tester` (déjà posé) | **`AM_FIN` OUTPUT** (le relier ici, plus à `B_ORATEUR`) | `id_depute` *Has a Value* ; `civilite` *In* `F,M` ; `est_presidence` = `0` (toutes les conditions) |
| 2 | `AG_GENRE` (copie de `Aggregator`) | `Tester` PASSED | *Group By* `id_depute`, `civilite` ; mode *Attributes Only* ; *Count Attribute* `nb` |
| 3 | `SO_GENRE` (copie de `Sorter`) | `AG_GENRE` | `id_depute` alphabétique croissant, puis `nb` numérique **décroissant** |
| 4 | `DF_GENRE` (copie de `DuplicateFilter`) | `SO_GENRE` | clé `id_depute` : garde la civilité majoritaire |
| 5 | `FM_GENRE` (copie de `FM_DEPUTE`) | Requestor : `AM_DEPUTE` OUTPUT ; Supplier : `DF_GENRE` UNIQUE | clé `id_depute` = `id_depute` |
| 6 | `AM_GENRE` (copie d'un `AttributeManager`) | `FM_GENRE` **MERGED et UNMERGED_REQUESTOR** | `genre` = valeur conditionnelle : `F` si `civilite` = F, `M` si `civilite` = M, sinon `non déterminé` ; supprimer `civilite`, `nb` |
| 7 | writer `DEPUTE` | `AM_GENRE` OUTPUT | **supprimer** le lien direct `AM_DEPUTE` → `DEPUTE` |

Contrôle : `DEPUTE` garde 574 lignes ; 10 « non déterminé » sur la base complète.

### 2.6 `SCRUTIN` (9 969 lignes)

| # | Bloc | Entrée | Rôle |
|---|---|---|---|
| 1 | `FM_SCRUTIN` (`FeatureMerger_2`, renommé) | Requestor : `B_SCRUTIN` ; Supplier : `AM_SEANCE` OUTPUT | clé `seance_ref` = `id_seance` : récupère `id_seance` si la séance existe dans les débats |
| 2 | `AM_SCRUTIN` | `FM_SCRUTIN` **MERGED et UNMERGED_REQUESTOR** | `uid` → `id_scrutin`, colonnes du DDL ; sur les *Unmerged* (45 attendus), `id_seance` reste vide |
| 3 | `AM_REJET_SCRUTIN` (copie de `AM_REJET_HORS_CSV`) | `FM_SCRUTIN` UNMERGED_REQUESTOR | `regle` = `SEANCE_ABSENTE_DES_DEBATS`, `action` = `gardée en membre inconnu` → `REJET` |

### 2.7 `VOTE` (1 468 338 lignes)

Simplification par rapport au plan initial : pas de `Tester` pour `PO0` [Référence, DIF-26]. Un `FeatureMerger` sort chaque requestor **une seule fois**, même si plusieurs blocs `PO0` correspondent : il n'y a donc pas de multiplication. On neutralise simplement `vote_comme_groupe` quand `organe_ref` = `PO0`.

| # | Bloc | Entrée | Rôle |
|---|---|---|---|
| 1 | `FM_VOTE_GROUPE` (copie de FM) | Requestor : `B_VOTANT` ; Supplier : `B_SCRUTIN_GROUPE` | clés (`scrutin_uid`, `organe_ref`) : `position_majoritaire` du bloc du votant (D19). **Process Duplicate Suppliers = Yes** : sinon, les blocs `PO0` en double sont rejetés (`EXTRA_REFERENCEE_FEATURE`) et la traduction s'arrête |
| 2 | `FM_VOTE_SCRUTIN` (copie) | Requestor : `FM_VOTE_GROUPE` **MERGED et UNMERGED_REQUESTOR** ; Supplier : `AM_SCRUTIN` OUTPUT | clé `scrutin_uid` = `id_scrutin` : `code_type_vote` (MOC) |
| 3 | `FM_VOTE_DEPUTE` (copie) | Requestor : `FM_VOTE_SCRUTIN` MERGED ; Supplier : `AM_DEPUTE` OUTPUT | clé `acteur_ref` = `id_depute` |
| 4 | `AM_VOTE` (`AttributeManager_2`, renommé) | `FM_VOTE_DEPUTE` **MERGED et UNMERGED_REQUESTOR** | `position` (pours → pour…), `a_vote`, `vote_comme_groupe` (vide si MOC, non-votant ou `PO0`), `par_delegation` 0/1, `id_acteur_source` ; `id_depute` vide pour les *Unmerged* → `VOTE` |
| 5 | `AM_REJET_VOTANT` (copie de `AM_REJET_HORS_CSV`) | `FM_VOTE_DEPUTE` UNMERGED_REQUESTOR | `regle` = `VOTANT_HORS_CSV` → `REJET` |

Résultat sur `mini_bronze.sqlite` (11/12/2026) : 18 scrutins ; 3 651 votes (autant que de votants en bronze) ; `vote_comme_groupe` vide pour les motions de censure (335), les blocs `PO0` (486) et les non-votants ; 386 votes hors CSV, gardés avec `id_depute` vide et tracés dans `REJET` ; aucune violation de clé étrangère.

### 2.8 Contrôles après exécution

| Table | Attendu |
|---|---|
| `GROUPE` | 12 |
| `DEPUTE` | 574 ; genre `non déterminé` : 9 ; aucun `id_groupe` hors `GROUPE` |
| `SEANCE` | 665 ; aucune `date_heure` vide ; sessions sans « 2024 -2025 » |
| `INTERVENTION` | moins de 330 393 (orateurs hors paragraphe, codes autres que parole et interruption, morceaux fusionnés) ; `est_interruption` = 1 : environ 80 000 |
| `SCRUTIN` | 9 969 |
| `VOTE` | 1 468 338 |
| `REJET` | une ligne par règle et par ligne touchée ; un comptage par `regle` va dans le rapport |

Les requêtes de contrôle vont dans `scripts/sql/recette.sql` (comptages et `PRAGMA foreign_key_check;`, qui doit ne rien renvoyer).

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

## 6. `00_pipeline.fmw` : l'orchestrateur (D35)

```
Creator ─▶ WR_BRONZE ─(Succeeded)─▶ RECETTE_BRONZE (SQLExecutor) ─▶ TEST_BRONZE (Tester : tous ok = 1) ─(Passed)─▶ WR_SILVER ─▶ …
               │ Failed                                                   │ Failed
               ▼                                                          ▼
     STOP « 01_bronze en échec »                         STOP « recette bronze : <contrôle> KO »        (Terminator)
… ─▶ RECETTE_SILVER ─▶ WR_GOLD ─▶ RECETTE_GOLD ─▶ [si verifier_idempotence = Oui] WR_IDEMPOTENCE ─▶ fin
Chaque étape ─▶ AM_EXECUTION ─▶ writer SQLite data/execution.sqlite, table EXECUTION (etape, statut, debut, fin, message)
```

**À poser dans Workbench** (un exemplaire, non configuré ; Claude duplique et configure ensuite par fichier) :
1. Nouveau workspace enregistré sous `fme/00_pipeline.fmw`.
2. Un **Creator** (crée l'unique feature qui déclenche la chaîne).
3. Un **WorkspaceRunner** : *FME Workspace* = `01_bronze.fmw` (saisir `$(FME_MF_DIR)01_bronze.fmw`), *Wait for Job to Complete* = **Yes**.
4. Un **SQLExecutor** (format SQLite, base `$(FME_MF_DIR)..\data\bronze\bronze.sqlite`).
5. Un **Tester**, un **Terminator**, un **AttributeManager**.
6. Un **writer SQLite** vers `$(FME_MF_DIR)..\data\execution.sqlite` (table `EXECUTION`).
7. Enregistrer, fermer, prévenir Claude.

**Ce que Claude configure** : la recette (`scripts/sql/recette_bronze.sql` dans le `SQLExecutor`, `Tester` « toutes les lignes ont ok = 1 ») ; les messages des `Terminator` ; la table `EXECUTION` ; le paramètre publié `verifier_idempotence` ; puis l'extension à `02_silver` et `03_gold` quand ils s'exécutent.

Les **agrégats du tableau de bord ne sont pas dans l'orchestrateur** : après un gold réussi, lancer `py dashboard/build_agregats.py data/gold/gold.sqlite dashboard/data/agregats.sqlite`, puis commiter et pousser (redéploiement automatique).
