---
name: fmw
description: Inspecter, modifier, exécuter et vérifier les workspaces FME (.fmw) du projet (fme/01_bronze.fmw, 02_silver, 03_gold, 00_pipeline). À utiliser pour toute lecture ou modification d'un .fmw, pour lancer un workspace avec fme.exe et contrôler ses sorties SQLite, ou pour préparer ce que le binôme doit faire dans FME Workbench.
---

# Skill `fmw` : travailler sur les workspaces FME par fichier

Outils : `scripts/fmw_inspect.py` (lecture, contrôles) et `scripts/fmw_edit.py` (classe `Fmw`, remplacements contrôlés).
Écrits par Thibault, testés le 10/12/2026 sur FME 2026.3 : une modification de `DateTimeConverter` dans les deux parties, puis `--check`, puis exécution par `fme.exe` donne bien la sortie attendue.

## Ce qu'il faut savoir d'un .fmw

- **Partie 1** (lignes `#! ...` jusqu'à `#! </WORKSPACE>`) : le graphe XML que **Workbench affiche** (DATASETS, FEATURE_TYPES, TRANSFORMERS avec `XFORM_PARM`, FEAT_LINKS, USER_PARAMETERS en base64).
- **Partie 2** (après `#! </WORKSPACE>`) : le fichier de mapping (`FACTORY_DEF`, `DEFAULT_MACRO`, `*_DEF`), **seule partie exécutée par `fme.exe`**.
- **Workbench régénère la partie 2 à partir de la partie 1 à chaque enregistrement.** Conséquences :
  - modifier seulement la partie 2 : ça s'exécute, mais c'est **perdu** au prochain enregistrement dans Workbench ;
  - modifier seulement la partie 1 : ça s'affiche, mais `fme.exe` exécute l'ancienne version tant que personne n'a réenregistré ;
  - **toujours modifier les deux parties de façon cohérente**, puis faire valider par un humain dans Workbench (voir étape 6).
- **Encodage FME** : `<space>`, `<solidus>` (/), `<openparen>`, `<u00e9>` (é)… En partie 1, cet encodage est **en plus** échappé en XML (`&lt;solidus&gt;`). `fme_encode` et `fme_decode` sont dans `fmw_inspect.py`. `set_xform_parm` attend la valeur encodée FME **non** échappée XML : il fait l'échappement lui-même.

## Environnement

- FME Form **2026.3**, licence Student : `"/c/Program Files/FME/fme.exe"` (Git Bash). Workbench : `fmeworkbench.exe` dans le même dossier.
- Python : `py -I` (`python` n'est pas dans le PATH). Préfixer par `PYTHONIOENCODING=utf-8` pour les accents.
- Chemins des scripts depuis la racine du dépôt : `.claude/skills/fmw/scripts/`.

## Méthode

1. **Ne pas toucher un .fmw ouvert dans Workbench.** Un fichier `<nom>.fmw.recover` à côté indique que Workbench l'a ouvert : demander à l'utilisateur de le fermer ou de l'enregistrer d'abord. Un seul éditeur par `.fmw` (D27).
2. **Inspecter** :
   ```bash
   PYTHONIOENCODING=utf-8 py -I .claude/skills/fmw/scripts/fmw_inspect.py fme/01_bronze.fmw --params --check
   ```
3. **Modifier** par un petit script **dans le scratchpad**, jamais dans le dépôt, et toujours vers un **nouveau** fichier :
   ```python
   import sys; sys.path.insert(0, r"<racine>/.claude/skills/fmw/scripts")
   from fmw_edit import Fmw
   w = Fmw("fme/01_bronze.fmw")
   w.set_xform_parm("DateTimeConverter", "OUT_FORMAT", "%Y-%m-%d")                 # partie 1
   w.replace('OUT_FORMAT { "%d<solidus>%m<solidus>%Y" }', 'OUT_FORMAT { "%Y-%m-%d" }',
             count=1, part="mapping")                                             # partie 2
   w.save("<scratchpad>/01_bronze_modifie.fmw")
   ```
   Chaque `replace` vérifie son nombre d'occurrences : en cas d'écart, rien n'est écrit.
   Autres outils : `clone_transformer` + `clone_factories` (dupliquer un transformer **du même fichier**), `add_link`, `add_factory_input`, `max_id`/`next_id`.
4. **Contrôler** : `fmw_inspect.py <copie> --check` (identifiants en double, liens orphelins, transformer sans FACTORY_DEF, ports non reliés, chemins absolus).
5. **Exécuter la copie et vérifier les sorties** :
   ```bash
   cd <dossier de la copie> && "/c/Program Files/FME/fme.exe" copie.fmw --NomParametrePublie "C:\chemin\windows" 2>&1 | grep -i "error\|warn\|Translation was"
   ```
   - Les paramètres publiés (`DEFAULT_MACRO` en partie 2) se surchargent en ligne de commande : `--SourceDataset_CSV2 ...`.
   - Le log est écrit à côté du `.fmw` (`$(FME_MF_DIR)$(WORKSPACE_NAME).log`, ignoré par git).
   - Puis compter les lignes de la base produite (`py -I` + `sqlite3`) et comparer aux **comptages de référence** de `fme/guide_fme.md`.
6. **Remplacer l'original** (après accord de l'utilisateur), puis lui demander de **l'ouvrir dans Workbench, de vérifier l'absence d'avertissement et d'enregistrer** : la partie 2 est alors régénérée par Workbench, ce qui garantit la cohérence. Relancer ensuite l'étape 5 sur le fichier enregistré.
7. **Commiter** le `.fmw` avec un message en français ; noter toute difficulté dans `DIFFICULTES.md`.

## Ce qu'on ne fait PAS par fichier (le faire faire dans Workbench)

Créer de toutes pièces un **reader**, un **writer** ou un **transformer d'un type absent du fichier**. La partie 1 contient alors des schémas scannés, des listes d'attributs, des `METAFILE_PARAMETER` et des formulaires base64 qu'il serait fragile d'inventer (un seul `AttributeManager` occupe environ 37 Ko). Procédure :
- demander à l'utilisateur de **poser dans Workbench** les readers et writers, ainsi qu'**une instance de chaque type de transformer** nécessaire (même non configurée), puis d'enregistrer : 2 minutes de son côté ;
- ensuite configurer, cloner, relier et vérifier par fichier avec les étapes 2 à 6.

## Gabarits de référence (FME 2026.3, lecture seule)

Corrigés du cours, dans `../exercice/exercice 4 corrigés/`. Ils servent à voir comment un paramètre est encodé, **pas** à copier des blocs entre fichiers (`clone_*` ne travaille que dans un même fichier) :
- `Exercice1_Nettoyage/.../Job/exercice1_Nettoyage.fmw` : CSV2 → AttributeValueMapper, AttributeManager, DateTimeConverter, TestFilter, Junction → **SQLITE3**.
- `Exercice4_SantePM25/.../Jobs/SantePM25.fmw` : readers **CSV2, JSON, XML**, **JSONFragmenter**, FeatureJoiner, Sorter, AttributeManager, AttributeRenamer.
- `Exercice2_IoT/.../Exercice2_IoT.fmw` : StatisticsCalculator, AttributeValidator, Sorter, AttributeCreator.
- `Exercice3_Jointures/.../*.fmw` : FeatureMerger, FeatureJoiner, AttributeRenamer, AttributeRemover.

## Pièges connus

- **Writer en définition automatique** : à chaque enregistrement, Workbench donne à une table du writer **tous les attributs exposés en amont** (vu : 310 colonnes au lieu de 8). Toujours (1) réduire les attributs exposés des readers aux seuls utiles (`FEAT_ATTRIBUTE` en partie 1, `<KEYWORD>_DEF` en partie 2) ; (2) supprimer explicitement (`REMOVE`) les attributs techniques dans l'`AttributeManager` de fin de branche ; (3) après chaque enregistrement par Workbench, vérifier les `SQLITE3_1_DEF` (DIF-19).
- **Valeurs encodées en partie 1** : un paramètre contenant `[ ] " ( ) ,`… (ex. `JSON_QUERY`) doit être stocké **encodé FME** (`fme_encode`) dans `XFORM_PARM`, sinon Workbench le recopie en clair en partie 2 et casse la chaîne (DIF-23).
- **Attributs dynamiques** (`JSONFragmenter`, aplatissement) : Workbench ne les connaît pas tant qu'ils ne sont pas déclarés dans `NEW_ATTRIBUTES` (« Attributes to Expose », format `nom type nom type…` encodé FME) **et** inscrits dans les `XFORM_ATTR` du transformer (`FEAT_INDEX="0"`), avec `PARMS_EDITED="true"` : Workbench ne recalcule pas l'exposition à l'ouverture. Sinon, points rouges « Specified attribute does not exist » (DIF-24). Une fois déclarés, ils se propagent : l'`AttributeManager` en aval crée les colonnes en `SET_TO @Value(x)` **puis supprime (`REMOVE`) les champs source**, sinon le writer automatique les récupère (DIF-19, DIF-23).
- **Aucun port de rejet non relié** (D30) : `<REJECTED>` et `<UNFILTERED>` vont vers la base des rejets ; tester ensuite que le niveau `erreur` vaut 0.
- **Paramètres « table » (ex. `JOIN_KEYS` du FeatureMerger)** : en partie 1, séparer les cellules par des **espaces littérales**, comme Workbench les écrit ; avec `<space>` encodé, Workbench régénère une partie 2 vide (`REFERENCE_TABLE {  }`) et la traduction échoue (`REFERENCEE_FIELDS clause is required`, DIF-30).
- **Reader XML aplati** : un élément à contenu mixte (texte et balises) perd son texte ; le récupérer dans `xml_fragment` (DIF-18).

- `TERMINATE_REJECTED="YES"` (réglage du workspace) : un port `<Rejected>` non relié **arrête la traduction** au premier rejet. Relier les rejets (vers la table `REJET` en silver) ou changer ce réglage.
- **Chemins** : pas de chemin absolu (le dossier OneDrive diffère entre Adrien et Thibault). Utiliser `$(FME_MF_DIR)..\data\...` ; `--check` signale les chemins absolus des paramètres publiés.
- `FME_DOCUMENT_GUID` est régénéré par `save()` (comportement par défaut) : normal pour une copie.
- Fins de ligne et encodage du fichier sont conservés par `Fmw` ; ne pas réécrire un `.fmw` avec un autre outil.
