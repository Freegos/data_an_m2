"""Calcule les agrégats publiables du tableau de bord à partir d'un gold conforme à scripts/sql/ddl_gold.sql.

Usage : py -I dashboard/build_agregats.py <gold.sqlite> <agregats.sqlite> [provisoire]
  - cible : py -I dashboard/build_agregats.py data/gold/gold.sqlite dashboard/data/agregats.sqlite
  - en attendant le gold FME : py -I dashboard/build_agregats.py dashboard/provisoire/gold_maquette.sqlite dashboard/data/agregats.sqlite provisoire

Ne publie AUCUNE ligne par député (D31) : uniquement des sommes par genre x groupe x région x mois x créneau,
des quantiles par genre (et par groupe si au moins 5 députés), et des indices avec IC à 95 % par bootstrap
sur les députés (dashboard/specification.md §1).
"""
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

GOLD, OUT = Path(sys.argv[1]), Path(sys.argv[2])
PROVISOIRE = len(sys.argv) > 3 and sys.argv[3] == "provisoire"
B = 1000
SEUIL = 5
rng = np.random.default_rng(2026)
g = sqlite3.connect(GOLD)
q = lambda sql: pd.read_sql_query(sql, g)  # noqa: E731

dep = q("select depute_id, genre, groupe_abrege, region from D_DEPUTE where depute_id > 0")
deps_fm = dep[dep.genre.isin(["F", "M"])].copy()

# ---------------------------------------------------------------- tables de cubes (filtrables)
a_deputes = dep.groupby(["genre", "groupe_abrege", "region"], dropna=False).size().rename("nb_deputes").reset_index()
a_groupes = q("select groupe_abrege, groupe_complet from D_GROUPE where groupe_id > 0")

a_parole = q("""select d.genre, d.groupe_abrege, d.region, t.mois, t.creneau,
                       sum(f.nb_interventions) nb_interventions, sum(f.nb_mots) nb_mots
                from F_INTERVENTION f join D_DEPUTE d using (depute_id) join D_DATE_HEURE t using (date_heure_id)
                where f.depute_id > 0 group by 1, 2, 3, 4, 5""")

a_interruption = q("""select di.genre genre_interrompu, di.groupe_abrege groupe_interrompu, di.region region_interrompu,
                             da.genre genre_interrompant, da.groupe_abrege groupe_interrompant, da.region region_interrompant,
                             t.mois, sum(f.nb_interruptions) nb_interruptions
                      from F_INTERRUPTION f
                      join D_DEPUTE di on di.depute_id = f.depute_interrompu_id
                      join D_DEPUTE da on da.depute_id = f.depute_interrompant_id
                      join D_DATE_HEURE t using (date_heure_id)
                      group by 1, 2, 3, 4, 5, 6, 7""")

a_vote = q("""select d.genre, d.groupe_abrege, d.region, t.mois, f.type_scrutin,
                     count(*) nb_lignes, sum(f.a_vote) nb_votes,
                     sum(f.a_vote_comme_groupe) nb_alignes, count(f.a_vote_comme_groupe) nb_alignables
              from F_VOTE f join D_DEPUTE d using (depute_id) join D_DATE_HEURE t using (date_heure_id)
              where f.depute_id > 0 group by 1, 2, 3, 4, 5""")

a_scrutins = q("""select t.mois, f.type_scrutin, count(distinct f.scrutin_ref) nb_scrutins
                  from F_VOTE f join D_DATE_HEURE t using (date_heure_id) group by 1, 2""")

a_methode = pd.DataFrame([
    ("Députés (référentiel)", len(dep)),
    ("dont genre non déterminé", int((dep.genre == "non déterminé").sum())),
    ("Interventions (toutes)", int(q("select count(*) n from F_INTERVENTION").n[0])),
    ("dont membre inconnu (ministres, anciens députés, orateurs collectifs)",
     int(q("select count(*) n from F_INTERVENTION where depute_id = 0").n[0])),
    ("Interruptions (une par orateur)", int(q("select count(*) n from F_INTERRUPTION").n[0])),
    ("dont interrompant inconnu", int(q("select count(*) n from F_INTERRUPTION where depute_interrompant_id = 0").n[0])),
    ("dont interrompu inconnu", int(q("select count(*) n from F_INTERRUPTION where depute_interrompu_id = 0").n[0])),
    ("Votes listés", int(q("select count(*) n from F_VOTE").n[0])),
    ("Scrutins", int(q("select count(distinct scrutin_ref) n from F_VOTE").n[0])),
], columns=["libelle", "valeur"])

# ---------------------------------------------------------------- table par député (interne, jamais publiée)
par_dep = deps_fm.set_index("depute_id")
f_int = q("select f.depute_id, t.creneau, f.nb_interventions, f.nb_mots from F_INTERVENTION f join D_DATE_HEURE t using (date_heure_id) where f.depute_id > 0")
par_dep["interventions"] = f_int.groupby("depute_id").nb_interventions.sum()
par_dep["mots"] = f_int.groupby("depute_id").nb_mots.sum()
for c in ("matin", "après-midi", "soir"):
    s = f_int[f_int.creneau == c]
    par_dep[f"interventions_{c}"] = s.groupby("depute_id").nb_interventions.sum()
    par_dep[f"mots_{c}"] = s.groupby("depute_id").nb_mots.sum()
par_dep["interrompu"] = q("select depute_interrompu_id depute_id, count(*) n from F_INTERRUPTION group by 1").set_index("depute_id").n
votes = q("select depute_id, type_scrutin, a_vote, a_vote_comme_groupe from F_VOTE where depute_id > 0")
sps = votes[votes.type_scrutin == "SPS"]
par_dep["votes_sps"] = sps.groupby("depute_id").a_vote.sum()
par_dep["votes_tous"] = votes.groupby("depute_id").a_vote.sum()
par_dep["alignes"] = votes.groupby("depute_id").a_vote_comme_groupe.sum()
par_dep["alignables"] = votes.groupby("depute_id").a_vote_comme_groupe.count()
par_dep = par_dep.fillna(0)
NB_SPS = int(q("select count(distinct scrutin_ref) n from F_VOTE where type_scrutin = 'SPS'").n[0])
NB_TOUS = int(q("select count(distinct scrutin_ref) n from F_VOTE").n[0])


def indices(d):
    """Indices de représentation (part des femmes dans l'activité ÷ part des femmes attendue)."""
    f, m = d[d.genre == "F"], d[d.genre == "M"]
    nf, nm = len(f), len(m)
    if nf == 0 or nm == 0:
        return {}
    sieges = nf / (nf + nm)
    out = {}
    for k in ["interventions", "mots", "interventions_matin", "interventions_après-midi", "interventions_soir",
              "mots_matin", "mots_après-midi", "mots_soir", "votes_sps", "votes_tous"]:
        tot = f[k].sum() + m[k].sum()
        out[k] = (f[k].sum() / tot) / sieges if tot else np.nan
    # interruptions subies : part des femmes parmi les interrompus ÷ part des femmes parmi les interventions
    ti, tv = f.interrompu.sum() + m.interrompu.sum(), f.interventions.sum() + m.interventions.sum()
    out["interruptions_subies"] = (f.interrompu.sum() / ti) / (f.interventions.sum() / tv) if ti and tv and f.interventions.sum() else np.nan
    # alignement : taux femmes ÷ taux hommes
    af, am = f.alignes.sum() / max(f.alignables.sum(), 1), m.alignes.sum() / max(m.alignables.sum(), 1)
    out["alignement"] = af / am if am else np.nan
    return out


def bootstrap(d, portee_type, portee):
    """IC 95 % : rééchantillonnage des députés, stratifié par genre (la part de sièges reste fixe)."""
    rows = []
    point = indices(d)
    if not point:
        return rows
    f_idx, m_idx = np.where(d.genre.values == "F")[0], np.where(d.genre.values == "M")[0]
    sims = {k: [] for k in point}
    for _ in range(B):
        s = d.iloc[np.concatenate([rng.choice(f_idx, len(f_idx)), rng.choice(m_idx, len(m_idx))])]
        for k, v in indices(s).items():
            sims[k].append(v)
    for k, v in point.items():
        lo, hi = np.nanpercentile(sims[k], [2.5, 97.5])
        rows.append((portee_type, portee, k, v, lo, hi, int((d.genre == "F").sum()), int((d.genre == "M").sum())))
    return rows


ic = bootstrap(par_dep, "global", "Assemblée")
for grp, d in par_dep.groupby("groupe_abrege"):
    if (d.genre == "F").sum() >= SEUIL and (d.genre == "M").sum() >= SEUIL:
        ic += bootstrap(d, "groupe", grp)
a_ic = pd.DataFrame(ic, columns=["portee_type", "portee", "indicateur", "valeur", "ic_bas", "ic_haut", "n_femmes", "n_hommes"])

# ---------------------------------------------------------------- distributions par député (quantiles seulement)
dist = []
for ind, col, denom in [("interventions", "interventions", None), ("mots", "mots", None),
                        ("participation_sps", "votes_sps", NB_SPS), ("participation_tous", "votes_tous", NB_TOUS)]:
    for (grp, gen), d in list(par_dep.groupby(["groupe_abrege", "genre"])) + [(("Tous", gen), d) for gen, d in par_dep.groupby("genre")]:
        if len(d) < SEUIL:
            continue
        v = d[col] / denom if denom else d[col]
        dist.append((ind, grp, gen, len(d), *np.percentile(v, [10, 25, 50, 75, 90]), float(v.mean())))
a_distrib = pd.DataFrame(dist, columns=["indicateur", "groupe_abrege", "genre", "n", "q10", "q25", "q50", "q75", "q90", "moyenne"])

# ---------------------------------------------------------------- confidentialité (D34) : aucune case de moins de SEUIL députés
MASQUE = "(masqué)"
n_cell = dep.groupby(["genre", "groupe_abrege", "region"], dropna=False).size()
n_grp = dep.groupby(["genre", "groupe_abrege"]).size()


def masquer(df, genre="genre", groupe="groupe_abrege", region="region"):
    """Généralise (région, puis groupe) toute case genre x groupe x région de moins de SEUIL députés."""
    df = df.copy()
    cle = list(zip(df[genre], df[groupe], df[region]))
    petit_cell = pd.Series([n_cell.get(k, 0) < SEUIL for k in cle], index=df.index)
    petit_grp = pd.Series([n_grp.get(k[:2], 0) < SEUIL for k in cle], index=df.index)
    df.loc[petit_cell, region] = MASQUE
    df.loc[petit_grp, groupe] = MASQUE
    return df


def regrouper(df, cles, mesures):
    return df.groupby(cles, dropna=False)[mesures].sum().reset_index()


a_deputes = regrouper(masquer(a_deputes), ["genre", "groupe_abrege", "region"], ["nb_deputes"])
a_parole = regrouper(masquer(a_parole), ["genre", "groupe_abrege", "region", "mois", "creneau"], ["nb_interventions", "nb_mots"])
a_vote = regrouper(masquer(a_vote), ["genre", "groupe_abrege", "region", "mois", "type_scrutin"],
                   ["nb_lignes", "nb_votes", "nb_alignes", "nb_alignables"])
a_interruption = masquer(masquer(a_interruption, "genre_interrompu", "groupe_interrompu", "region_interrompu"),
                         "genre_interrompant", "groupe_interrompant", "region_interrompant")
a_interruption = regrouper(a_interruption, [c for c in a_interruption.columns if c != "nb_interruptions"], ["nb_interruptions"])
print("cases masquées : régions", int((a_deputes.region == MASQUE).sum()), "| groupes", int((a_deputes.groupe_abrege == MASQUE).sum()))

a_meta = pd.DataFrame([("source", GOLD.name), ("provisoire", "oui" if PROVISOIRE else "non"),
                       ("date_calcul", pd.Timestamp.now().strftime("%Y-%m-%d %H:%M")), ("bootstrap", str(B)),
                       ("nb_scrutins_sps", str(NB_SPS)), ("nb_scrutins", str(NB_TOUS)), ("seuil_effectif", str(SEUIL))],
                      columns=["cle", "valeur"])

# ---------------------------------------------------------------- écriture
if OUT.exists():
    OUT.unlink()
OUT.parent.mkdir(parents=True, exist_ok=True)
o = sqlite3.connect(OUT)
for name, df in [("A_DEPUTES", a_deputes), ("A_PAROLE", a_parole), ("A_INTERRUPTION", a_interruption), ("A_VOTE", a_vote),
                 ("A_SCRUTINS", a_scrutins), ("A_IC", a_ic), ("A_DISTRIB", a_distrib), ("A_METHODE", a_methode), ("A_META", a_meta), ("A_GROUPES", a_groupes)]:
    df.to_sql(name, o, index=False)
    print(f"{name:15} {len(df):7} lignes")
o.commit()
print(a_ic[a_ic.portee_type == "global"].round(3).to_string(index=False))
