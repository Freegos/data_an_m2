-- =====================================================================
-- DDL de la base relationnelle source (couche silver) : data/silver/silver.sqlite
-- 6 tables, 6 clés étrangères (D21), plus la table technique REJET.
-- Produite par fme/02_silver.fmw : ce script est collé dans le paramètre
-- « SQL To Run Before Write » du writer SQLite, et les tables du writer
-- sont en « Use Existing » (voir fme/guide_fme.md §2).
-- C'est aussi le CONTRAT SILVER : 03_gold.fmw lit exactement ces colonnes.
-- =====================================================================

PRAGMA foreign_keys = OFF;

DROP TABLE IF EXISTS VOTE;
DROP TABLE IF EXISTS SCRUTIN;
DROP TABLE IF EXISTS INTERVENTION;
DROP TABLE IF EXISTS SEANCE;
DROP TABLE IF EXISTS DEPUTE;
DROP TABLE IF EXISTS GROUPE;
DROP TABLE IF EXISTS REJET;

-- Les 12 groupes politiques du CSV (groupe actuel, D19).
CREATE TABLE GROUPE (
    id_groupe       TEXT PRIMARY KEY,          -- libellé abrégé (« LFI-NFP », « RN »…)
    libelle         TEXT NOT NULL              -- libellé complet
);

-- Les 574 députés en exercice (CSV). Genre tiré de la civilité dans les débats (D09).
CREATE TABLE DEPUTE (
    id_depute           TEXT PRIMARY KEY,      -- « PA » + identifiant du CSV
    prenom              TEXT,                  -- gardé en silver, retiré en gold (pseudonymisation)
    nom                 TEXT,
    genre               TEXT NOT NULL CHECK (genre IN ('M', 'F', 'non déterminé')),
    region              TEXT,
    departement         TEXT,
    num_circonscription INTEGER,
    id_groupe           TEXT NOT NULL REFERENCES GROUPE (id_groupe)
);

-- Les 665 séances (comptes rendus).
CREATE TABLE SEANCE (
    id_seance        TEXT PRIMARY KEY,         -- seanceRef « RUANR5L17S2024IDS28537 » (clé commune avec les scrutins)
    uid_compte_rendu TEXT NOT NULL UNIQUE,     -- « CRSANR5L17S2024E1N001 »
    date_heure       TEXT NOT NULL,            -- ISO 8601, heure de Paris : « 2024-07-18T15:00:00 »
    num_seance       INTEGER,
    session          TEXT                      -- normalisée : « 2024-2025 »
);

-- Une prise de parole (fusionnée si elle a été coupée) ou une interruption, par orateur.
-- Interruptions = lignes avec est_interruption = 1.
CREATE TABLE INTERVENTION (
    id_intervention     TEXT PRIMARY KEY,      -- uid_compte_rendu || '-' || id_syceron (1er paragraphe) || '-' || rang
    id_seance           TEXT NOT NULL REFERENCES SEANCE (id_seance),
    id_depute           TEXT REFERENCES DEPUTE (id_depute),   -- NULL = membre inconnu (hors CSV, collectif)
    id_acteur_source    TEXT,                  -- identifiant PA… lu dans la source, même hors CSV
    nom_orateur         TEXT,                  -- tel qu'écrit dans le compte rendu (espace insécable remplacée)
    civilite            TEXT,                  -- 'M', 'F' ou NULL
    ordre_absolu_seance INTEGER NOT NULL,      -- ordre du 1er paragraphe
    id_syceron          INTEGER NOT NULL,      -- départage les 14 doublons d'ordre (DIF-15)
    code_grammaire      TEXT NOT NULL,
    est_interruption    INTEGER NOT NULL CHECK (est_interruption IN (0, 1)),
    est_presidence      INTEGER NOT NULL CHECK (est_presidence IN (0, 1)),
    nb_paragraphes      INTEGER NOT NULL,      -- > 1 si l'intervention a été fusionnée (DIF-05)
    nb_mots             INTEGER NOT NULL       -- hors balises et didascalies
);

-- Les 9 969 scrutins.
CREATE TABLE SCRUTIN (
    id_scrutin     TEXT PRIMARY KEY,           -- uid « VTANR5L17V2657 »
    id_seance      TEXT REFERENCES SEANCE (id_seance),  -- NULL si la séance est absente des débats
    numero         INTEGER,
    date_scrutin   TEXT NOT NULL,              -- ISO 8601 « 2025-01-14 »
    code_type_vote TEXT,                       -- SPO, SPS, MOC (motion de censure)…
    sort_code      TEXT,
    titre          TEXT
);

-- Un votant listé dans un scrutin (les absents ne sont pas listés : DIF-03).
CREATE TABLE VOTE (
    id_scrutin             TEXT NOT NULL REFERENCES SCRUTIN (id_scrutin),
    id_depute              TEXT REFERENCES DEPUTE (id_depute),  -- NULL = hors CSV (membre inconnu)
    id_acteur_source       TEXT NOT NULL,      -- acteurRef « PA… »
    organe_ref             TEXT,               -- groupe au moment du vote (PO…), non utilisé en gold (D19)
    position               TEXT NOT NULL CHECK (position IN ('pour', 'contre', 'abstention', 'non-votant')),
    position_majoritaire   TEXT,               -- position majoritaire du bloc de groupe dans le JSON
    par_delegation         INTEGER CHECK (par_delegation IN (0, 1)),
    cause_position_vote    TEXT,               -- MG, PSE…
    a_vote                 INTEGER NOT NULL CHECK (a_vote IN (0, 1)),
    vote_comme_groupe      INTEGER CHECK (vote_comme_groupe IN (0, 1)),  -- NULL pour les MOC et les non-votants
    PRIMARY KEY (id_scrutin, id_acteur_source)
);

-- Table technique : lignes écartées ou signalées par une règle de qualité.
CREATE TABLE REJET (
    table_cible  TEXT NOT NULL,                -- INTERVENTION, VOTE…
    cle_source   TEXT,                         -- identifiant de la ligne bronze
    regle        TEXT NOT NULL,                -- code court : ORATEUR_HORS_CSV, ORATEUR_HORS_PARAGRAPHE…
    motif        TEXT,
    action       TEXT NOT NULL CHECK (action IN ('écartée', 'gardée en membre inconnu')),
    source_fichier TEXT
);
