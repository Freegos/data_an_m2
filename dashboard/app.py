"""Tableau de bord « Qui parle à l'Assemblée ? » (spécification : dashboard/specification.md, D31).

Lit UNIQUEMENT dashboard/agregats.sqlite, calculé par build_agregats.py à partir d'un gold conforme à
scripts/sql/ddl_gold.sql. Aucune donnée par député. Lancement local : streamlit run dashboard/app.py
"""
import sqlite3
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

AGREGATS = Path(__file__).resolve().parent / "agregats.sqlite"
CRENEAUX = ["matin", "après-midi", "soir"]
COULEURS = alt.Scale(domain=["F", "M"], range=["#b8336a", "#2b6cb0"])
LIBELLE_GENRE = {"F": "Députées", "M": "Députés"}

st.set_page_config(page_title="Qui parle à l'Assemblée ?", page_icon="🏛️", layout="wide")


@st.cache_data
def charger():
    with sqlite3.connect(AGREGATS) as c:
        noms = [r[0] for r in c.execute("select name from sqlite_master where type = 'table'")]
        return {n: pd.read_sql_query(f"select * from {n}", c) for n in noms}


T = charger()
META = dict(zip(T["A_META"].cle, T["A_META"].valeur))
SEUIL = int(META.get("seuil_effectif", 5))
IC = T["A_IC"]


# ---------------------------------------------------------------- outils
def ic(indicateur, portee_type="global", portee="Assemblée"):
    r = IC[(IC.indicateur == indicateur) & (IC.portee_type == portee_type) & (IC.portee == portee)]
    return None if r.empty else r.iloc[0]


def lecture(indice, bas=None, haut=None):
    """Phrase d'interprétation d'un indice de représentation."""
    if pd.isna(indice):
        return "Effectif insuffisant."
    ecart = (indice - 1) * 100
    sens = "plus" if ecart > 0 else "moins"
    txt = "proportionnel à leur nombre" if abs(ecart) < 1 else f"{abs(ecart):.0f} % de {sens} que leur poids"
    if bas is not None and not pd.isna(bas):
        sig = "écart significatif" if (bas > 1 or haut < 1) else "écart non significatif (l'intervalle contient 1)"
        return f"{txt} ; IC 95 % [{bas:.2f} – {haut:.2f}] : {sig}."
    return txt + "."


def indice(part_activite, part_attendue):
    return part_activite / part_attendue if part_attendue else float("nan")


def filtrer(df, col_groupe="groupe_abrege", col_region="region", col_mois="mois"):
    out = df
    if col_groupe and groupes_sel:
        out = out[out[col_groupe].isin(groupes_sel)]
    if col_region and regions_sel:
        out = out[out[col_region].isin(regions_sel)]
    if col_mois and col_mois in out:
        out = out[(out[col_mois] >= mois_sel[0]) & (out[col_mois] <= mois_sel[1])]
    return out


def sieges(df_dep):
    nf, nm = df_dep.loc[df_dep.genre == "F", "nb_deputes"].sum(), df_dep.loc[df_dep.genre == "M", "nb_deputes"].sum()
    return nf, nm, (nf / (nf + nm) if nf + nm else float("nan"))


def barres_indice(df, x, titre, avec_ic=True):
    """Barres d'indice + barres d'erreur (IC) + ligne de référence à 1."""
    base = alt.Chart(df).encode(x=alt.X(f"{x}:N", sort=None, title=None))
    barres = base.mark_bar(color="#b8336a", opacity=0.8).encode(
        y=alt.Y("indice:Q", title="Indice de représentation", scale=alt.Scale(zero=True)),
        tooltip=[x, alt.Tooltip("indice:Q", format=".2f")] + (
            [alt.Tooltip("ic_bas:Q", format=".2f"), alt.Tooltip("ic_haut:Q", format=".2f")] if avec_ic and "ic_bas" in df else []))
    couches = [barres]
    if avec_ic and "ic_bas" in df and df["ic_bas"].notna().any():
        couches.append(base.mark_errorbar(color="black").encode(y="ic_bas:Q", y2="ic_haut:Q"))
    couches.append(alt.Chart(pd.DataFrame({"y": [1]})).mark_rule(strokeDash=[5, 3], color="gray").encode(y="y:Q"))
    return alt.layer(*couches).properties(title=titre, height=300)


def boites(dist, titre, format_axe=None):
    """Boîtes à moustaches reconstruites à partir des quantiles publiés (q10, q25, q50, q75, q90)."""
    enc_y = alt.Y("groupe_abrege:N", title=None)
    x_kw = {"title": None, "axis": alt.Axis(format=format_axe)} if format_axe else {"title": None}
    base = alt.Chart(dist).encode(y=enc_y, color=alt.Color("genre:N", scale=COULEURS, legend=alt.Legend(title="Genre")),
                                  yOffset="genre:N")
    return alt.layer(
        base.mark_rule().encode(x=alt.X("q10:Q", **x_kw), x2="q90:Q"),
        base.mark_bar(size=10).encode(x="q25:Q", x2="q75:Q"),
        base.mark_tick(color="black", size=12).encode(x="q50:Q"),
    ).properties(title=titre, height=max(160, 40 * dist.groupe_abrege.nunique()))


# ---------------------------------------------------------------- en-tête et filtres
st.title("🏛️ Qui parle à l'Assemblée ?")
st.caption("Genre et activité parlementaire, 17e législature. Données ouvertes de l'Assemblée nationale (Licence ouverte).")
if META.get("provisoire") == "oui":
    st.warning(f"**Données provisoires** : agrégats calculés à partir d'une **maquette** du gold ({META.get('source')}), "
               "en attendant l'entrepôt produit par la chaîne FME. Les chiffres peuvent encore changer.", icon="🚧")

dep_all = T["A_DEPUTES"]
with st.sidebar:
    st.header("Filtres")
    groupes = sorted(dep_all.groupe_abrege.dropna().unique())
    regions = sorted(dep_all.region.dropna().unique())
    mois = sorted(T["A_PAROLE"].mois.dropna().unique())
    groupes_sel = st.multiselect("Groupe politique", groupes, placeholder="Tous")
    regions_sel = st.multiselect("Région", regions, placeholder="Toutes")
    mois_sel = st.select_slider("Période", options=mois, value=(mois[0], mois[-1]))
    filtre_actif = bool(groupes_sel or regions_sel or mois_sel != (mois[0], mois[-1]))
    st.caption("Les intervalles de confiance (IC 95 %) portent sur l'Assemblée entière ; avec un filtre, seuls les indices "
               "ponctuels sont recalculés.")
    st.divider()
    st.caption(f"Agrégats calculés le {META.get('date_calcul')} ; source : {META.get('source')}.")

dep_f = filtrer(dep_all, col_mois=None)
NF, NM, PART_SIEGES = sieges(dep_f)

accueil, parole, interruptions, votes, methode = st.tabs(
    ["En bref", "Parole", "Interruptions", "Votes", "Données et méthode"])

# ---------------------------------------------------------------- accueil
with accueil:
    st.subheader("Les députées pèsent-elles autant que les députés ?")
    st.markdown("**Indice de représentation** = part des femmes dans l'activité ÷ part des femmes attendue. "
                "**1 = proportionnel** ; 0,90 = 10 % de moins que leur poids ; 1,10 = 10 % de plus.")
    c1, c2, c3 = st.columns(3)
    for col, (cle, titre, aide) in zip((c1, c2, c3), [
        ("interventions", "Prise de parole", "Part des interventions ÷ part des sièges."),
        ("interruptions_subies", "Interruptions subies", "Part parmi les interrompus ÷ part parmi les interventions."),
        ("votes_sps", "Participation aux votes solennels", "Part des votes émis ÷ part des sièges."),
    ]):
        r = ic(cle)
        with col:
            if r is not None:
                st.metric(titre, f"{r.valeur:.2f}", help=aide)
                st.caption(lecture(r.valeur, r.ic_bas, r.ic_haut))
    r = ic("interventions")
    if r is not None:
        st.info(f"Assemblée entière : **{int(r.n_femmes)} députées** et **{int(r.n_hommes)} députés** de genre connu. "
                "Point de comparaison (Arcom, 2023) : à la télévision et à la radio, les femmes représentent 43 % des "
                "personnes présentes mais 34 % du temps de parole.")
    st.caption("Lecture descriptive : un indice inférieur à 1 ne dit rien des causes (fonctions occupées, "
               "répartition des rôles dans les groupes…). Voir l'onglet « Données et méthode ».")

# ---------------------------------------------------------------- parole
with parole:
    st.subheader("Question 1 : prennent-elles la parole en proportion de leur nombre, selon l'heure de la séance ?")
    p = filtrer(T["A_PAROLE"])
    tot = p.groupby("genre")[["nb_interventions", "nb_mots"]].sum()
    if {"F", "M"} <= set(tot.index) and PART_SIEGES == PART_SIEGES:
        part_i = tot.loc["F", "nb_interventions"] / tot.loc[["F", "M"], "nb_interventions"].sum()
        part_m = tot.loc["F", "nb_mots"] / tot.loc[["F", "M"], "nb_mots"].sum()
        a, b, c = st.columns(3)
        a.metric("Part des sièges (femmes)", f"{PART_SIEGES:.0%}", help=f"{NF} députées, {NM} députés")
        b.metric("Part des interventions", f"{part_i:.0%}", f"indice {indice(part_i, PART_SIEGES):.2f}", delta_color="off")
        c.metric("Part des mots", f"{part_m:.0%}", f"indice {indice(part_m, PART_SIEGES):.2f}", delta_color="off")

        lignes = []
        for cr in CRENEAUX:
            s = p[p.creneau == cr].groupby("genre")[["nb_interventions", "nb_mots"]].sum()
            for mesure, colm in (("interventions", "nb_interventions"), ("mots", "nb_mots")):
                if {"F", "M"} <= set(s.index):
                    v = indice(s.loc["F", colm] / s.loc[["F", "M"], colm].sum(), PART_SIEGES)
                    r = None if filtre_actif else ic(f"{mesure}_{cr}")
                    lignes.append({"créneau": cr, "mesure": mesure, "indice": v,
                                   "ic_bas": r.ic_bas if r is not None else None, "ic_haut": r.ic_haut if r is not None else None})
        dfc = pd.DataFrame(lignes)
        g1, g2 = st.columns(2)
        with g1:
            st.altair_chart(barres_indice(dfc[dfc.mesure == "interventions"], "créneau",
                                          "Interventions : indice par créneau"), width="stretch")
        with g2:
            st.altair_chart(barres_indice(dfc[dfc.mesure == "mots"], "créneau", "Mots : indice par créneau"),
                            width="stretch")
        st.caption("Créneau = heure d'ouverture de la séance (matin < 14 h, après-midi 14 h–21 h, soir ≥ 21 h). "
                   "Ligne pointillée : 1 = proportionnel." + ("" if not filtre_actif else " IC masqués : un filtre est actif."))

        serie = p.groupby(["mois", "genre"]).nb_interventions.sum().unstack()
        if {"F", "M"} <= set(serie.columns):
            serie = pd.DataFrame({"mois": serie.index, "part des interventions": serie.F / (serie.F + serie.M),
                                  "part des sièges": PART_SIEGES}).melt("mois", var_name="série", value_name="part")
            st.altair_chart(alt.Chart(serie).mark_line(point=True).encode(
                x=alt.X("mois:O", title=None), y=alt.Y("part:Q", axis=alt.Axis(format="%"), title="Part des femmes"),
                color=alt.Color("série:N", scale=alt.Scale(range=["#b8336a", "gray"])),
                tooltip=["mois", "série", alt.Tooltip("part:Q", format=".1%")]).properties(
                title="Part des femmes dans les interventions, mois par mois", height=280), width="stretch")
            st.caption("Effet calendaire : pause d'été, pic d'automne (budget). Les mois à faible activité sont plus volatils.")

    d = T["A_DISTRIB"]
    d = d[(d.indicateur == "interventions") & (d.groupe_abrege.isin(["Tous"] + (groupes_sel or groupes)))]
    st.altair_chart(boites(d, "Interventions par député (boîte : quartiles ; trait : médiane ; moustaches : 10e–90e centiles)"),
                    width="stretch")
    st.caption(f"Distribution sur toute la période. Groupes masqués quand un genre y compte moins de {SEUIL} députés.")

    gi = IC[(IC.portee_type == "groupe") & (IC.indicateur == "interventions")].rename(columns={"portee": "groupe", "valeur": "indice"})
    if groupes_sel:
        gi = gi[gi.groupe.isin(groupes_sel)]
    st.altair_chart(barres_indice(gi, "groupe", "À groupe politique égal : indice des interventions dans chaque groupe"),
                    width="stretch")
    st.caption("Chaque indice compare les femmes et les hommes **d'un même groupe** : il neutralise le fait que les groupes "
               "n'ont pas tous la même part de femmes (effet de structure).")

# ---------------------------------------------------------------- interruptions
with interruptions:
    st.subheader("Question 2 : sont-elles plus souvent interrompues, et par qui ?")
    it = T["A_INTERRUPTION"]
    it_f = filtrer(it, col_groupe="groupe_interrompu", col_region="region_interrompu")
    recues = it_f[it_f.genre_interrompu.isin(["F", "M"])].groupby("genre_interrompu").nb_interruptions.sum()
    faites = filtrer(T["A_PAROLE"]).groupby("genre").nb_interventions.sum()
    if {"F", "M"} <= set(recues.index) and {"F", "M"} <= set(faites.index):
        taux = (recues / faites[["F", "M"]]).rename("taux").reset_index().rename(columns={"genre_interrompu": "genre"})
        idx = indice(recues.F / recues.sum(), faites.F / faites[["F", "M"]].sum())
        r = None if filtre_actif else ic("interruptions_subies")
        a, b = st.columns([1, 2])
        with a:
            st.metric("Indice d'interruption subie (femmes)", f"{idx:.2f}")
            st.caption(lecture(idx, r.ic_bas if r is not None else None, r.ic_haut if r is not None else None))
            st.caption("Part des femmes parmi les interrompus ÷ part des femmes parmi les interventions : "
                       "1 = interrompues en proportion de leur prise de parole.")
        with b:
            taux["libellé"] = taux.genre.map(LIBELLE_GENRE)
            st.altair_chart(alt.Chart(taux).mark_bar().encode(
                x=alt.X("taux:Q", title="Interruptions subies pour 100 interventions", axis=alt.Axis(format=".0%")),
                y=alt.Y("libellé:N", title=None), color=alt.Color("genre:N", scale=COULEURS, legend=None),
                tooltip=["libellé", alt.Tooltip("taux:Q", format=".1%")]).properties(height=140), width="stretch")

    st.markdown("**Par qui ?** Part des femmes parmi les personnes interrompues, selon le groupe de l'interrompant, "
                "rapportée à leur part dans les interventions (attendu si chacun interrompait au hasard).")
    attendu = faites.get("F", 0) / faites[["F", "M"]].sum() if {"F", "M"} <= set(faites.index) else float("nan")
    pg = filtrer(it[it.genre_interrompu.isin(["F", "M"])], col_groupe=None, col_region="region_interrompu")
    pg = pg[pg.groupe_interrompant != "inconnu"].groupby(["groupe_interrompant", "genre_interrompu"]).nb_interruptions.sum().unstack().fillna(0)
    if {"F", "M"} <= set(pg.columns):
        pg = pd.DataFrame({"groupe": pg.index, "nb": pg.F + pg.M, "indice": (pg.F / (pg.F + pg.M)) / attendu})
        pg = pg[pg.nb >= 100]
        st.altair_chart(barres_indice(pg, "groupe", "Indice « interrompt des femmes » par groupe de l'interrompant", avec_ic=False),
                        width="stretch")
        st.caption("Groupes ayant lancé au moins 100 interruptions. > 1 : ce groupe interrompt davantage les femmes que leur "
                   "poids dans les débats. Interruptions à plusieurs : une par orateur (D32).")

    st.markdown("**Par région** (bonus) : interruptions **par député** de la région, en tant qu'interrompant et en tant qu'interrompu.")
    dr = dep_all[dep_all.genre.isin(["F", "M"])].groupby("region").nb_deputes.sum()
    fa = filtrer(it, col_groupe="groupe_interrompant", col_region=None).groupby("region_interrompant").nb_interruptions.sum()
    su = filtrer(it, col_groupe="groupe_interrompu", col_region=None).groupby("region_interrompu").nb_interruptions.sum()
    reg = pd.DataFrame({"députés": dr, "interrompt (par député)": fa / dr, "est interrompu (par député)": su / dr}).dropna(subset=["députés"])
    reg["petit effectif"] = reg["députés"] < 10
    st.dataframe(reg.sort_values("députés", ascending=False).style.format(
        {"interrompt (par député)": "{:.1f}", "est interrompu (par député)": "{:.1f}", "députés": "{:.0f}"}), width="stretch")
    st.caption("Toujours rapporté au nombre de députés de la région. La région est liée à la couleur politique : comparer "
               "à groupe égal (filtre « Groupe politique »). Petites régions (Corse, outre-mer, Français de l'étranger) peu fiables.")

# ---------------------------------------------------------------- votes
with votes:
    st.subheader("Question 3 : participent-elles autant aux votes, et suivent-elles autant leur groupe ?")
    types = {"Scrutins solennels (SPS)": ["SPS"], "Scrutins ordinaires (SPO)": ["SPO"], "Motions de censure (MOC)": ["MOC"],
             "Tous les scrutins": None}
    choix = st.radio("Scrutins", list(types), horizontal=True)
    v = filtrer(T["A_VOTE"])
    s = T["A_SCRUTINS"]
    s = s[(s.mois >= mois_sel[0]) & (s.mois <= mois_sel[1])]
    if types[choix]:
        v, s = v[v.type_scrutin.isin(types[choix])], s[s.type_scrutin.isin(types[choix])]
    nb_scr = s.nb_scrutins.sum()
    agg = v.groupby("genre")[["nb_votes", "nb_alignes", "nb_alignables"]].sum()
    if {"F", "M"} <= set(agg.index) and nb_scr:
        part = {"F": agg.loc["F", "nb_votes"] / (NF * nb_scr), "M": agg.loc["M", "nb_votes"] / (NM * nb_scr)}
        alig = {g: agg.loc[g, "nb_alignes"] / agg.loc[g, "nb_alignables"] if agg.loc[g, "nb_alignables"] else float("nan") for g in "FM"}
        part_votes = agg.loc["F", "nb_votes"] / agg.loc[["F", "M"], "nb_votes"].sum()
        idx = indice(part_votes, PART_SIEGES)
        r = ic("votes_sps") if (choix.startswith("Scrutins solennels") and not filtre_actif) else None
        a, b, c = st.columns(3)
        a.metric("Participation des députées", f"{part['F']:.0%}", help=f"{nb_scr} scrutins")
        b.metric("Participation des députés", f"{part['M']:.0%}")
        c.metric("Indice de participation (femmes)", f"{idx:.2f}")
        st.caption(lecture(idx, r.ic_bas if r is not None else None, r.ic_haut if r is not None else None) +
                   " Participation = votes émis ÷ (députés × scrutins) : les absents ne sont pas listés dans la source ; "
                   "les députés arrivés en cours de législature sont comptés sur toute la période.")
        a, b = st.columns(2)
        a.metric("Votent comme leur groupe : députées", f"{alig['F']:.1%}")
        b.metric("Votent comme leur groupe : députés", f"{alig['M']:.1%}")
        st.caption("Sur les votes exprimés (pour, contre, abstention), hors motions de censure et hors 12 scrutins au groupe "
                   "non identifiable (DIF-26).")

        ag = v[v.genre.isin(["F", "M"])].groupby(["groupe_abrege", "genre"])[["nb_alignes", "nb_alignables"]].sum().reset_index()
        ag = ag[ag.nb_alignables > 0]
        ag["taux"] = ag.nb_alignes / ag.nb_alignables
        st.altair_chart(alt.Chart(ag).mark_bar().encode(
            y=alt.Y("groupe_abrege:N", title=None), yOffset="genre:N",
            x=alt.X("taux:Q", title="Part des votes conformes à la position du groupe", axis=alt.Axis(format="%"),
                    scale=alt.Scale(domain=[0.5, 1])),
            color=alt.Color("genre:N", scale=COULEURS), tooltip=["groupe_abrege", "genre", alt.Tooltip("taux:Q", format=".1%")]
        ).properties(title="Alignement sur le groupe, à groupe égal", height=420), width="stretch")

        sm = s.groupby("mois").nb_scrutins.sum()
        vm = v[v.genre.isin(["F", "M"])].groupby(["mois", "genre"]).nb_votes.sum().unstack()
        if {"F", "M"} <= set(vm.columns):
            serie = pd.DataFrame({"mois": vm.index, "F": vm.F / (NF * sm.reindex(vm.index)), "M": vm.M / (NM * sm.reindex(vm.index))}
                                 ).melt("mois", var_name="genre", value_name="participation").dropna()
            st.altair_chart(alt.Chart(serie).mark_line(point=True).encode(
                x=alt.X("mois:O", title=None), y=alt.Y("participation:Q", axis=alt.Axis(format="%")),
                color=alt.Color("genre:N", scale=COULEURS), tooltip=["mois", "genre", alt.Tooltip("participation:Q", format=".1%")]
            ).properties(title="Participation mois par mois", height=280), width="stretch")

    d = T["A_DISTRIB"]
    ind = "participation_sps" if choix.startswith("Scrutins solennels") else "participation_tous"
    d = d[(d.indicateur == ind) & (d.groupe_abrege.isin(["Tous"] + (groupes_sel or groupes)))]
    st.altair_chart(boites(d, "Participation par député (toute la période)", format_axe="%"), width="stretch")

# ---------------------------------------------------------------- méthode
with methode:
    st.subheader("Données et méthode")
    st.markdown("""
**Sources** : data.assemblee-nationale.fr (Licence ouverte), téléchargées le 18/11/2026 : députés en exercice (CSV),
comptes rendus des débats (665 séances, XML), scrutins et votes nominatifs (9 969 scrutins, JSON).

**Chaîne** : FME, architecture en médaillon. **Bronze** (copie fidèle, lecture directe dans les zip) → **silver**
(nettoyage, règles de qualité, table des rejets) → **gold** (schéma en étoile : faits F_INTERVENTION, F_INTERRUPTION,
F_VOTE ; dimensions DATE_HEURE, DEPUTE, GROUPE). Ce tableau de bord ne lit que des **agrégats** calculés à partir du gold :
aucune ligne par député n'est publiée.

**Définitions**
- *Indice de représentation* : part des femmes dans l'activité ÷ part attendue (sièges, ou interventions pour les
  interruptions). 1 = proportionnel.
- *Intervalle de confiance à 95 %* : bootstrap sur les **députés** (1 000 rééchantillonnages, stratifiés par genre),
  car les interventions d'un même député ne sont pas indépendantes.
- *Genre* : déduit de la civilité (« M. », « Mme ») dans les débats ; « non déterminé » pour les députés n'ayant jamais
  parlé (exclus des indices).
- *Intervention* : prise de parole d'un député identifié, morceaux interrompus fusionnés, présidence de séance exclue.
- *Interrompu* : orateur en cours au moment de l'interruption ; interruption à plusieurs : une par orateur.
- *Créneau* : heure d'ouverture de la séance (matin < 14 h, après-midi 14 h–21 h, soir ≥ 21 h).

**Limites** : groupe politique **actuel** (pas d'historique) ; genre déduit de la civilité ; heure de séance et non
d'intervention ; absents non listés dans les votes ; résultats **descriptifs**, sans interprétation causale.
""")
    st.markdown("**Comptages**")
    st.dataframe(T["A_METHODE"].rename(columns={"libelle": "élément", "valeur": "nombre"}), hide_index=True, width="stretch")
    st.markdown("**Provenance des agrégats**")
    st.dataframe(T["A_META"], hide_index=True, width="stretch")
