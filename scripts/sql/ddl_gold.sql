-- DDL de l'entrepôt gold (schéma en étoile) : data/gold/gold.sqlite
-- Contrat entre fme/03_gold.fmw (qui le remplit) et le tableau de bord (qui le lit). Livrable.
-- Décisions : D20 (dimensions), D22 (mesures additives), D19 (groupe actuel), D31-D32 (tableau de bord).
-- PROVISOIRE sur Q1 à Q3 (journal_decisions.md, questions ouvertes) : type_scrutin dans F_VOTE,
-- a_vote = vote exprimé, a_vote_comme_groupe NULL pour les non-votants et les motions de censure.
--
-- Conventions : clés de substitution entières ; membre « inconnu » = 0 dans chaque dimension ;
-- pas de nom ni de prénom (pseudonymisation) ; dates ISO 8601, heure de Paris.

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------- dimensions

CREATE TABLE D_DATE_HEURE (
    date_heure_id   INTEGER PRIMARY KEY,          -- 0 = inconnue
    date_heure      TEXT,                          -- '2024-11-06T15:00:00' (ouverture de séance)
    date            TEXT,                          -- '2024-11-06'
    heure           INTEGER,                       -- 0-23
    creneau         TEXT NOT NULL                  -- 'matin' (< 14 h), 'après-midi' (14-21 h), 'soir' (>= 21 h), 'inconnu'
                    CHECK (creneau IN ('matin', 'après-midi', 'soir', 'inconnu')),
    jour_semaine    TEXT,                          -- 'lundi'…'dimanche'
    mois            TEXT,                          -- '2024-11'
    session         TEXT                           -- libellé normalisé, ex. 'Session ordinaire 2024-2025'
);

CREATE TABLE D_GROUPE (
    groupe_id       INTEGER PRIMARY KEY,           -- 0 = inconnu
    groupe_abrege   TEXT NOT NULL,                 -- 'EPR', 'RN'… ; 'inconnu'
    groupe_complet  TEXT NOT NULL
);

CREATE TABLE D_DEPUTE (                            -- dénormalisée (conseil du prof)
    depute_id       INTEGER PRIMARY KEY,           -- clé de substitution ; 0 = inconnu
    genre           TEXT NOT NULL                  -- 'F', 'M', 'non déterminé'
                    CHECK (genre IN ('F', 'M', 'non déterminé')),
    groupe_id       INTEGER NOT NULL REFERENCES D_GROUPE (groupe_id),   -- groupe actuel (D19)
    groupe_abrege   TEXT NOT NULL,                 -- redondant avec D_GROUPE (dénormalisation)
    num_circonscription TEXT,
    departement     TEXT,                          -- hiérarchie département -> région
    region          TEXT
);

-- ---------------------------------------------------------------- faits

-- Question 1 : une prise de parole d'un député dans une séance
-- (morceaux d'une même intervention coupée par des interruptions fusionnés en silver)
CREATE TABLE F_INTERVENTION (
    intervention_id   INTEGER PRIMARY KEY,
    date_heure_id     INTEGER NOT NULL REFERENCES D_DATE_HEURE (date_heure_id),
    depute_id         INTEGER NOT NULL REFERENCES D_DEPUTE (depute_id),
    groupe_id         INTEGER NOT NULL REFERENCES D_GROUPE (groupe_id),
    nb_interventions  INTEGER NOT NULL DEFAULT 1,  -- = 1
    nb_mots           INTEGER NOT NULL             -- hors balises et didascalies
);

-- Question 2 : une interruption d'un député pendant la parole d'un autre
-- (interruption lancée à plusieurs : une ligne par orateur interrompant, D32)
CREATE TABLE F_INTERRUPTION (
    interruption_id         INTEGER PRIMARY KEY,
    date_heure_id           INTEGER NOT NULL REFERENCES D_DATE_HEURE (date_heure_id),
    depute_interrompant_id  INTEGER NOT NULL REFERENCES D_DEPUTE (depute_id),   -- rôle multiple
    depute_interrompu_id    INTEGER NOT NULL REFERENCES D_DEPUTE (depute_id),   -- rôle multiple
    groupe_id               INTEGER NOT NULL REFERENCES D_GROUPE (groupe_id),   -- groupe de l'interrompant
    nb_interruptions        INTEGER NOT NULL DEFAULT 1,  -- = 1
    nb_mots                 INTEGER NOT NULL
);

-- Question 3 : un député sur un scrutin (votes listés dans la source ; les absents n'y sont pas)
CREATE TABLE F_VOTE (
    vote_id              INTEGER PRIMARY KEY,
    date_heure_id        INTEGER NOT NULL REFERENCES D_DATE_HEURE (date_heure_id),
    depute_id            INTEGER NOT NULL REFERENCES D_DEPUTE (depute_id),
    groupe_id            INTEGER NOT NULL REFERENCES D_GROUPE (groupe_id),
    scrutin_ref          TEXT NOT NULL,            -- dimension dégénérée (uid du scrutin)
    type_scrutin         TEXT NOT NULL,            -- dimension dégénérée : 'SPO', 'SPS', 'MOC'… (Q1, provisoire)
    a_vote               INTEGER NOT NULL CHECK (a_vote IN (0, 1)),             -- 1 = pour/contre/abstention (Q2, provisoire)
    a_vote_comme_groupe  INTEGER CHECK (a_vote_comme_groupe IN (0, 1))          -- NULL si non-votant ou MOC (Q3, provisoire)
);

CREATE INDEX ix_intervention_depute   ON F_INTERVENTION (depute_id);
CREATE INDEX ix_interruption_interrompu ON F_INTERRUPTION (depute_interrompu_id);
CREATE INDEX ix_vote_depute           ON F_VOTE (depute_id);
