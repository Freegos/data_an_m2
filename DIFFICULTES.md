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

### DIF-12 — Plusieurs orateurs dans un même paragraphe
- **Date / auteur** : 10/12/2026, Claude (prototype bronze)
- **Couche** : source → bronze → silver
- **Problème** : 1 040 paragraphes ont 2 ou 3 `<orateur>` (960 sont des interruptions : « M. X et M. Y » interrompent ensemble). Dans 682 d'entre eux, `id_acteur` est vide ; dans d'autres, il vaut `PA0`.
- **Impact** : ne garder que le premier orateur ferait perdre des interrupteurs, donc biaiserait la question 2.
- **Solution / contournement** : le bronze garde **tous** les orateurs dans une table à part, `B_ORATEUR` (une ligne par orateur, avec son rang), ce qui correspond à un `ListExploder` dans FME. **À trancher en silver** : compter une interruption par orateur, ou une seule par paragraphe.
- **Statut** : résolu (D32 : une par orateur)
- **Liens** : contrat bronze (`scripts/python/bronze.py`), `fme/guide_fme.md` §1.3.

### DIF-13 — Espace insécable dans la civilité
- **Date / auteur** : 10/12/2026, Claude (prototype bronze)
- **Couche** : source → silver
- **Problème** : 942 noms d'orateurs s'écrivent « M. Erwan Balanant », avec une espace insécable (U+00A0) au lieu d'une espace normale, surtout dans les paragraphes à plusieurs orateurs.
- **Impact** : une extraction du genre qui cherche « M. » ou « Mme » suivi d'une espace normale classerait mal ces orateurs, alors que le genre est l'axe central du sujet (D09).
- **Solution / contournement** : en silver, remplacer U+00A0 par une espace (`StringReplacer`) avant de déduire la civilité.
- **Statut** : à implémenter (`fme/02_silver.fmw`)
- **Liens** : D09, DIF-01.

### DIF-14 — Identifiant d'acteur fictif `PA0`
- **Date / auteur** : 10/12/2026, Claude (prototype bronze)
- **Couche** : source → silver
- **Problème** : 603 paragraphes ont `id_acteur="PA0"`, une valeur bouche-trou qui ne désigne personne (392 avec un seul orateur, 211 avec plusieurs).
- **Impact** : fausse clé étrangère vers DEPUTE.
- **Solution / contournement** : traiter `PA0` comme vide et retrouver l'acteur par `orateur/id` (préfixé `PA`), sinon membre inconnu.
- **Statut** : à implémenter (`fme/02_silver.fmw`)
- **Liens** : DIF-06.

### DIF-15 — `ordre_absolu_seance` n'est pas unique
- **Date / auteur** : 10/12/2026, Claude (prototype bronze)
- **Couche** : source → gold
- **Problème** : 14 paires (séance, `ordre_absolu_seance`) sont en double. La clé fiable d'un paragraphe est (séance, `id_syceron`).
- **Impact** : la règle « interrompu = orateur précédent » (DIF-09) devient ambiguë sur ces paires.
- **Solution / contournement** : trier sur `ordre_absolu_seance` **puis** `id_syceron`.
- **Statut** : contourné (règle de tri)
- **Liens** : DIF-09.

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

### DIF-33 — Propagation de l'orateur interrompu sur interruptions consécutives dans FME (`F_INTERRUPTION`)
- **Date / auteur** : 11/12/2026, Nicolas et assistant (conception `03_gold.fmw`)
- **Couche** : gold (FME)
- **Problème** : dans `AttributeManager` avec *Adjacent Feature Attributes*, `feature[-1]` lit les attributs **entrants** de la feature précédente, et non une variable mise à jour au fil du flux. Dès que deux interruptions se suivent (ou qu'une interruption collective possède plusieurs orateurs `rang = 0, 1, 2` selon D32), `feature[-1]` pointe vers l'interruption précédente au lieu de l'orateur `PAROLE` interrompu.
- **Impact** : mauvais `depute_interrompu_id` pour le 2e interrupteur d'une interruption collective ou lors de répliques successives.
- **Solution / contournement** : configurer *Number of Prior Features = 10* dans `AM_INTERROMPU` et tester en cascade `feature[-1]` à `feature[-10]` pour retenir le premier prédécesseur de même `uid_compte_rendu` dont `code_grammaire` ne commence pas par `INTERRUPTION` (tri préalable `Sorter` sur `uid_compte_rendu`, `ordre_absolu_seance`, `id_syceron`, `rang`). Si le profilage montrait plus de 10 interruptions consécutives, basculer vers `InlineQuerier`/`SQLExecutor` (justifiable au titre de D26).
- **Statut** : contourné (à vérifier à l'exécution sur `silver.sqlite`)
- **Mise à jour 14/12/2026 (Thibault + assistant)** : **hypothèse infirmée à l'exécution**. Dans `AttributeManager`, `feature[-1].x` renvoie la valeur **déjà calculée** de `x` pour la feature précédente. Un seul attribut `locuteur`, recopié de `feature[-1].locuteur` sur les interruptions, propage donc l'orateur à travers n'importe quelle suite d'interruptions, sans cascade de 10 tests. Vérifié sur le silver complet : 78 428 interruptions sur 78 428 identiques au recalcul SQL. **Statut : résolu.**
- **Liens** : D26, D32, D39, DIF-09, DIF-15, `fme/guide_fme.md` §3.4.

### DIF-34 — Gestion des cas `MOC` et `PO0` pour `a_vote_comme_groupe` (`F_VOTE`)
- **Date / auteur** : 11/12/2026, Nicolas et assistant (conception `03_gold.fmw`)
- **Couche** : gold
- **Problème** : l'alignement avec la position majoritaire du groupe est faussé dans les motions de censure (`MOC`, où `positionMajoritaire` vaut « pour » pour tous les groupes, DIF-04), impossible sur les scrutins/blocs à `organeRef = 'PO0'` (DIF-26), et non pertinent pour les non-votants/abstentions (D36).
- **Impact** : risque d'inclure de faux `0` ou `1` au dénominateur du taux de discipline dans le tableau de bord.
- **Solution / contournement** : aiguillage explicite dans `TF_VOTE_ALIGNEMENT` / `AM_F_VOTE` pour affecter `NULL` (`<null>`) à `a_vote_comme_groupe` dès que `code_type_vote = 'MOC'`, `organe_ref = 'PO0'`, `position_majoritaire` est vide/NULL, ou `position IN ('nonVotants', 'abstentions')`.
- **Statut** : résolu (spécifié pour `03_gold.fmw`)
- **Liens** : D36, DIF-04, DIF-26, `fme/guide_fme.md` §3.4.

## FME et outillage

### DIF-10 — Volume décompressé au-dessus de 500 Mo
- **Date / auteur** : 18/11/2026, binôme
- **Couche** : FME
- **Problème** : 93 Mo compressés, environ 560 Mo décompressés (665 XML, 9 969 JSON).
- **Impact** : dépassement de la limite visée et lectures longues.
- **Solution / contournement** : lecture directe dans les zip par les readers FME. **Piège rencontré le 10/12/2026** : avec le zip seul comme dataset, le reader XML échoue (« unable to open primary document entity …debats_syseron.xml.zip_0 »). À cause de la double extension `.xml.zip`, FME prend l'archive pour **un seul XML compressé** (comme un `.gz`). Solution : viser les fichiers à l'intérieur, `$(FME_MF_DIR)..\data\raw\debats_syseron.xml.zip\xml\compteRendu\*.xml`. Vérifié avec `fme.exe` sur un reader minimal : 665 comptes rendus lus. Le JSON n'a pas ce problème (9 969 scrutins lus avec le zip seul ou avec `…\Scrutins.json.zip\json\*.json`). Extraire les zip aurait ajouté environ 560 Mo sur disque.
- **Statut** : résolu
- **Liens** : D07.

### DIF-16 — La base bronze pèse plus de 500 Mo
- **Date / auteur** : 10/12/2026, Claude (prototype bronze)
- **Couche** : bronze
- **Problème** : `bronze.sqlite` produite par le prototype pèse **526 Mo**, surtout à cause du texte intégral des 363 589 paragraphes et des 1,47 million de votants.
- **Impact** : si la limite de 500 Mo vise aussi les bases produites, le bronze la dépasse.
- **Solution / contournement** : à décider selon la fiche (la limite porte-t-elle sur les sources ou sur les bases ?). Pistes : ne pas garder en bronze les paragraphes sans orateur, ou garder le texte seulement pour les paragraphes utiles.
- **Résultat (11/12/2026)** : bronze complet FME = 445 Mo (texte intégral) + 44 Mo de rejets, puis moins de 1 Mo après DIF-25 : sous les 500 Mo.
- **Statut** : résolu
- **Liens** : D07, DIF-10.

### DIF-17 — Petits pièges de saisie dans Workbench
- **Date / auteur** : 10/12/2026, Adrien et Claude (premier essai de `01_bronze.fmw`)
- **Couche** : FME
- **Problème** : (1) une valeur saisie `fme_basename` est prise comme **texte constant** (il faut `@Value(fme_basename)`, et un point tapé en trop après la parenthèse se retrouve dans la donnée) ; (2) dans FME 2026, le format `%S` de `@DateTimeFormat` **inclut les fractions de seconde** ; (3) choisir un fichier avec le navigateur de Workbench enregistre un **chemin absolu** (propre à la machine).
- **Impact** : métadonnées d'ingestion fausses, workspace qui ne tourne pas chez l'autre membre du binôme.
- **Solution / contournement** : `@Value(...)` pour lire un attribut ; `@Left(@DateTimeFormat(@DateTimeNow(),%Y-%m-%dT%H:%M:%S),19)` ; chemins saisis à la main sous la forme `$(FME_MF_DIR)..\data\...`. Détecté en exécutant le workspace avec `fme.exe` et en lisant la base produite (skill `fmw`).
- **Statut** : résolu
- **Liens** : D28, `fme/guide_fme.md` (réglages communs).

### DIF-18 — L'aplatissement XML de FME perd le texte des interventions
- **Date / auteur** : 10/12/2026, Adrien et Claude (reader XML de `01_bronze.fmw`)
- **Couche** : FME (bronze)
- **Problème** : `<texte>` mêle du texte et des balises (`<br/>`, `<italique>`, `<exposant>`). Avec *Enable Flattening*, FME produit `texte.italique`, `texte.br{}`, `texte.stime`, mais **aucun attribut avec la phrase prononcée**. Autre effet de l'aplatissement : un orateur seul donne `orateurs.orateur.nom`, plusieurs donnent une liste `orateurs.orateur{}.nom`.
- **Impact** : sans le texte, pas de nombre de mots (mesure de F_INTERVENTION) ; deux formes d'attributs pour les orateurs.
- **Solution / contournement** : (1) `texte` extrait de `xml_fragment` (XML brut du paragraphe, fourni par le reader) par expression régulière ; (2) `orateur` lu comme élément à part entière (*Elements to Match*), rattaché à son paragraphe par `xml_parent_id` = `xml_id`. Diagnostic fait avec `fme.exe` et `@Log()` sur un fichier de mapping minimal. Le contrat bronze est adapté à FME, et non l'inverse. Construit par fichier avec le skill `fmw` et vérifié par `fme.exe` sur les 665 fichiers : comptages identiques au prototype, les 330 393 orateurs rattachés à leur paragraphe, texte identique au prototype une fois les entités XML décodées. Deux défauts mis au jour au passage : `&amp;` dans 1 173 textes ; 4 `<orateur>` (présidents) hors de tout paragraphe.
- **Statut** : résolu (contrat adapté)
- **Liens** : D26, `fme/guide_fme.md` §1.3, DIF-12.

### DIF-19 — Workspace illisible : l'aplatissement XML expose des centaines d'attributs
- **Date / auteur** : 11/12/2026, Adrien (constat dans Workbench) et Claude
- **Couche** : FME (bronze)
- **Problème** : avec *Enable Flattening*, le reader XML expose **tout** ce qu'il trouve sous l'élément lu : **308 attributs** pour `metadonnees` (presque tous issus du sommaire de la séance, `sommaire.sommaire1{}.para`…) et **52** pour `paragraphe`. Les `AttributeManager` en aval affichent les mêmes listes, et le canevas devient illisible ; on ne voit plus ce qui est réellement utilisé.
- **Impact** : workspace impossible à relire ou à présenter ; risque d'erreur à la configuration ; perte de temps pour le binôme.
- **Solution / contournement** : réduire le **schéma exposé** de chaque feature type XML aux seuls attributs utilisés (6 pour `metadonnees`, environ 16 pour `paragraphe`), dans les deux parties du `.fmw` (attributs exposés du reader). Les attributs non exposés ne sont plus affichés, et les colonnes écrites ne changent pas (elles sont fixées par les tables du writer). Grille de mise en page (source → `AM_…` → table) et boîtes repliées.
- **Piège découvert en corrigeant (11/12/2026)** : les tables du writer sont en définition d'attributs **automatique**. À chaque enregistrement, Workbench leur donne comme colonnes **tous les attributs exposés en amont**. Après un simple enregistrement, `B_SEANCE` est passée à **310 colonnes** (le sommaire) et `B_PARAGRAPHE` à 54 (dont `xml_fragment`, le XML brut). D'où trois règles : (1) n'exposer que les attributs utiles ; (2) supprimer explicitement dans chaque `AM_…` les attributs techniques (`fme_basename`, `xml_fragment`) ; (3) contrôler les colonnes après chaque enregistrement (`fmw_inspect` ou `pragma table_info`).
- **Résultat** : `metadonnees` passe de 308 attributs exposés à 6, `paragraphe` de 52 à 13 ; exécution complète vérifiée par `fme.exe` : comptages inchangés et colonnes exactement conformes au contrat ; bronze à 272 Mo.
- **Statut** : résolu
- **Liens** : DIF-18, D28, `fme/guide_fme.md` §1.3.

### DIF-20 — JSON : `[*]` sur un objet fabrique de faux votants ; blocs vides rejetés
- **Date / auteur** : 11/12/2026, Claude (branche JSON de `01_bronze.fmw`)
- **Couche** : FME (bronze)
- **Problème** : (1) dans un `JSONFragmenter`, la requête `["votant"][*]` appliquée à un `votant` **objet** (41 880 cas) parcourt ses **champs** et produit 5 fausses features (`acteurRef`, `mandatRef`…) au lieu d'un votant ; (2) les blocs de position vides (`"contres": null`) sont **rejetés**, et un port `<REJECTED>` non relié arrête la traduction ; (3) en lecture *All Levels*, le lecteur JSON expose environ 90 attributs de listes imbriquées, illisibles.
- **Impact** : votants faux ou manquants (question 3), traduction interrompue, canevas illisible.
- **Solution / contournement** : lecteur en *One Level* (un seul attribut JSON `scrutin`), découpage en cascade groupe → position → votant par `JSONFragmenter`, puis aiguillage `TF_FORMAT_VOTANT` sur `json_type` (objet ou liste), qui est la **règle visible** du défaut ; le port `<REJECTED>` de `JF_VOTANT` est relié au `TestFilter`, et les blocs vides partent vers `<UNFILTERED>`. Mis au point sur des fichiers de mapping de test, qui ont eux-mêmes posé deux pièges : l'ordre des factories, et le fait qu'une feature n'est consommée qu'une fois, d'où les « Splitter ». Vérifié sur 11 scrutins : 0 écart avec le prototype.
- **Statut** : résolu (exécution complète à faire par Adrien)
- **Liens** : défaut « votant objet » (CLAUDE.md §5), DIF-02, `fme/guide_fme.md` §1.2.

### DIF-21 — JSON extraits dans `data/raw/`
- **Date / auteur** : 11/12/2026, Adrien (extraction) et Claude (constat)
- **Couche** : organisation
- **Problème** : `Scrutins.json.zip` a été extrait dans `data/raw/Scrutins.json/` (9 969 fichiers, environ 200 Mo). Or `data/raw/` ne doit jamais être modifié, et le dossier n'était pas ignoré par git (risque de commit massif). Le reader JSON pointait alors vers **un seul** fichier extrait, avec un chemin absolu.
- **Impact** : risque de pousser 200 Mo sur GitHub ; contradiction avec D07 (lecture dans le zip, validée pour le JSON le 10/12).
- **Solution / contournement** : dossier ajouté au `.gitignore` (fichiers non touchés) ; reader JSON remis sur le zip, avec un chemin relatif. L'extraction n'est pas nécessaire (seul le XML posait problème, à cause du nom en `.xml.zip`, DIF-10). Le dossier extrait peut être supprimé.
- **Statut** : contourné (suppression du dossier laissée à Adrien)
- **Liens** : D07, DIF-10.

### DIF-22 — Rejets non journalisés et perte silencieuse
- **Date / auteur** : 11/12/2026, Adrien (exigence « aucune erreur silencieuse ») et Claude
- **Couche** : FME (bronze)
- **Problème** : dans `01_bronze.fmw`, (1) les blocs de position vides du JSON partaient vers le port `<UNFILTERED>` non relié du `TestFilter` et **disparaissaient sans trace** (hors avertissements du log) ; (2) les autres rejets des `JSONFragmenter` **arrêtaient** la traduction sans être enregistrés.
- **Impact** : impossible de prouver qu'aucune donnée n'est perdue ; un rejet inattendu bloquerait tout le chargement.
- **Solution / contournement** : base dédiée **`data/bronze/bronze_rejets.sqlite`** (second writer), table `REJET_BRONZE` (`etape`, `niveau`, `motif`, `json_type`, `scrutin_uid`, `organe_ref`, `position`, `source_fichier`, `date_chargement`). **Tous** les ports de rejet y sont reliés : `AM_REJET_JSON` (rejets des `JSONFragmenter`, niveau `erreur`) et `AM_REJET_VIDE` (`<UNFILTERED>` du `TestFilter`, niveau `info`). Règle : **aucun port `<REJECTED>` ni `<UNFILTERED>` non relié** dans les workspaces. Sur 11 scrutins : 367 blocs vides tracés, 0 erreur.
- **Statut** : résolu
- **Liens** : D30, DIF-20, `fme/guide_fme.md` §1.4.

### DIF-23 — Un enregistrement dans Workbench a cassé la branche JSON (et c'est la base des rejets qui l'a révélé)
- **Date / auteur** : 11/12/2026, Claude (constat après l'enregistrement de 13:59)
- **Couche** : FME (bronze)
- **Problème** : à l'enregistrement, Workbench (1) a recopié en clair les requêtes JSON que j'avais stockées non encodées en partie 1, donnant `EXPLODE_QUERY { "json["ventilationVotes"]…" }`, une chaîne coupée au premier guillemet : **`JF_GROUPE` rejetait 100 % des scrutins** (`NO_RESULT`), donc ni groupe ni votant ; (2) a retiré de `B_SCRUTIN` les colonnes `uid`, `numero` et `titre` (laissées en NO_OP sur des attributs que Workbench ne connaît pas, car produits dynamiquement par le `JSONFragmenter`) ; (3) a ajouté `fme_rejection_code` à `B_VOTANT`.
- **Impact** : bronze JSON vide ou incomplet, sans erreur visible (les rejets arrêtaient seulement la branche…). **Détecté au premier test de la base des rejets** : 11 lignes `erreur NO_RESULT`.
- **Solution / contournement** : requêtes **encodées FME** en partie 1 (`json<openbracket><quote>…`), comme le fait Workbench lui-même ; dans les `AM_…` du JSON, chaque colonne est **créée explicitement** (`SET_TO @Value(champ)`), si bien que les champs aplatis ne sont jamais exposés (ce qui répond aussi à « limiter les champs inutiles ») ; `REMOVE fme_rejection_code`. Revérifié : 0 écart avec le prototype.
- **Statut** : résolu ; **règle** : après chaque enregistrement Workbench, `fmw_inspect --check`, contrôle des `SQLITE3_*_DEF` et test sur un échantillon.
- **Liens** : DIF-19, DIF-22, skill `fmw` (pièges connus).

### DIF-24 — Points rouges « Specified attribute does not exist » sur les AM du JSON
- **Date / auteur** : 11/12/2026, Adrien (constat dans Workbench) et Claude
- **Couche** : FME (bronze)
- **Problème** : `AM_SCRUTIN`, `AM_GROUPE`, `AM_VOTANT_OBJET`, `AM_VOTANT_LISTE`, `AM_REJET_JSON` et `AM_REJET_VIDE` affichent un indicateur d'erreur : chaque `@Value(uid)`, `@Value(organeRef)`… vise un attribut que Workbench **ne connaît pas**, car il est produit dynamiquement par l'aplatissement du `JSONFragmenter` et non déclaré. À l'exécution, tout fonctionnait (0 écart avec le prototype) : erreur **de conception** dans Workbench, pas de données.
- **Impact** : workspace présenté avec des erreurs apparentes ; impossible de distinguer une vraie erreur d'un faux positif.
- **Solution / contournement** : déclarer les champs produits dans le paramètre **`NEW_ATTRIBUTES`** (« Attributes to Expose ») de chaque `JSONFragmenter`, au format du corrigé du cours (`nom type nom type…`). Conséquence prévue : ces champs étant désormais connus, ils traverseraient les `AM_…` jusqu'au writer automatique (DIF-19). Chaque `AM_…` les **supprime donc explicitement** (`REMOVE`) après les avoir copiés vers les colonnes du contrat. Testé : 0 écart, colonnes inchangées, rejets inchangés. **Second essai nécessaire** : à la réouverture, Workbench n'avait pas recalculé l'exposition à partir de `NEW_ATTRIBUTES` (transformer marqué `PARMS_EDITED="false"`), et les points rouges restaient (message « Incomplete Transformers » à l'exécution). Les champs ont donc aussi été inscrits dans la liste des attributs exposés du transformer (`XFORM_ATTR`, comme dans le corrigé du cours), avec `PARMS_EDITED="true"`.
- **Statut** : résolu (à confirmer à la réouverture dans Workbench)
- **Liens** : DIF-19, DIF-23, skill `fmw`.

### DIF-25 — 325 000 « rejets » et 650 000 avertissements qui n'étaient pas des erreurs
- **Date / auteur** : 11/12/2026, Adrien (exécution complète : 17 min 30 s, 649 484 avertissements, 324 742 lignes dans `REJET_BRONZE`) et Claude
- **Couche** : FME (bronze)
- **Problème** : chaque bloc de position vide du JSON (`"contres": null` quand personne n'a voté contre dans le groupe) était lu par `JF_VOTANT`, qui émettait 2 avertissements et un rejet, ensuite tracé en `info`. 324 742 blocs. Le log devenait illisible (un vrai avertissement y serait noyé) et la base des rejets était encombrée.
- **Impact** : bruit massif ; risque de manquer une vraie anomalie ; exécution plus lente.
- **Analyse** : ces blocs ne sont **pas des défauts de données à traiter en silver**, mais une absence normale (aucun vote dans cette position). Ils relèvent donc du bronze.
- **Solution / contournement** : filtre `TF_BLOC_VIDE` (`json_type = object`) **avant** `JF_VOTANT` ; les blocs vides sont écartés sans être lus. La complétude est prouvée autrement, par **rapprochement** : pour chaque position, le nombre de votants listés égale la somme des décomptes officiels des groupes (632 714 pour, 719 743 contre, 88 311 abstentions, 25 654 non-votants : égalité exacte). `AM_REJET_VIDE` (ni objet ni liste) passe au niveau `erreur`, puisque le cas ne doit plus se produire ; « Always Create Tables » sur le writer des rejets, pour qu'une table vide (0 rejet) remplace l'ancienne au lieu de la laisser en place. Testé : 0 avertissement, 0 rejet, votants identiques.
- **Statut** : résolu
- **Liens** : D33, DIF-22, `scripts/sql/recette_bronze.sql`.

### DIF-26 — Identifiant de groupe fictif `PO0` dans 12 scrutins
- **Date / auteur** : 11/12/2026, Claude (maquette du gold : `F_VOTE` avait 20 000 lignes de trop)
- **Couche** : source → silver/gold
- **Problème** : dans 12 scrutins, les 12 blocs de groupe ont tous `organeRef = "PO0"` au lieu du vrai identifiant `PO…`. Les votants de ces scrutins ne peuvent pas être rattachés à leur bloc, ni comparés à la position majoritaire de leur groupe. Une jointure naïve sur (scrutin, organe) multiplie les lignes par 12.
- **Impact** : doublons dans `F_VOTE` ; « a voté comme son groupe » faux pour ces scrutins.
- **Solution / contournement** : en silver/gold, ne joindre que les blocs uniques par (scrutin, organe) ; « a voté comme son groupe » = NULL pour ces 12 scrutins (participation conservée). Exclus aussi du rapprochement de la recette bronze.
- **Mesure précise (Thibault et Claude, préparation du silver)** : 146 blocs `PO0` dans 14 scrutins : les 12 blocs de 12 scrutins (dont 11 le 02/12/2024), plus un bloc isolé dans 2 autres scrutins (07/04/2025 et 16/04/2026) ; 1 916 votants concernés.
- **Traitement silver** : blocs `PO0` écartés de la jointure votant → bloc ; leurs votants gardés avec `vote_comme_groupe` vide et une trace dans `REJET` (`GROUPE_PO0`), voir `fme/guide_fme.md` §2.7.
- **Statut** : contourné (règle silver décrite)
- **Liens** : défaut §5, DIF-04, `dashboard/maquette_gold.py`.

### DIF-27 — Le DDL collé dans le writer SQLite ne s'exécute pas
- **Date / auteur** : 11/12/2026, Thibault et Claude (`02_silver.fmw`)
- **Couche** : FME (silver)
- **Problème** : le DDL (`ddl_source.sql`) collé dans *SQL To Run Before Write* échouait : (1) sans délimiteur, FME envoie tout le script comme **une seule instruction** (« No query delimiter specified ») ; (2) avec le délimiteur, le `--` du commentaire de tête perdait un caractère (`- ====…`, « near "-": syntax error »). Les tables n'étaient pas créées, et l'écriture de `GROUPE` en *Use Existing* échouait (« no such table: GROUPE »).
- **Impact** : pas de base silver, donc pas de clés étrangères.
- **Solution / contournement** : première ligne **`FME_SQL_DELIMITER ;`**, et une version **sans commentaires** du DDL dans le writer. `scripts/sql/ddl_source.sql` reste la version commentée (livrable) : **toute modification du DDL doit être reportée dans le writer**. Vérifié avec `fme.exe` sur deux exécutions successives : 7 tables, 6 clés étrangères, 12 groupes.
- **Statut** : résolu
- **Liens** : D21, D26, `fme/guide_fme.md` §2.0.

### DIF-28 — Construire la branche INTERVENTION par fichier : cinq pièges FME
- **Date / auteur** : 11/12/2026, Thibault et Claude (`02_silver.fmw`)
- **Couche** : FME (silver)
- **Problème** : la branche INTERVENTION (fusion des interventions coupées par lecture de la feature précédente) a échoué silencieusement de cinq façons, mises au jour par `fme.exe` sur une mini base bronze de deux séances :
  1. **valeurs nulles** : dans un `@Evaluate`, un attribut nul ou absent rend tout le résultat nul (`roledebat` vide, `feature[-1]` pour la première feature), et l'absence se propage d'une feature à l'autre par la mémoire de la feature précédente : tous les `id_intervention` étaient vides, et l'`Aggregator` fusionnait les 330 393 orateurs en **une seule** intervention ;
  2. **guillemets** : une expression `@Evaluate("…" … "…")` qui commence et finit par un guillemet les perd avant l'évaluation ;
  3. **duplication** : un port relié à deux transformers n'est pas dupliqué automatiquement dans la partie exécutable ; le premier consommateur prend tout (DEPUTE et SEANCE n'étaient plus écrites) ;
  4. **ordre** : les définitions de la partie exécutable sont parcourues dans l'ordre du fichier ;
  5. **référence d'attribut** : le `TextDecoder` décodait le texte littéral `@Value(texte)`.
- **Impact** : aucune intervention écrite, ou une seule ; tables DEPUTE et SEANCE vides.
- **Solution / contournement** : copies « sûres » `#@Value(x)` (jamais nulles) et choix « précédent ou propre » par expression régulière au lieu de `@Evaluate` ; `@Evaluate((…))` ; duplication explicite des ports à deux destinations ; définitions rangées dans l'ordre du flux ; référence écrite comme Workbench (`@EvaluateExpression(…)`). Le `TestFilter` est abandonné : parole et interruptions restent dans le même flux, les interruptions étant « transparentes » pour la mémoire de la fusion. Formats des paramètres lus dans les définitions officielles des transformers (`C:\Program Files\FME\transformers.db`). Résultat vérifié : 319 285 interventions, 9 563 recollées, 0 clé étrangère violée.
- **Statut** : résolu (Workbench doit réenregistrer le fichier, ce qui régénère proprement la partie exécutable)
- **Liens** : D26, D28, D32, DIF-05, DIF-12, `fme/guide_fme.md` §2.4.

### DIF-29 — `orateur/id` vaut `0` ou un nombre négatif
- **Date / auteur** : 11/12/2026, Claude (préparation du silver)
- **Couche** : source → silver
- **Problème** : `orateur/id` vaut `0` dans 2 393 cas (orateurs collectifs : « Un député du groupe RN », « Plusieurs députés… ») et est négatif dans 318 cas (personnes extérieures : `-125869` pour François Bayrou, personnes auditionnées).
- **Impact** : `PA0` ou `PA-125869` seraient de fausses clés.
- **Solution / contournement** : `0` traité comme vide (repli sur `id_acteur`, sinon membre inconnu, règle `ORATEUR_SANS_IDENTIFIANT`) ; les identifiants négatifs ne correspondent à aucun député du CSV et tombent en membre inconnu (`ORATEUR_HORS_CSV`).
- **Statut** : résolu
- **Liens** : DIF-06, DIF-14.
### DIF-31 — Bronze FME : certaines colonnes stockées en entier malgré le contrat « tout en texte »
- **Date / auteur** : 11/12/2026, Claude (maquette du gold lue sur le bronze FME)
- **Couche** : bronze → silver
- **Problème** : `B_DEPUTE.identifiant`, `B_SEANCE.date_seance` et `B_PARAGRAPHE.id_syceron` sont stockés en **INTEGER** : le schéma scanné par FME les a typés comme nombres (`uint32`, `xml_decimal`), même si la colonne du writer est déclarée `varchar`. SQLite garde alors l'entier.
- **Impact** : une conversion « texte » naïve casse (ex. `date_seance[:14]` sur un entier) ; préfixe `PA` à concaténer sur un nombre.
- **Solution / contournement** : en silver, conversion explicite en texte avant tout traitement de chaîne (préfixe `PA`, date). Constat rangé dans les « nombres stockés en texte / types » de CLAUDE.md §5.
- **Statut** : contourné (règle silver)
- **Liens** : DIF-17, défaut « Nombres stockés en texte ».

### DIF-30 — Workbench vide les clés de jointure des FeatureMerger configurés par fichier

- **Date / auteur** : 11/12/2026, Thibault et Claude
- **Couche** : silver (`02_silver.fmw`)
- **Problème** : après enregistrement dans Workbench, l'exécution échoue immédiatement : `REFERENCEE_FIELDS clause is required`. Dans la partie 1, les `JOIN_KEYS` de `FM_ORATEUR`, `FM_DEPUTE` et `FM_SEANCE` avaient été écrites par script avec des espaces encodées (`<space>`) ; Workbench ne les reconnaît pas et régénère la partie 2 avec `REFERENCE_TABLE {  }` vide. Le `FeatureMerger` posé dans Workbench (espaces littérales) n'est pas touché.
- **Impact** : traduction arrêtée avant toute écriture (0 entité).
- **Solution / contournement** : `JOIN_KEYS` réécrites avec des espaces littérales en partie 1, `REFERENCE_TABLE` reconstruit en partie 2. Règle ajoutée : pour un paramètre « table » de Workbench, copier exactement la forme d'une instance enregistrée par Workbench, sans réencoder les séparateurs.
- **Statut** : résolu
- **Liens** : D28, DIF-28, `.claude/skills/fmw/SKILL.md` (pièges connus).

### DIF-32 — Quatre députés ont deux civilités dans les comptes rendus

- **Date / auteur** : 11/12/2026, Thibault et Claude
- **Couche** : silver (genre des députés, D09)
- **Problème** : la règle prévue (un couple député-civilité unique, `DuplicateFilter`) suppose une civilité par député. Sur le silver complet, 4 députés en ont deux, par erreur de saisie isolée : `PA722142` (179 « M. », 1 « Mme »), `PA793214` (159 / 5), `PA795228` (103 / 1), `PA795310` (171 / 2). Par ailleurs, 10 députés du CSV (et non 9) ne prennent jamais la parole hors présidence.
- **Impact** : avec la règle initiale, ces 4 députés auraient deux lignes, ou un genre tiré au hasard.
- **Solution / contournement** : **civilité majoritaire**. On compte les interventions par (député, civilité) avec un `Aggregator`, on trie par nombre décroissant (`Sorter`), puis on garde la première ligne de chaque député (`DuplicateFilter`). L'écart est massif dans les 4 cas (au moins 98 %), donc le choix est sûr.
- **Statut** : contourné
- **Liens** : D09, §5 de `CLAUDE.md` (défaut « Valeur »), `fme/guide_fme.md` §2.5.

### DIF-35 — Injection du membre inconnu (`id = 0`) dans les dimensions Gold
- **Date / auteur** : 11/12/2026, Nicolas et assistant (conception `03_gold.fmw`)
- **Couche** : gold (FME)
- **Problème** : `Counter` génère des clés de substitution à partir de `1`, alors que le contrat `scripts/sql/ddl_gold.sql` impose une ligne `0` (« inconnu ») dans `D_GROUPE`, `D_DEPUTE` et `D_DATE_HEURE` pour préserver l'intégrité référentielle des faits (orateurs collectifs/anciens députés, dates manquantes). De plus, un `FeatureJoiner` classique rejette ou écarte les clés absentes (`<UNJOINED_LEFT>`).
- **Impact** : violation des clés étrangères (`PRAGMA foreign_keys = ON`) ou perte des lignes d'orateurs/votants hors référentiel.
- **Solution / contournement** : un `Creator` dédié par dimension injecte exactement la ligne `id = 0` avant le writer ; côté faits, les `FeatureJoiner` utilisent un *Left Join* et chaque port `<UNJOINED_LEFT>` passe par un `AM_*_INCONNU` qui force explicitement la clé à `0`.
- **Mise à jour 14/12/2026** : en mode *Left*, le `FeatureJoiner` n'a pas de port `<UNJOINED_LEFT>`. Les lignes sans correspondance sortent par `JOINED`, sans les attributs de droite. La clé 0 est donc posée **dans l'`AM_F_*` final**, par une expression (valeur, ou `0` si absente). Les 15 `AM_*_INCONNU` deviennent inutiles. Clé de jointure nulle : voir DIF-38.
- **Statut** : résolu (spécifié pour `03_gold.fmw`)
- **Liens** : DIF-06, `scripts/sql/ddl_gold.sql`, `fme/guide_fme.md` §3.3–3.4.

### DIF-36 — Fuite d'attributs techniques et d'identifiants vers le writer Gold automatique
- **Date / auteur** : 11/12/2026, Nicolas et assistant (conception `03_gold.fmw`)
- **Couche** : FME (gold)
- **Problème** : en définition automatique dans Workbench, un writer SQLite ajoute à la table cible **tous** les attributs exposés en amont (DIF-19). Or en Gold, les jointures (`FeatureJoiner`) accumulent des clés naturelles (`id_acteur`, `uid_compte_rendu`, `scrutin_uid`, `date_seance`, `fme_*`) et `DEPUTE` ne doit surtout pas exposer `nom`, `prenom` ou `id_acteur` dans `D_DEPUTE` (pseudonymisation, `gold.sqlite` étant versionnée et rendue).
- **Impact** : rupture du schéma `scripts/sql/ddl_gold.sql` et risque d'exposition d'identifiants nominatifs.
- **Solution / contournement** : (1) restreindre les attributs exposés dès le reader SQLite Silver (ne pas exposer `nom`/`prenom`) ; (2) placer un `AttributeManager` final (`AM_D_*` / `AM_F_*`) avant chaque table du writer pour supprimer explicitement (`REMOVE`) tout attribut technique ou clé naturelle ; (3) vérifier les schémas `SQLITE3_*_DEF` avec `fmw_inspect.py --check` et `sqlite3` après chaque enregistrement Workbench.
- **Statut** : résolu (règle intégrée à la spec `03_gold.fmw`)
- **Liens** : DIF-19, DIF-23, skill `fmw`, `scripts/sql/ddl_gold.sql`, `fme/guide_fme.md` §3.

### DIF-37 — Croisement excessif des liens dans `03_gold.fmw` (lisibilité du schéma en étoile)
- **Date / auteur** : 13/12/2026, Nicolas (construction pratique de `03_gold.fmw`)
- **Couche** : FME (gold)
- **Problème** : dans un schéma en étoile, les dimensions partagées (`D_DEPUTE`, `D_DATE_HEURE`) alimentent simultanément plusieurs jointures sur les 3 branches de faits (`F_INTERVENTION`, `F_INTERRUPTION` avec rôle multiple, `F_VOTE`), ce qui provoque de nombreux croisements de liens sur le canevas FME Workbench et nuit à la lisibilité.
- **Impact** : canevas difficile à relire, à déboguer et à maintenir visuellement.
- **Solution / contournement** : création de **Tunnels** (objets `Junction` de FME Workbench) pour masquer et regrouper les trajets entre les dimensions et les jointures des faits en trajets discrets et lisibles (`Junction` / `Junction_2` pour `D_DEPUTE`, `Junction_3` / `Junction_4` pour `D_DATE_HEURE`). Attention toutefois à faire partir le tunnel `D_DEPUTE` **avant** la suppression d'`id_acteur` dans `AM_D_DEPUTE` (pour conserver la clé de jointure vers les faits tout en pseudonymisant la table écrite).
- **Statut** : résolu
- **Liens** : D38, `fme/guide_fme.md` §3.3.

### DIF-38 — `03_gold.fmw` ne tournait pas : contrat silver supposé, partie exécutée vide, clés nulles rejetées
- **Date / auteur** : 14/12/2026, Thibault + assistant
- **Couche** : FME (gold)
- **Problème** : le `03_gold.fmw` du 13/12 n'écrivait rien (2 lignes dans `D_GROUPE`), pour trois raisons.
  1. **Contrat** : il avait été conçu sur le contrat *supposé* de D37 (`id_acteur`, `groupe_abrege`, `uid_compte_rendu`, `scrutin_uid`, `acteur_ref`, `position` « pours »…), alors que le silver livré emploie `id_depute`, `id_groupe`/`libelle`, `id_seance`, `id_scrutin`, positions « pour/contre/abstention/non-votant », et calcule déjà `est_interruption`, `est_presidence`, `a_vote` et `vote_comme_groupe`.
  2. **Partie exécutée incohérente** : la partie 2 (celle que lit `fme.exe`) n'avait aucune clé dans les 13 `FeatureJoiner` (`JOIN_KEYS { }`), aucun test dans les 3 `TestFilter`, pas de règle dans `AM_INTERROMPU`, et les tables des `AttributeManager` avaient leurs colonnes dans le désordre (`ATTR_ACTION  groupe_id int64 SET_TO 0` au lieu de *entrée, sortie, valeur, type, action*). La traduction échouait dès `AM_GROUPE_0` (« Valid actions are SET_TO | REMOVE | COPY | RENAME »).
  3. **Clés nulles** : une fois corrigé, un `FeatureJoiner` *Left* **rejette** les features dont la clé est nulle (`fme_rejection_code = MISSING_LEFT_KEY`), au lieu de les laisser passer sans correspondance : 30 631 orateurs et 87 684 votants hors CSV, plus 45 scrutins sans séance.
- **Impact** : aucune table de faits ; tableau de bord toujours branché sur la maquette.
- **Solution / contournement** : workspace reconstruit par fichier (skill `fmw`, parties 1 et 2 régénérées ensemble) sur le contrat réel, avec un graphe simplifié (D39). Les règles du silver sont reprises telles quelles. Les jointures nulles reçoivent une **clé de repli** `aucun` (`cle_depute`, `cle_seance`), qui ne correspond à rien : la ligne passe donc sans correspondance et devient le membre inconnu (0). Vérifié : traduction sans avertissement, recette 25/25, résultat identique sur deux exécutions.
- **Statut** : résolu
- **Liens** : D37, D39, DIF-33, DIF-35, `fme/guide_fme.md` §3, `scripts/sql/recette_gold.sql`.

### DIF-39 — `00_pipeline.fmw` ne pouvait pas enchaîner les couches
- **Date / auteur** : 14/12/2026, Thibault + assistant
- **Couche** : FME (orchestrateur)
- **Problème** : l'orchestrateur posé le 11/12 ne couvrait que le bronze, et ne tournait pas :
  - le `WorkspaceRunner` n'attendait pas la fin de `01_bronze` (*Wait for Job to Complete* = No), donc la recette aurait lu un bronze en cours d'écriture ;
  - le `Tester` était vide, et sa sortie « réussi » menait au `Terminator` ;
  - l'échec d'une couche n'était pas traité ;
  - l'`AttributeManager` et le writer n'étaient pas configurés (le writer n'avait aucune base de sortie, d'où un arrêt immédiat) ;
  - la recette embarquée était périmée ;
  - les chemins passés à la couche dépendaient du dossier de lancement.

  Trois pièges sont apparus pendant la reconstruction :
  1. le `;` d'une chaîne SQL (`group_concat(…, ' ; ')`) est pris pour le délimiteur `FME_SQL_DELIMITER` et coupe la requête ;
  2. le message d'un `Terminator` n'évalue pas `@Value()` ;
  3. la macro `$(FME_MF_DIR_USERTYPED)` encodée (`<dollar><openparen>…`) dans le SQL n'est pas résolue (« unable to open database »).
- **Impact** : pas d'exécution de bout en bout, exigée par D35.
- **Solution / contournement** : orchestrateur reconstruit par fichier (19 transformers, guide §6) :
  - trois étapes `WorkspaceRunner` (*Wait* = Yes, sans paramètre transmis) → recette en une ligne (`nb_controles`, `nb_ko`, `ko`) → `Tester` `nb_ko = 0` → ligne dans `data/execution.sqlite` ;
  - deux `Terminator` par couche (échec de la couche, recette KO), avec des messages fixes qui renvoient au script de recette ;
  - séparateur ` | ` dans le SQL, et macro de chemin laissée en clair.

  Vérifications :
  - variante rapide (recettes seules) : chemin normal correct, et arrêt correct sur une recette rendue fausse à dessein ;
  - exécution complète en 69 min (bronze 25 min, silver 26 min, gold 7 min), 0 avertissement, recettes 14/14, 22/22 et 25/25 ;
  - le gold produit est identique, ligne à ligne, à celui validé le matin.
- **Statut** : résolu (reste l'enregistrement dans Workbench)
- **Liens** : D35, DIF-38, `fme/guide_fme.md` §6.

### DIF-40 — Le journal `EXECUTION` ne gardait que les exécutions entièrement réussies
- **Date / auteur** : 17/12/2026, Thibault + assistant (signalé par la relecture d'Adrien)
- **Couche** : FME (orchestrateur)
- **Problème** :
  - les branches d'échec (couche en échec, recette KO) menaient directement à six `Terminator`, sans passer par le writer : un échec n'apparaissait que dans le log FME ;
  - le writer SQLite valide ses écritures par lots de 500 ou en fin de traduction ; un `Terminator` déclenché au milieu de la chaîne interrompt la traduction avant la validation, et les lignes « ok » déjà envoyées (par exemple « bronze ok » avant un échec du silver) sont annulées.

  En pratique, la table ne contenait que des lancements entièrement réussis.

  Un piège est apparu pendant la correction : dans la partie 2 d'un `.fmw`, une feature ne descend que vers les factories **écrites après** celle qui l'émet. Placés après le writer, les `AttributeManager` « ko » ne lui transmettaient rien, et FME signalait seulement « Features not written ».
- **Impact** : la traçabilité des échecs exigée par le journal d'exécution n'était pas assurée.
- **Solution / contournement** (D40) :
  - chaque branche d'échec passe par un `AttributeManager` (`KO_<COUCHE>_ECHEC`, `KO_<COUCHE>_RECETTE`, avec `statut = ko` et un message) vers la table `EXECUTION` ;
  - le writer est remplacé par un `FeatureWriter` (`ECRIRE_EXECUTION`, posé dans Workbench), qui valide ses écritures avant de ressortir les lignes ;
  - un seul test (`TEST_KO`, `statut = ko`) suivi d'un seul `Terminator` (`STOP_PIPELINE`), placé **après** l'écriture, remplace les six `Terminator`.

  Vérification : trois scénarios d'échec provoqués sur des copies temporaires (couche remplacée par un workspace vide ou introuvable, recette forcée en échec) :
  1. bronze en échec : une ligne `bronze ko` ;
  2. bronze ok puis silver en échec : `bronze ok` **conservée**, plus `silver ko` ;
  3. recette silver KO : `bronze ok`, plus `silver ko` (22 contrôles).

  Dans les trois cas, le code de sortie vaut 1 et le message de `STOP_PIPELINE` s'affiche. Le message `ko` d'une couche en échec reste fixe (« 0x_….fmw a échoué : voir fme/0x_….log ») : `_failure_message` recopie toute la trace FME et n'est pas lisible dans une table.
- **Statut** : résolu ; exécution complète réussie le 17/12/2026 (voir DIF-41)
- **Liens** : D35, D40, DIF-39, `fme/guide_fme.md` §6, rapport §4.5.

### DIF-41 — Chaîne complète en échec faute d'espace disque dans le dossier temporaire de FME
- **Date / auteur** : 17/12/2026, Thibault + assistant
- **Couche** : FME (bronze, via l'orchestrateur)
- **Problème** : le premier lancement complet de `00_pipeline.fmw` version D40 (17/12, 10 h 03) a échoué après 13 min. FME annonçait au démarrage 3,13 Go libres dans son dossier temporaire (`%TEMP%`), où il décompresse `Scrutins.json.zip` : l'extraction s'est arrêtée en route et 8 485 fichiers JSON sur 9 969 étaient « introuvables » (`JSON Reader: The file … does not exist`). L'écriture SQLite s'est ensuite bloquée (`database is locked` sur `B_SCRUTIN_GROUPE`).
- **Impact** : aucun sur les données livrées : `01_bronze.fmw` a échoué, l'orchestrateur a écrit une ligne `bronze ko` dans `EXECUTION` et s'est arrêté avant le silver et le gold, comme prévu par D40. Cet échec réel est la première vérification du journal des échecs hors scénario provoqué.
- **Solution / contournement** : place libérée sur le disque (27 Go libres), puis relance à 11 h 01 : chaîne réussie en 33 min 34 s, recettes 14/14, 22/22 et 25/25, trois lignes `ok` dans `EXECUTION`. Le gold produit est identique, ligne à ligne, à la version commitée (mêmes comptages, `EXCEPT` vide dans les deux sens sur les 6 tables) : la chaîne est idempotente. Prérequis à indiquer dans le rapport : prévoir quelques Go libres dans le dossier temporaire (la lecture dans les zip, D07, y décompresse les sources).
  Avertissement restant, sans gravité : « 3 features not written ». Ce sont les 3 lignes `ok` qui, après leur écriture par `ECRIRE_EXECUTION`, sortent de `TEST_KO` par le port `FAILED`, laissé volontairement sans suite.
- **Statut** : résolu
- **Liens** : D07, D40, DIF-40, `data/execution.sqlite`.

## Organisation et périmètre

### DIF-11 — Ambition du projet à contenir
- **Date / auteur** : 10/12/2026, binôme
- **Couche** : organisation
- **Problème** : de nombreuses pistes (âge, profession, type de débat, durée de parole, 4e source) dépassaient le temps disponible.
- **Impact** : risque de ne pas finir.
- **Solution / contournement** : version minimale conforme à la fiche, ~4 h à deux ; pistes écartées citées comme limites.
- **Statut** : résolu
- **Liens** : D16, D17, D18, D20.
