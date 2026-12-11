# Tableau de bord : spécification des analyses

> Décidée le 11/12/2026 avec Adrien (D31, D32). Objectif : un tableau de bord **interprétable par le professeur seul**, sans nous.
> Rappel de la question de fond : une fois élues, les députées pèsent-elles autant que les députés dans le travail parlementaire ?

## 1. Principes de lecture

- **Indice de représentation** (indicateur central, un par question) :
  `indice = part des femmes dans l'activité ÷ part des femmes parmi les députés concernés`.
  **1 = proportionnel** ; 0,8 = elles pèsent 20 % de moins que leur nombre ; 1,2 = 20 % de plus. Chaque indice est accompagné d'**une phrase de lecture** générée (« Les députées font 36 % des interventions pour 37 % des sièges : indice 0,97 »).
- **Distribution** : médiane et boîtes à moustaches **par député** (interventions, mots, votes), pour qu'une poignée de très gros orateurs (présidents de groupe…) ne fasse pas la moyenne.
- **À groupe politique égal** : chaque indice est aussi calculé **dans chaque groupe**. Les groupes n'ont pas tous la même part de femmes : un écart global peut n'être qu'un effet de structure. Affiché sous forme de petits multiples par groupe.
- **Intervalles de confiance à 95 %** sur les indices, par **bootstrap sur les députés** (1 000 rééchantillonnages des députés, pas des interventions : les interventions d'un même député ne sont pas indépendantes). Un écart dont l'IC contient 1 est présenté comme « non significatif ».
- **Pas de nom** : uniquement des agrégats (D24, pseudonymisation). Les petits effectifs (moins de 5 députés dans une case) sont masqués ou signalés.

## 2. Pages

| Onglet | Contenu |
|---|---|
| **Accueil, en bref** | Les 3 indices de représentation (parole, interruptions subies, participation aux votes solennels) avec leur IC et leur phrase de lecture ; une phrase de contexte (Arcom : 43 % de présence, 34 % du temps de parole) ; avertissement « descriptif, pas causal ». |
| **Parole** (question 1) | Voir §3. |
| **Interruptions** (question 2) | Voir §4. |
| **Votes** (question 3) | Voir §5. |
| **Données et méthode** | Sources et dates ; médaillon bronze → silver → gold ; défauts de qualité traités (CLAUDE.md §5) ; comptages de la recette et rejets ; définitions et formules ; limites (groupe actuel, genre par la civilité, heure de séance et non d'intervention, absents non listés…). |

**Filtres communs** (barre latérale) : genre, région, groupe politique, période (mois). Les filtres s'appliquent aux trois onglets d'analyse.

## 3. Parole : « prennent-elles la parole en proportion de leur nombre, selon l'heure ? »

- **Mesures** : nombre d'**interventions** et nombre de **mots** (deux indices côte à côte ; un écart entre les deux est en soi un résultat : parler souvent mais brièvement, ou l'inverse).
- **Créneaux** (heure d'ouverture de la séance, heure de Paris) : **matin** (< 14 h), **après-midi** (14 h–21 h), **soir** (≥ 21 h). Ils correspondent aux trois types de séances de l'Assemblée (ouvertures habituelles vers 9 h, 15 h et 21 h).
- **Visuels** :
  1. indice de représentation (interventions et mots) **par créneau**, avec IC ;
  2. **série mensuelle** de la part des femmes dans les interventions (pause d'été, pic budgétaire d'automne, effet calendaire) ;
  3. distribution du nombre d'interventions par député, par genre (boîtes) ;
  4. indice par groupe (petits multiples).
- Périmètre : prises de parole de députés identifiés (hors présidence de séance, orateurs collectifs, ministres non députés : membres inconnus exclus des indices, comptés dans la méthode).

## 4. Interruptions : « sont-elles plus souvent interrompues, et par qui ? »

- **Règle de comptage** (D32) : une interruption lancée à plusieurs (« M. X et M. Y », 1 040 paragraphes) compte **une fois par orateur**. Interrompu = orateur du dernier paragraphe `PAROLE` qui précède, dans la même séance.
- **Taux d'interruption subie** : interruptions reçues ÷ interventions faites, par genre (« sur 100 prises de parole, combien sont interrompues ? »). Indice femmes/hommes avec IC.
- **Par groupe de l'interrompant** : part des interruptions visant des femmes, par groupe, rapportée à la part des femmes parmi les interventions (attendu au hasard) : « ce groupe interrompt-il davantage les femmes que leur poids dans les débats ? ».
- **Par région** (bonus) : interrompants et interrompus par région de la circonscription, **rapporté au nombre de députés** de la région, avec un affichage à **groupe égal**. Petites régions (Corse, outre-mer, Français de l'étranger) signalées.
- Visuels : taux subi par genre (barres + IC) ; groupes de l'interrompant (barres horizontales, ligne de référence = attendu) ; carte ou tableau régional.

## 5. Votes : « participent-elles autant, et suivent-elles autant leur groupe ? »

- **Périmètre** : indicateur principal sur les **scrutins solennels** (`SPS`, tous les députés convoqués : participation interprétable) ; vue détaillée sur l'ensemble des 9 969 scrutins (filtre « type de scrutin » : ordinaire, solennel, motion de censure).
- **Participation** : votes émis ÷ (nombre de députés × nombre de scrutins), par genre. Les absents ne sont pas listés dans la source (CLAUDE.md §3).
- **Discipline** (« a voté comme son groupe ») : sur les **votes exprimés** (pour, contre, abstention), comparés à la position majoritaire du groupe dans le même scrutin ; **non-votants et motions de censure exclus** (`positionMajoritaire` inexploitable pour les MOC, DIF-04).
- Visuels : participation par genre (solennels, tous) avec IC ; taux d'alignement par genre et par groupe ; série mensuelle de la participation.

## 6. Hébergement (D31)

- **Streamlit sur un Hugging Face Space public** (repli : page HTML statique). Le professeur n'a qu'un lien à ouvrir.
- On ne publie **que des agrégats** : `dashboard/agregats.sqlite`, calculé à partir de `gold.sqlite` (par genre × groupe × région × créneau × mois, avec les IC précalculés). `gold.sqlite`, qui contient une ligne par député, reste dans le dépôt du cours. Une ligne par député avec sa circonscription et son groupe permettrait de le ré-identifier même sans nom.
- Fichiers : `dashboard/app.py`, `dashboard/requirements.txt`, `dashboard/agregats.sqlite`, `dashboard/README.md` (lancement local : `streamlit run app.py`).

## 7. Conséquences pour le gold (à valider avec la personne qui fait le gold)

| Besoin | Conséquence |
|---|---|
| Filtre « type de scrutin » et exclusion des MOC | Ajouter à `F_VOTE` le **type de scrutin** (`SPO`, `SPS`, `MOC`) comme attribut de fait (dimension dégénérée) : un attribut descriptif, pas une nouvelle source ni un nouveau fait. |
| Participation | `F_VOTE` ne contient que les votes listés (les absents n'existent pas dans la source) : la mesure « a voté (0/1) » vaut toujours 1. Recommandation : **garder `F_VOTE` au grain des votes listés** et calculer la participation dans le tableau de bord (votes ÷ députés × scrutins). Limite à citer : les députés arrivés en cours de législature sont comptés sur toute la période. |
| « A voté comme son groupe » | Mesure 0/1 **nulle** (et non 0) pour les non-votants et les MOC, pour qu'elles sortent du calcul. |
| Créneaux | `D_DATE_HEURE.creneau` : matin < 14 h, après-midi 14 h–21 h, soir ≥ 21 h (heure de Paris). |
| Interruptions à plusieurs | Une ligne de `F_INTERRUPTION` par orateur interrompant (D32). |
| IC par bootstrap sur les députés | Le calcul des agrégats a besoin des comptes **par député** (clé de substitution, sans nom) : déjà disponibles dans les faits du gold. |
