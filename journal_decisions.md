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
- **Statut** : **À vérifier dans FME**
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
- **Statut** : Clos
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
