"""Fabrique data/bronze/mini_bronze.sqlite : un bronze réduit pour déboguer silver et gold en quelques secondes.

Outil de préparation, hors chaîne livrée (D26). Contenu :
- tables de référence complètes : B_DEPUTE, B_SEANCE, B_SEANCE_REF ;
- 2 séances complètes (paragraphes et orateurs) : la première de la législature et une séance de 2025 ;
- les scrutins de ces 2 séances, plus 3 scrutins à blocs PO0 (DIF-26) et 2 motions de censure (MOC).

Usage (depuis la racine du dépôt) :
    py -I scripts/python/mini_bronze.py
    "C:\\Program Files\\FME\\fme.exe" fme/02_silver.fmw --SourceDataset_SQLITE3 data\\bronze\\mini_bronze.sqlite --DestDataset_SQLITE3 data\\silver\\mini_silver.sqlite
"""
import sqlite3
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
SOURCE = RACINE / "data" / "bronze" / "bronze.sqlite"
CIBLE = RACINE / "data" / "bronze" / "mini_bronze.sqlite"
SEANCES = ("CRSANR5L17S2024D1N001", "CRSANR5L17S2025O1N037")

CIBLE.unlink(missing_ok=True)
c = sqlite3.connect(CIBLE)
c.execute("ATTACH ? AS b", (str(SOURCE),))
tables = [r[0] for r in c.execute("SELECT name FROM b.sqlite_master WHERE type='table' AND name LIKE 'B\\_%' ESCAPE '\\'")]
for t in tables:
    c.execute(f"CREATE TABLE {t} AS SELECT * FROM b.{t} WHERE 0")
for t in ("B_DEPUTE", "B_SEANCE", "B_SEANCE_REF"):
    c.execute(f"INSERT INTO {t} SELECT * FROM b.{t}")
q = ",".join("?" * len(SEANCES))
for t in ("B_PARAGRAPHE", "B_ORATEUR"):
    c.execute(f"INSERT INTO {t} SELECT * FROM b.{t} WHERE uid_compte_rendu IN ({q})", SEANCES)
refs = [r[0] for r in c.execute(f"SELECT seance_ref FROM b.B_SEANCE_REF WHERE uid IN ({q})", SEANCES)]
ids = {r[0] for r in c.execute(f"SELECT uid FROM b.B_SCRUTIN WHERE seance_ref IN ({','.join('?' * len(refs))}) LIMIT 15", refs)}
ids |= {r[0] for r in c.execute("SELECT DISTINCT scrutin_uid FROM b.B_SCRUTIN_GROUPE WHERE organe_ref = 'PO0' LIMIT 3")}
ids |= {r[0] for r in c.execute("SELECT uid FROM b.B_SCRUTIN WHERE code_type_vote = 'MOC' LIMIT 2")}
ids = sorted(ids)
q = ",".join("?" * len(ids))
for t, k in (("B_SCRUTIN", "uid"), ("B_SCRUTIN_GROUPE", "scrutin_uid"), ("B_VOTANT", "scrutin_uid")):
    c.execute(f"INSERT INTO {t} SELECT * FROM b.{t} WHERE {k} IN ({q})", ids)
c.commit()
for t in tables:
    print(t, c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
