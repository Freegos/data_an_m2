# Journal des décisions

> Toutes les décisions du projet « Qui parle à l'Assemblée ? », numérotées dans l'ordre (D01, D02…).
> Une décision prise n'est **jamais effacée** : si on change d'avis, on ajoute une nouvelle décision qui **remplace** l'ancienne, et on passe l'ancienne au statut « Remplacée par Dxx ».
> Résumé en une ligne par décision dans `CLAUDE.md`, section 9 : les deux fichiers doivent rester cohérents.
> Les difficultés qui ont mené à une décision sont détaillées dans `DIFFICULTES.md` (entrées DIF-NN).

## Comment ajouter une décision

Copier le modèle à la fin du fichier, avec le numéro suivant, puis ajouter la ligne de résumé dans `CLAUDE.md` §9.

```markdown
### Dxx — Titre court
- **Date / auteur** : JJ/MM/AAAA, Prénom(s)
- **Contexte** : la question qui se posait.
- **Options envisagées** : A, B, C.
- **Décision** : ce qu'on retient.
- **Justification** : pourquoi, et pourquoi pas les autres options.
- **Conséquences** : ce que ça change (fichiers, modèle, rapport, limites à citer).
- **Statut** : Clos | À vérifier | Ouvert | Remplacée par Dyy
- **Liens** : DIF-NN, section de CLAUDE.md.
```

---

### D01 à D03 — Sujet : Assemblée nationale, 17e législature
- **Décision** : travailler sur l'activité parlementaire de la 17e législature, sous l'angle du genre (« Qui parle à l'Assemblée ? »).
- **Justification** : données ouvertes, riches et multi-formats (CSV, XML, JSON) ; transposition à l'hémicycle du constat Arcom/INA sur le temps de parole des femmes dans les médias.
- **Statut** : Clos
- **Liens** : CLAUDE.md §2.
- *Détail des trois décisions à compléter si besoin.*

### D04 — Sources : CSV des députés, XML des débats, JSON des scrutins
- **Décision** : trois fichiers de data.assemblee-nationale.fr (Licence ouverte), téléchargés le 18/11/2026.
- **Conséquences** : sujet **figé** ; toute nouvelle source doit être soumise à M. Paul.
- **Statut** : Clos (figé)
- **Liens** : CLAUDE.md §3.

### D05 — Trois faits : F_INTERVENTION, F_INTERRUPTION, F_VOTE
- **Décision** : un fait par question métier (prise de parole, interruption, vote).
- **Statut** : Clos (figé)
- **Liens** : CLAUDE.md §2 et §4.

### D06 — *À compléter*
- *Contenu non documenté dans le dépôt. À retrouver dans les échanges du binôme.*

### D07 — Lecture directe dans les zip
- **Contexte** : 93 Mo compressés, environ 560 Mo décompressés (665 XML, 9 969 JSON).
- **Décision** : les readers FME lisent directement dans les zip, pour rester sous 500 Mo.
- **Statut** : Clos, validé le 10/12/2026 avec `fme.exe` : 665 comptes rendus et 9 969 scrutins lus sans décompression sur disque. Le XML doit être désigné par `debats_syseron.xml.zip\xml\compteRendu\*.xml` (DIF-10).
- **Liens** : DIF-10.

### D08 — Sujet accepté par M. Paul
- **Date** : 18/11/2026
- **Décision** : sujet libre accepté (« techniquement conforme »).
- **Statut** : Clos
- **Liens** : `administratif/`.

### D09 — Le genre vient de la civilité dans les débats
- **Contexte** : le CSV des députés ne contient pas le sexe.
- **Décision** : le genre est un attribut de D_DEPUTE, tiré de la civilité (« M. », « Mme ») de `orateurs/orateur/nom` dans le XML.
- **Conséquences** : les députés qui n'ont jamais parlé ont le genre « non déterminé ».
- **Statut** : Clos
- **Liens** : DIF-01.

### D10 à D15 — *À compléter*
- *Contenu non documenté dans le dépôt. À retrouver dans les échanges du binôme (décisions peut-être remplacées par D16 à D24).*

### D16 — Pas de dimension SEANCE
- **Décision** : le créneau horaire va dans DATE_HEURE ; la séance relève du temps (conseil du prof). TYPE_DEBAT abandonné.
- **Statut** : Clos
- **Liens** : CLAUDE.md §4.

### D17 — Version minimale conforme à la fiche
- **Date** : 10/12/2026
- **Décision** : respecter la fiche, rien de plus ; environ 4 h de travail à deux ; kit préparé à l'avance par Claude (prototype bronze, SQL, recette, tableau de bord, guide FME, brouillon du rapport).
- **Statut** : Clos
- **Liens** : DIF-11, CLAUDE.md §11.

### D18 — Abandon de Datan, de l'âge et de la profession
- **Décision** : pas de 4e source ; l'âge et la profession ne sont pas des axes d'analyse.
- **Conséquences** : à citer comme limites ou pistes dans le rapport.
- **Statut** : Clos
- **Liens** : DIF-01, DIF-11.

### D19 — Groupe actuel (CSV) dans les trois faits
- **Contexte** : un même groupe a plusieurs identifiants `PO…` dans le JSON, et le CSV l'identifie par libellé.
- **Décision** : on utilise le groupe actuel du CSV partout ; pas d'historique ni de correspondance `PO`. « A voté comme son groupe » se calcule dans chaque bloc de groupe du JSON.
- **Conséquences** : limite citée dans le rapport.
- **Statut** : Clos
- **Liens** : DIF-04, DIF-08.

### D20 — Dimensions DATE_HEURE, DEPUTE, GROUPE
- **Décision** : DATE_HEURE (date, heure, créneau, jour, mois, session) ; DEPUTE dénormalisée (genre, groupe, circonscription, département → région, sans nom ni prénom) ; GROUPE (12 groupes).
- **Conséquences** : bloc politique et type de débat écartés.
- **Statut** : Clos
- **Liens** : CLAUDE.md §4.

### D21 — Base relationnelle source : 6 tables, 6 clés étrangères
- **Décision** : GROUPE, DEPUTE → GROUPE, SEANCE, INTERVENTION → SEANCE et DEPUTE, SCRUTIN → SEANCE, VOTE → SCRUTIN et DEPUTE.
- **Statut** : Clos
- **Liens** : CLAUDE.md §4.

### D22 — Deux mesures additives par fait
- **Décision** : seules des mesures additives sont stockées ; part de parole, taux de participation et ratios sont calculés dans le tableau de bord. Pas de durée de parole estimée.
- **Statut** : Clos
- **Liens** : DIF-03.

### D23 — Un seul workspace FME, silver et gold en SQL
- **Décision** : un workspace avec trois signets ; silver et gold lancés par `SQLExecutor` ; 3 ou 4 règles visibles en transformers FME.
- **Statut** : **Remplacée par D26 et D27** (10/12/2026)
- **Liens** : CLAUDE.md §6.

### D24 — Tableau de bord : 6 visuels, filtres genre et région
- **Décision** : un indicateur et un graphique par fait, profil horaire par genre, série mensuelle ; uniquement des agrégats.
- **Statut** : Outil à confirmer (Streamlit proposé)
- **Liens** : CLAUDE.md §7.

### D25 — Arborescence du dépôt et journal des difficultés
- **Date / auteur** : 10/12/2026, Adrien (avec Claude)
- **Contexte** : partager le dépôt avec Thibault avant la séance de travail.
- **Options envisagées** : données par couche ou dossier `db/` unique ; scripts à la racine (`sql/`, `kit/`) ou regroupés ; versionner aucune, une seule ou toutes les bases SQLite.
- **Décision** : `data/{raw,bronze,silver,gold}`, `scripts/{sql,python}`, `fme/`, `dashboard/`, `rapport/` ; seule `data/gold/gold.sqlite` est versionnée ; journal des difficultés `DIFFICULTES.md` et journal des décisions `journal_decisions.md` à la racine.
- **Justification** : l'arborescence reflète le médaillon ; bronze et silver sont lourds et régénérables ; gold est petite et nécessaire au tableau de bord et au rendu.
- **Statut** : Clos
- **Liens** : CLAUDE.md §8.

### D26 — Le plus de FME possible, le moins de Python et de SQL
- **Date / auteur** : 10/12/2026, Adrien
- **Contexte** : D23 confiait silver et gold à des scripts SQL lancés par `SQLExecutor`, FME ne servant qu'à la lecture et à 3 ou 4 règles « vitrines ». Or le cours porte sur FME, et c'est la maîtrise de l'outil qui est évaluée.
- **Options envisagées** : (A) SQL pour silver et gold (D23) ; (B) transformers FME partout où c'est raisonnable, SQL et Python seulement en dernier recours.
- **Décision** : B. Toute transformation faisable en transformers FME se fait dans FME. Le SQL est limité aux DDL (livrables), au profilage, à la recette, et aux traitements impraticables en transformers (justifiés dans `DIFFICULTES.md`). Le Python est limité au prototype bronze, outil de préparation hors chaîne livrée.
- **Justification** : le workspace montre le travail d'ingénierie (chaque règle de qualité devient un transformer visible et documentable) ; une seule technologie à maintenir pour la chaîne.
- **Conséquences** : `silver.sql` et `gold.sql` disparaissent ; le guide FME (`fme/guide_fme.md`) devient la pièce centrale du kit ; plus de temps à passer dans FME pendant la séance.
- **Statut** : Clos
- **Liens** : remplace D23 (avec D27) ; CLAUDE.md §6.

### D27 — Un workspace FME par couche, plus un lanceur
- **Date / auteur** : 10/12/2026, Adrien (avec Claude)
- **Contexte** : avec D26, silver et gold deviennent de vrais workspaces ; le binôme travaille en parallèle sur un dépôt git.
- **Options envisagées** : un seul workspace à signets (D23) ; un par couche avec ou sans lanceur ; un par source et par couche.
- **Décision** : `fme/01_bronze.fmw`, `02_silver.fmw`, `03_gold.fmw`, chacun lisant la base SQLite de la couche précédente, et `00_pipeline.fmw` qui les enchaîne par `WorkspaceRunner`.
- **Justification** : les lectures bronze (665 XML, 9 969 JSON) sont longues et ne sont pas relancées à chaque essai en aval ; git ne fusionne pas les `.fmw`, un fichier par couche permet à deux personnes de travailler en même temps ; le médaillon est lisible dans l'arborescence ; le lanceur rejoue toute la chaîne d'un clic.
- **Conséquences** : chemins relatifs obligatoires ; règle « un seul éditeur par `.fmw` à la fois ».
- **Statut** : Clos
- **Liens** : remplace D23 (avec D26) ; CLAUDE.md §6 ; `fme/README.md`.

### D28 — Skill `fmw` : modifier et exécuter les workspaces par fichier
- **Date / auteur** : 10/12/2026, Thibault (scripts) et Adrien, avec Claude
- **Contexte** : D26 met l'essentiel du travail dans FME ; l'assistant ne pouvait jusqu'ici qu'écrire un guide. Thibault a écrit `fmw_inspect.py` et `fmw_edit.py`, et `fme.exe` (FME 2026.3, licence Student) est utilisable en ligne de commande.
- **Options envisagées** : (A) l'assistant n'écrit que le guide ; (B) l'assistant génère des `.fmw` complets par texte ; (C) le binôme pose readers, writers et un exemplaire de chaque transformer dans Workbench, puis l'assistant configure, clone, relie, exécute et vérifie par fichier.
- **Décision** : C, outillée par le skill `.claude/skills/fmw/`.
- **Justification** : un test (modification d'un `DateTimeConverter` dans les deux parties, `--check`, exécution par `fme.exe`) a réussi. En revanche, un reader, un writer ou un `AttributeManager` complet occupe des dizaines de Ko de partie 1 (schémas, formulaires base64) : les inventer serait fragile, alors que Workbench les crée en 2 minutes.
- **Conséquences** : un `.fmw` modifié par l'assistant est rouvert et enregistré dans Workbench (qui régénère la partie 2) avant d'être commité ; on ne touche jamais un `.fmw` ouvert (fichier `.recover`).
- **Statut** : Clos
- **Liens** : D26, D27 ; `.claude/skills/fmw/SKILL.md`.

### D29 — Vérification de l'idempotence par un workspace FME générique
- **Date / auteur** : 11/12/2026, Adrien (avec Claude)
- **Contexte** : le rechargement complet (Drop and Create) doit être démontré rejouable ; une requête SQL existe (`scripts/sql/recette_idempotence.sql`), mais D26 privilégie FME.
- **Options envisagées** : (A) requête SQL seule ; (B) workspace FME dédié avec `ChangeDetector` ; (C) tout dans l'orchestrateur.
- **Décision** : B, rendu **générique** : `fme/90_verification_idempotence.fmw` compare deux bases SQLite quelconques (paramètres publiés), toutes tables lues en un seul feature type fusionné, `ChangeDetector` groupé par table, en ignorant `date_chargement`. Le rapport (table, statut, nombre) est écrit dans `rapport/recette_idempotence.csv`. `00_pipeline.fmw` l'appellera plus tard (couche → copie → couche → comparaison). La requête SQL reste un contrôle rapide.
- **Justification** : preuve reproductible et visible dans FME ; un seul workspace pour bronze, silver et gold.
- **Conséquences** : reader SQLite et `ChangeDetector` posés dans Workbench (aucun modèle n'existe pour les créer par fichier, D28).
- **Statut** : Clos (workspace à construire)
- **Liens** : D26, D27, D28 ; `explications.md` §6.

### D30 — Base des rejets du bronze : aucune erreur silencieuse
- **Date / auteur** : 11/12/2026, Adrien (avec Claude)
- **Contexte** : des blocs JSON disparaissaient sans trace ; les autres rejets arrêtaient la traduction sans être journalisés.
- **Options envisagées** : (A) laisser les avertissements du log FME ; (B) table de rejets dans `bronze.sqlite` ; (C) base dédiée.
- **Décision** : C, `data/bronze/bronze_rejets.sqlite`, table `REJET_BRONZE`, alimentée par **tous** les ports de rejet (règle : aucun port `<REJECTED>` ou `<UNFILTERED>` non relié). Deux niveaux : `erreur` (inattendu, doit valoir 0) et `info` (absence attendue, par exemple un bloc de position vide).
- **Justification** : les rejets restent consultables et comptables après chaque exécution (recette) ; séparer la base évite de mélanger données et diagnostics. La même logique s'appliquera en silver (table `REJET`, D21).
- **Conséquences** : second writer SQLite dans `01_bronze.fmw` ; recette : `niveau = 'erreur'` doit compter 0 ligne.
- **Statut** : Clos
- **Liens** : DIF-22, DIF-23.

### D31 — Tableau de bord : Streamlit sur un Hugging Face Space, agrégats seulement, analyses définies
- **Date / auteur** : 11/12/2026, Adrien (avec Claude)
- **Contexte** : le professeur doit pouvoir explorer seul un tableau de bord interprétable ; D24 laissait l'outil ouvert.
- **Décision** : Streamlit déployé sur un **Hugging Face Space public** (repli : HTML statique) ; on ne publie **que des agrégats** (`dashboard/agregats.sqlite`), pas `gold.sqlite`. Lecture par **indice de représentation** (part des femmes dans l'activité ÷ part des femmes parmi les députés), **distributions** par député et comparaison **à groupe politique égal**, avec **IC à 95 % par bootstrap sur les députés**. Parole : interventions et mots, créneaux matin < 14 h / après-midi 14–21 h / soir ≥ 21 h. Votes : participation centrée sur les scrutins solennels, alignement sur les votes exprimés hors motions de censure. Pages : accueil, parole, interruptions, votes, données et méthode. Détail : `dashboard/specification.md`.
- **Justification** : un lien suffit au professeur ; les agrégats respectent la pseudonymisation (une ligne par député avec circonscription et groupe est ré-identifiable) ; l'indice et le « à groupe égal » rendent les écarts interprétables.
- **Conséquences** : pour le gold, type de scrutin comme attribut de `F_VOTE`, alignement nul pour non-votants et MOC, participation calculée au tableau de bord (spécification §7).
- **Statut** : Clos ; **hébergement remplacé par D34** (Streamlit Community Cloud)
- **Liens** : D22, D24 (outil confirmé), D32, D34.

### D32 — Interruption lancée à plusieurs : une par orateur
- **Date / auteur** : 11/12/2026, Adrien
- **Contexte** : 1 040 paragraphes ont 2 ou 3 orateurs, presque tous des interruptions collectives (DIF-12, point ouvert 9).
- **Décision** : une ligne de `F_INTERRUPTION` **par orateur interrompant**.
- **Justification** : fidèle à la question « par qui ? » ; ne perd aucun interrompant.
- **Statut** : Clos
- **Liens** : DIF-12, `dashboard/specification.md` §4.

### D33 — Blocs de position vides écartés en bronze ; complétude prouvée par rapprochement
- **Date / auteur** : 11/12/2026, Adrien (« corrige le bronze vu le nombre de rejets, sauf si c'est à traiter en argent ») et Claude
- **Contexte** : 324 742 blocs de position vides rejetés et tracés, 649 484 avertissements (DIF-25).
- **Décision** : ce ne sont pas des défauts à traiter en silver mais des absences normales. Filtre `TF_BLOC_VIDE` avant `JF_VOTANT`, sans trace individuelle. La recette prouve la complétude par **rapprochement des votants listés avec les décomptes officiels** de chaque groupe. Un cas « ni objet ni liste » reste tracé au niveau `erreur`.
- **Justification** : log lisible (une vraie anomalie y est visible) ; une preuve globale exacte vaut mieux que 325 000 lignes de bruit ; reste conforme à « aucune erreur silencieuse » (D30) : toute anomalie inattendue est tracée.
- **Statut** : Clos
- **Liens** : D30, DIF-25, `scripts/sql/recette_bronze.sql`.

### D34 — Déploiement du tableau de bord : Streamlit Community Cloud
- **Date / auteur** : 11/12/2026, binôme
- **Contexte** : D31 prévoyait un Hugging Face Space ; il faut un lien que le professeur ouvre seul.
- **Options envisagées** : Streamlit Community Cloud ; GitHub Pages + Actions avec stlite ; Hugging Face Space.
- **Décision** : **Streamlit Community Cloud** (connexion au dépôt GitHub, `dashboard/app.py`, mise à jour à chaque push). Plan B : GitHub Pages + Actions avec stlite. **Hugging Face Space écarté** (remplace l'hébergement prévu par D31). L'app lit un **fichier d'agrégats** placé dans `dashboard/data/` (quelques Mo ; actuellement `agregats.sqlite`, produit à partir du gold par `dashboard/build_agregats.py`), et non `gold.sqlite`. **Toute case de moins de 5 députés est masquée.**
- **Justification** : Community Cloud est le plus rapide à mettre en place (environ 5 min), offre un vrai serveur Python et accepte un dépôt privé. Il se met en veille après 12 h sans visite : ouvrir l'app avant le rendu. Hugging Face : Streamlit n'y est plus un SDK intégré (passage obligé par Docker), un 2e dépôt à synchroniser, aucun bénéfice. Pages + stlite : jamais en veille, mais Python dans le navigateur (1er chargement lent, paquets limités, débogage plus dur), et Pages sur dépôt privé suppose GitHub Pro (gratuit avec le Student Pack). Agrégats : dépôt léger, app rapide, conforme à la fiche (agrégats seulement). Seuil de 5 : évite de ré-identifier un député dans une petite case (ex. une seule députée d'un groupe dans une région).
- **Conséquences** : déplacer `agregats.sqlite` dans `dashboard/data/` et le commiter (exception au `.gitignore`) ; appliquer le seuil de 5 à **toutes** les cases publiées (aujourd'hui seulement aux distributions et aux comparaisons par groupe) ; ouvrir l'app avant le rendu.
- **Statut** : Proposé, à valider à deux ; vérifier si la fiche exige une app en ligne ou si app locale + captures suffisent
- **Liens** : D31 (hébergement remplacé), D24.

### D35 — Orchestrateur `00_pipeline.fmw` : séquentiel, recette après chaque couche, arrêt explicite
- **Date / auteur** : 11/12/2026, Adrien (avec Claude)
- **Contexte** : D27 prévoit un lanceur ; il faut décider de son contenu et de son comportement en cas d'échec.
- **Décision** : `Creator` → `WorkspaceRunner` (01_bronze) → recette bronze (`SQLExecutor` sur `scripts/sql/recette_bronze.sql` + `Tester` : tous les contrôles à `ok = 1`) → 02_silver → recette silver → 03_gold → recette gold. Port d'échec de chaque `WorkspaceRunner` et recette KO → **`Terminator`** avec un message précis : la chaîne s'arrête au lieu de continuer sur des données fausses. Paramètre publié `verifier_idempotence` (Oui/Non) pour enchaîner `90_verification_idempotence.fmw` (D29). Chaque étape écrit une ligne dans une table **`EXECUTION`** (étape, statut, début, fin, message) de `data/execution.sqlite`. **Les agrégats du tableau de bord ne font pas partie de l'orchestrateur** : la chaîne livrée reste 100 % FME, de la source au gold ; le tableau de bord, consommateur, se met à jour par une commande documentée (`dashboard/README.md`).
- **Pourquoi un `SQLExecutor`** : le port *Succeeded* d'un `WorkspaceRunner` dit seulement « FME n'a pas planté ». Or les défauts rencontrés étaient silencieux (`JF_GROUPE` rejetant 100 % des scrutins, `uid` disparu de `B_SCRUTIN`, doublons de votes) : seuls des contrôles sur les données les détectent. Le `SQLExecutor` exécute telle quelle la recette existante (`scripts/sql/recette_bronze.sql`, 14 contrôles), et un `Tester` exige `ok = 1` partout : 2 transformers, et une seule recette, utilisée dans l'orchestrateur comme à la main. SQL de recette autorisé par D26. Alternatives écartées : recette 100 % FME (une dizaine de transformers, rapprochement multi-tables laborieux, deux recettes à maintenir) ; aucune recette (défauts silencieux non détectés) ; recette dans chaque couche (couches alourdies).
- **Justification** : prolonge « aucune erreur silencieuse » (D30) au niveau de la chaîne ; preuve d'exécution simple à montrer dans le rapport (table `EXECUTION`) ; respecte D26 (pas de Python dans la chaîne).
- **Conséquences** : poser dans Workbench `Creator`, `WorkspaceRunner`, `SQLExecutor`, `Tester`, `Terminator` et un writer SQLite (guide §6) ; construction progressive (bronze d'abord, puis silver et gold quand ils s'exécutent) ; recettes silver et gold à écrire.
- **Statut** : Clos
- **Liens** : D26, D27, D29, D30.

### D34 — Conserver `type_scrutin` dans `F_VOTE` (ex-Q1)
- **Date / auteur** : 11/12/2026, Nicolas (personne Gold)
- **Contexte** : le tableau de bord doit centrer l'indicateur de participation sur les scrutins solennels (`SPS`) et exclure les motions de censure (`MOC`) du taux d'alignement (D31, `dashboard/specification.md` §5 et §7).
- **Décision** : conserver l'attribut descriptif `type_scrutin` (`SPO`, `SPS`, `MOC`…) en dimension dégénérée dans `F_VOTE`, conformément à `scripts/sql/ddl_gold.sql`.
- **Justification** : attribut descriptif indispensable au filtrage analytique, sans ajout de source ni de nouveau fait.
- **Statut** : Clos (résout Q1)
- **Liens** : D31, `scripts/sql/ddl_gold.sql`, `fme/guide_fme.md` §3.4.

### D35 — Grain de `F_VOTE` limité aux votes listés (ex-Q2)
- **Date / auteur** : 11/12/2026, Nicolas (personne Gold)
- **Contexte** : les absents ne figurent pas dans `Scrutins.json.zip` (DIF-03) ; générer le produit cartésien député × scrutin produirait environ 5,7 millions de lignes artificielles.
- **Décision** : conserver `F_VOTE` au grain des votes listés dans la source (`a_vote = 1` pour pour/contre/abstention, `0` pour non-votant), sans générer les absents ; la participation est calculée au tableau de bord (`votes ÷ (députés × scrutins)`).
- **Justification** : évite l'explosion volumétrique de `gold.sqlite` (versionnée sur Git) et respecte D22 (mesures non additives calculées au tableau de bord). Limite à citer dans le rapport : les députés arrivés en cours de législature sont comptés sur toute la période.
- **Statut** : Clos (résout Q2)
- **Liens** : D22, DIF-03, `scripts/sql/ddl_gold.sql`, `fme/guide_fme.md` §3.4.

### D36 — `a_vote_comme_groupe` à `NULL` pour non-votants, abstentions, `MOC` et `PO0` (ex-Q3)
- **Date / auteur** : 11/12/2026, Nicolas (personne Gold)
- **Contexte** : la mesure d'alignement avec la position majoritaire du groupe n'a pas de sens pour les motions de censure (`positionMajoritaire = pour` partout, DIF-04), pour les blocs `PO0` ambigus (DIF-26), ni lorsque le député ne prend pas position.
- **Décision** : affecter `NULL` à `a_vote_comme_groupe` en cas de `nonVotants`, d'`abstentions`, de scrutin `MOC` ou de bloc `PO0` ambigu (avec `position_majoritaire` nulle).
- **Justification** : exclut automatiquement ces cas du calcul du taux d'alignement (moyenne SQL / agrégation sur les lignes non nulles). *(Note : à rapprocher le cas échéant de `dashboard/specification.md` §5 et `dashboard/maquette_gold.py` qui incluaient `abstentions` comme vote exprimé.)*
- **Statut** : Clos (résout Q3)
- **Liens** : DIF-04, DIF-26, `scripts/sql/ddl_gold.sql`, `fme/guide_fme.md` §3.4.

### D37 — Contrat d'entrée Silver strict pour la spécification Gold
- **Date / auteur** : 11/12/2026, Nicolas (personne Gold)
- **Contexte** : `scripts/sql/ddl_source.sql` et `fme/02_silver.fmw` ne sont pas encore construits, alors que la spécification de `fme/03_gold.fmw` doit fixer précisément les lectures et jointures.
- **Décision** : concevoir `fme/03_gold.fmw` sur l'hypothèse d'un contrat d'entrée `data/silver/silver.sqlite` strictement conforme au schéma relationnel (6 tables, 6 clés étrangères : `GROUPE`, `DEPUTE`, `SEANCE`, `INTERVENTION`, `SCRUTIN`, `VOTE`) défini dans `CLAUDE.md` §4 (D21) et exploité dans `dashboard/maquette_gold.py`.
- **Conséquences** : tout écart éventuel de nom de colonne lors de la livraison de `ddl_source.sql` sera répercuté dans les `FeatureJoiner` / `AttributeManager` de `03_gold.fmw` et documenté.
- **Statut** : **Remplacée par D39** (14/12/2026) : le silver livré n'a pas ces noms de colonnes
- **Liens** : D21, D39, `CLAUDE.md` §4, `fme/guide_fme.md` §3.1.

### D38 — Tunnels (`Junction`) pour la lisibilité des jointures en étoile dans `03_gold.fmw` (13/12/2026)
- **Décision** : regrouper et masquer les liens entre les dimensions partagées (`D_DEPUTE`, `D_DATE_HEURE`) et les jointures des 3 faits (`F_INTERVENTION`, `F_INTERRUPTION`, `F_VOTE`) à l'aide de **Tunnels** (objets `Junction` de FME Workbench).
- **Raison** : les dimensions alimentent plusieurs `FeatureJoiner` en parallèle (y compris le rôle multiple sur `F_INTERRUPTION`), ce qui multiplie les croisements de liens sur le canevas. Les tunnels offrent des trajets discrets sans modifier le flux de données (le tunnel `D_DEPUTE` part impérativement avant la suppression d'`id_acteur` dans `AM_D_DEPUTE`).
- **Liens** : DIF-37, `fme/guide_fme.md` §3.3.

### D39 — Gold reconstruit sur le contrat silver réel, graphe simplifié (14/12/2026)
- **Date / auteur** : 14/12/2026, Thibault + assistant
- **Contexte** : `03_gold.fmw` (D37) ne tournait pas : noms de colonnes supposés, partie exécutée vide, clés nulles rejetées (DIF-38).
- **Décision** :
  1. le gold lit le silver **tel qu'il est livré** et **reprend ses règles** (`est_presidence`, `est_interruption`, `a_vote`, `vote_comme_groupe`) au lieu de les recalculer ;
  2. la date de chaque fait s'obtient par **une seule jointure**, sur une table de correspondance séance → `date_heure_id` ou scrutin → `date_heure_id` ;
  3. le **membre inconnu** est posé par expression dans l'`AttributeManager` final de chaque fait (valeur, ou `0`), et non par une branche par jointure ; une clé de repli `aucun` évite le rejet des clés nulles par `FeatureJoiner` ;
  4. la règle « interrompu » tient en **un attribut propagé** (`locuteur`, `feature[-1]`) ;
  5. les ports `<REJECTED>` restent non reliés, avec *Rejected Feature Handling = Terminate* : un rejet arrête la traduction. L'exigence « aucune erreur silencieuse » de D30 est donc tenue sans base `gold_rejets.sqlite`, et la recette (25 contrôles) prouve qu'aucune ligne ne manque.
- **Raison** : 43 transformers au lieu de 65, chaque règle n'est écrite qu'à un endroit (silver), et le gold reste lisible pour le rapport.
- **Conséquences** : `fme/guide_fme.md` §3 réécrit ; nouvelle recette `scripts/sql/recette_gold.sql` ; `data/gold/gold.sqlite` produit par FME (80 Mo) remplace la maquette pour le tableau de bord.
- **Statut** : Clos
- **Liens** : D26, D30, D36, D37, DIF-33, DIF-35, DIF-38.

### D40 — Journal des échecs dans `EXECUTION`, arrêt unique après l'écriture (17/12/2026)
- **Date / auteur** : 17/12/2026, Thibault + assistant
- **Contexte** : dans l'orchestrateur (D35), les échecs n'étaient pas journalisés, et un `Terminator` déclenché au milieu de la chaîne annulait les lignes « ok » non encore validées (DIF-40).
- **Options envisagées** :
  - (A) garder la version et citer la limite dans le rapport ;
  - (B) passer la validation du writer à chaque ligne, sans garantie que la ligne « ko » soit validée avant l'arrêt ;
  - (C) journaliser chaque échec, puis arrêter la chaîne une seule fois, après l'écriture.
- **Décision** : (C).
  - Chaque branche d'échec passe par un `AttributeManager` (`statut = ko`, motif) vers `EXECUTION`.
  - Le writer devient un `FeatureWriter`, qui ressort les lignes une fois écrites.
  - `TEST_KO` (`statut = ko`) mène à un seul `Terminator`, `STOP_PIPELINE`.
  - Après un échec, les couches suivantes ne sont pas lancées, et le code de sortie reste non nul.
- **Justification** : la table devient un vrai journal (succès et échecs) et prolonge « aucune erreur silencieuse » (D30). Le coût reste faible : 3 transformers de plus, et un seul type nouveau (`FeatureWriter`).
- **Conséquences** :
  - `00_pipeline.fmw` passe à 22 transformers ;
  - `fme/guide_fme.md` §6 et le rapport §4.5 sont mis à jour ;
  - le schéma de la table `EXECUTION` ne change pas.
- **Statut** : Clos
- **Liens** : D30, D35, DIF-39, DIF-40.

---

## Questions ouvertes (à trancher, puis à transformer en décisions D..)

### Q1 — Type de scrutin dans `F_VOTE`
- **Posée le** : 11/12/2026 (spécification du tableau de bord, D31)
- **À trancher par** : la personne qui fait le gold, avec Adrien
- **Statut** : **Tranchée → D34** (conserver `type_scrutin` dans `F_VOTE`)
- **Question** : ajoute-t-on le **type de scrutin** (`SPO` ordinaire, `SPS` solennel, `MOC` motion de censure) comme attribut de `F_VOTE` (dimension dégénérée) ?
- **Recommandation** : oui. Sans lui, le tableau de bord ne peut ni centrer la participation sur les scrutins solennels ni exclure les motions de censure. C'est un attribut descriptif, pas une nouvelle source ni un nouveau fait.
- **Liens** : `dashboard/specification.md` §5 et §7.

### Q2 — Mesure « a voté (0/1) » de `F_VOTE`
- **Posée le** : 11/12/2026
- **À trancher par** : la personne qui fait le gold, avec Adrien
- **Statut** : **Tranchée → D35** (conserver le grain des votes listés sans générer les absents)
- **Question** : les absents ne figurent pas dans la source ; `F_VOTE` au grain des votes listés aurait donc « a voté » toujours égal à 1. Génère-t-on les absents (produit député × scrutin, environ 5,7 millions de lignes) ou calcule-t-on la participation au tableau de bord ?
- **Recommandation** : garder `F_VOTE` au grain des votes listés et calculer la participation au tableau de bord (votes ÷ députés × scrutins). Limite à citer : les députés arrivés en cours de législature sont comptés sur toute la période. Modifie la mesure prévue par D22 : à acter en décision.
- **Liens** : D22, `dashboard/specification.md` §7.

### Q3 — « A voté comme son groupe » pour les non-votants et les motions de censure
- **Posée le** : 11/12/2026
- **À trancher par** : la personne qui fait le gold
- **Statut** : **Tranchée → D36** (`NULL` pour non-votants, abstentions, `MOC` et blocs `PO0` ambigus)
- **Question** : quelle valeur pour cette mesure quand le député n'a pas exprimé de vote (non-votant) ou quand le scrutin est une motion de censure (`positionMajoritaire` inexploitable, DIF-04) ?
- **Recommandation** : valeur **nulle** (et non 0), pour que ces lignes sortent du calcul du taux d'alignement.
- **Liens** : DIF-04, D19, `dashboard/specification.md` §5.

### Q4 — Matrice « qui interrompt qui » (genre × genre)
- **Posée le** : 11/12/2026
- **À trancher par** : Adrien
- **Question** : ajoute-t-on au tableau de bord la matrice genre de l'interrompant × genre de l'interrompu, rapportée à l'attendu au hasard ? Non retenue lors de la spécification (les vues par groupe et par région répondent à « par qui ? »).
- **Recommandation** : facultatif ; peu coûteux si le gold contient déjà le genre des deux rôles (rôle multiple de `D_DEPUTE`).
- **Liens** : `dashboard/specification.md` §4.
