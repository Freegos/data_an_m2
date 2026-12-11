"""MAQUETTE du gold, hors chaîne livrée : sert seulement à développer le tableau de bord avant 03_gold.fmw.

Lit le BRONZE FME (data/bronze/bronze.sqlite, contrat de fme/guide_fme.md §1) et écrit une base conforme à
scripts/sql/ddl_gold.sql. Le tableau de bord n'en dépend pas : il lit les agrégats calculés depuis N'IMPORTE QUEL gold
conforme au DDL ; dès que fme/03_gold.fmw existe, on recalcule les agrégats sur data/gold/gold.sqlite.
Règles simplifiées, à remplacer par fme/02_silver.fmw + fme/03_gold.fmw :
- genre = civilité majoritaire de l'orateur (« M. » / « Mme », espace insécable normalisée) ;
- intervention = suite de paragraphes d'un même député, les interruptions ne la coupent pas (fusion) ;
- présidence de séance exclue (roledebat = president ou « M. le président » / « Mme la présidente ») ;
- interrompu = orateur de l'intervention en cours ; interruption à plusieurs : une ligne par orateur (D32) ;
- orateurs hors référentiel et collectifs = membre inconnu (0) ; groupe actuel du CSV (D19) ;
- votes : a_vote = pour/contre/abstention ; a_vote_comme_groupe NULL si non-votant, motion de censure (Q2, Q3)
  ou bloc de groupe ambigu (organeRef fictif PO0 dans 12 scrutins, DIF-26).

Usage : py -I dashboard/maquette_gold.py data/bronze/bronze.sqlite dashboard/provisoire/gold_maquette.sqlite
"""
import html
import re
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

BRONZE, GOLD = Path(sys.argv[1]), Path(sys.argv[2])
DDL = Path(__file__).resolve().parents[1] / "scripts" / "sql" / "ddl_gold.sql"
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
RE_PRESIDENT = re.compile(r"^(M\.|Mme)\s+l[ae]\s+président", re.I)
RE_ITALIQUE = re.compile(r"<italique>.*?</italique>", re.S)
RE_BALISE = re.compile(r"<[^>]+>")
RE_MOT = re.compile(r"\w+(?:[’'-]\w+)*")

b = sqlite3.connect(BRONZE)
q = lambda sql: pd.read_sql_query(sql, b)  # noqa: E731


def nb_mots(texte):
    if not isinstance(texte, str) or not texte:
        return 0
    t = html.unescape(RE_BALISE.sub(" ", RE_ITALIQUE.sub(" ", texte)))
    return len(RE_MOT.findall(t))


def civilite(nom):
    nom = nom.replace("\xa0", " ").strip() if isinstance(nom, str) else ""
    if nom.startswith("Mme "):
        return "F"
    if nom.startswith("M. "):
        return "M"
    return None


def creneau(h):
    if h is None:
        return "inconnu"
    return "matin" if h < 14 else ("après-midi" if h < 21 else "soir")


# ---------------------------------------------------------------- groupes et députés
dep = q("select identifiant, region, departement, num_circonscription, groupe_complet, groupe_abrege from B_DEPUTE")
dep["identifiant"] = dep["identifiant"].astype(str).str.replace(r"\.0$", "", regex=True)
dep["acteur"] = "PA" + dep["identifiant"]
groupes = dep[["groupe_abrege", "groupe_complet"]].drop_duplicates().sort_values("groupe_abrege").reset_index(drop=True)
groupes["groupe_id"] = range(1, len(groupes) + 1)
d_groupe = pd.concat([pd.DataFrame([{"groupe_id": 0, "groupe_abrege": "inconnu", "groupe_complet": "inconnu"}]), groupes])

ora = q("select o.nom, o.id from B_ORATEUR o")
ora["genre"] = ora["nom"].map(civilite)
ora = ora.dropna(subset=["genre", "id"])
genre = ora.groupby("id")["genre"].agg(lambda s: s.value_counts().idxmax())
dep["genre"] = dep["identifiant"].astype(str).map(genre).fillna("non déterminé")
dep = dep.merge(groupes[["groupe_abrege", "groupe_id"]], on="groupe_abrege")
dep = dep.sort_values("acteur").reset_index(drop=True)
dep["depute_id"] = range(1, len(dep) + 1)
d_depute = pd.concat([pd.DataFrame([{"depute_id": 0, "genre": "non déterminé", "groupe_id": 0, "groupe_abrege": "inconnu",
                                     "num_circonscription": None, "departement": None, "region": None}]),
                      dep[["depute_id", "genre", "groupe_id", "groupe_abrege", "num_circonscription", "departement", "region"]]])
ID = dict(zip(dep["acteur"], dep["depute_id"]))
GRP = dict(zip(dep["depute_id"], dep["groupe_id"]))
GRP[0] = 0

# ---------------------------------------------------------------- dates (ouverture de séance)
sea = q("select s.uid, r.seance_ref, s.date_seance, s.session from B_SEANCE s join B_SEANCE_REF r using (uid)")
dates = {}


def date_heure_id(dt, session=None):
    key = dt.isoformat() if dt else None
    if key not in dates:
        dates[key] = {"date_heure_id": len(dates) + 1 if key else 0, "date_heure": key,
                      "date": dt.date().isoformat() if dt else None, "heure": dt.hour if dt else None,
                      "creneau": creneau(dt.hour if dt else None), "jour_semaine": JOURS[dt.weekday()] if dt else None,
                      "mois": dt.strftime("%Y-%m") if dt else None,
                      "session": re.sub(r"\s+-", "-", session) if session else None}
    return dates[key]["date_heure_id"]


date_heure_id(None)
SEANCE_DH, REF_DH = {}, {}
for r in sea.itertuples():
    dt = datetime.strptime(str(r.date_seance)[:14], "%Y%m%d%H%M%S")
    SEANCE_DH[r.uid] = REF_DH[r.seance_ref] = date_heure_id(dt, r.session)

# ---------------------------------------------------------------- interventions et interruptions
par = q("""select p.uid_compte_rendu, cast(p.ordre_absolu_seance as int) ordre, cast(p.id_syceron as int) syc,
                  p.code_grammaire, p.roledebat, p.texte, o.rang, o.nom, o.id
           from B_PARAGRAPHE p join B_ORATEUR o on o.uid_compte_rendu = p.uid_compte_rendu and o.xml_parent_id = p.xml_id
           order by p.uid_compte_rendu, ordre, syc, cast(o.rang as int)""")
interventions, interruptions = [], []
cur_seance, cur_dep, cur_idx, last_key = None, None, None, None
for r in par.itertuples(index=False):
    if r.uid_compte_rendu != cur_seance:
        cur_seance, cur_dep, cur_idx = r.uid_compte_rendu, None, None
    nom = r.nom.replace("\xa0", " ") if isinstance(r.nom, str) else ""
    president = r.roledebat == "president" or bool(RE_PRESIDENT.match(nom))
    depute = ID.get("PA" + str(r.id), 0) if isinstance(r.id, str) and r.id else 0
    dh = SEANCE_DH[r.uid_compte_rendu]
    key = (r.uid_compte_rendu, r.syc)
    if isinstance(r.code_grammaire, str) and r.code_grammaire.startswith("INTERRUPTION"):
        if not president:
            interruptions.append({"date_heure_id": dh, "depute_interrompant_id": depute,
                                  "depute_interrompu_id": cur_dep if cur_dep is not None else 0,
                                  "groupe_id": GRP.get(depute, 0), "nb_interruptions": 1, "nb_mots": nb_mots(r.texte)})
        continue
    if key == last_key:          # orateurs suivants d'un paragraphe hors interruption : déjà compté
        continue
    last_key = key
    if president:
        cur_dep, cur_idx = None, None
        continue
    if depute == cur_dep and cur_idx is not None:    # même orateur : morceau de la même intervention
        interventions[cur_idx]["nb_mots"] += nb_mots(r.texte)
    else:
        interventions.append({"date_heure_id": dh, "depute_id": depute, "groupe_id": GRP.get(depute, 0),
                              "nb_interventions": 1, "nb_mots": nb_mots(r.texte)})
        cur_dep, cur_idx = depute, len(interventions) - 1

# ---------------------------------------------------------------- votes
vot = q("""select v.scrutin_uid, v.organe_ref, v.position, v.acteur_ref, s.code_type_vote, s.seance_ref, s.date_scrutin,
                  g.position_majoritaire
           from B_VOTANT v join B_SCRUTIN s on s.uid = v.scrutin_uid
           left join (select scrutin_uid, organe_ref,     -- PO0 fictif dans 12 scrutins : bloc ambigu -> NULL
                             case when count(*) = 1 then max(position_majoritaire) end position_majoritaire
                      from B_SCRUTIN_GROUPE group by 1, 2) g on g.scrutin_uid = v.scrutin_uid and g.organe_ref = v.organe_ref""")
vot["depute_id"] = vot["acteur_ref"].map(ID).fillna(0).astype(int)
vot["groupe_id"] = vot["depute_id"].map(GRP).fillna(0).astype(int)
for ref, d in vot[["seance_ref", "date_scrutin"]].drop_duplicates().itertuples(index=False):
    if ref not in REF_DH:
        REF_DH[ref] = date_heure_id(datetime.strptime(d, "%Y-%m-%d").replace(hour=0)) if d else 0
vot["date_heure_id"] = vot["seance_ref"].map(REF_DH).fillna(0).astype(int)
SENS = {"pours": "pour", "contres": "contre", "abstentions": "abstention"}
vot["a_vote"] = vot["position"].isin(SENS).astype(int)
aligne = vot["position"].map(SENS) == vot["position_majoritaire"]
vot["a_vote_comme_groupe"] = aligne.astype("Int64").where((vot["a_vote"] == 1) & (vot["code_type_vote"] != "MOC")
                                                           & vot["position_majoritaire"].notna())
vot = vot.rename(columns={"scrutin_uid": "scrutin_ref", "code_type_vote": "type_scrutin"})

# ---------------------------------------------------------------- écriture conforme au DDL
if GOLD.exists():
    GOLD.unlink()
GOLD.parent.mkdir(parents=True, exist_ok=True)
g = sqlite3.connect(GOLD)
g.executescript(DDL.read_text(encoding="utf-8"))
pd.DataFrame(dates.values()).to_sql("D_DATE_HEURE", g, if_exists="append", index=False)
d_groupe.to_sql("D_GROUPE", g, if_exists="append", index=False)
d_depute.to_sql("D_DEPUTE", g, if_exists="append", index=False)
pd.DataFrame(interventions).to_sql("F_INTERVENTION", g, if_exists="append", index=False)
pd.DataFrame(interruptions).to_sql("F_INTERRUPTION", g, if_exists="append", index=False)
vot[["date_heure_id", "depute_id", "groupe_id", "scrutin_ref", "type_scrutin", "a_vote", "a_vote_comme_groupe"]].to_sql(
    "F_VOTE", g, if_exists="append", index=False)
g.commit()
for t in ("D_DATE_HEURE", "D_GROUPE", "D_DEPUTE", "F_INTERVENTION", "F_INTERRUPTION", "F_VOTE"):
    print(f"{t:16}", g.execute(f"select count(*) from {t}").fetchone()[0])
print("genre :", dict(g.execute("select genre, count(*) from D_DEPUTE where depute_id > 0 group by 1").fetchall()))
