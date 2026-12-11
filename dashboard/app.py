"""Tableau de bord « Qui parle à l'Assemblée ? » (spécification : dashboard/specification.md, D31).

Lit UNIQUEMENT dashboard/agregats.sqlite, calculé par build_agregats.py à partir d'un gold conforme à
scripts/sql/ddl_gold.sql. Aucune donnée par député. Lancement local : streamlit run dashboard/app.py
Écrit pour un lecteur qui ne connaît pas la chaîne de données : chaque indicateur est défini en langage courant,
chaque graphique a un « Comment lire » et un « À retenir » calculé à partir des données.
"""
import sqlite3
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

AGREGATS = Path(__file__).resolve().parent / "data" / "agregats.sqlite"
MASQUE = "(masqué)"
CRENEAUX = ["matin", "après-midi", "soir"]
COULEURS = alt.Scale(domain=["Députées", "Députés"], range=["#b8336a", "#2b6cb0"])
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
NOM_GROUPE = dict(zip(T["A_GROUPES"].groupe_abrege, T["A_GROUPES"].groupe_complet)) if "A_GROUPES" in T else {}


# ---------------------------------------------------------------- outils
def nom(abrege):
    return NOM_GROUPE.get(abrege, abrege)


def ic(indicateur, portee_type="global", portee="Assemblée"):
    r = IC[(IC.indicateur == indicateur) & (IC.portee_type == portee_type) & (IC.portee == portee)]
    return None if r.empty else r.iloc[0]


def pct(x):
    return f"{x:.0%}".replace("%", " %")


def ecart_phrase(indice):
    """0,90 -> « 10 % de moins que leur poids »."""
    if pd.isna(indice):
        return "effectif insuffisant"
    e = (indice - 1) * 100
    if abs(e) < 1:
        return "exactement en proportion de leur nombre"
    return f"{abs(e):.0f} % de {'plus' if e > 0 else 'moins'} qu'attendu"


def significatif(bas, haut):
    if bas is None or pd.isna(bas):
        return ""
    if bas > 1 or haut < 1:
        return f" Cet écart est **net** : même en tenant compte du hasard, l'indice reste entre {bas:.2f} et {haut:.2f}."
    return (f" Mais l'écart est **trop faible pour être affirmé** : compte tenu des différences entre députés, "
            f"l'indice pourrait être n'importe où entre {bas:.2f} et {haut:.2f}, donc aussi à 1.")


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
    return int(nf), int(nm), (nf / (nf + nm) if nf + nm else float("nan"))


def comment_lire(texte):
    with st.expander("ℹ️ Comment lire ce graphique"):
        st.markdown(texte)


def a_retenir(texte):
    st.success("**À retenir.** " + texte, icon="🔎")


def barres_indice(df, x, titre, avec_ic=True, x_titre=None):
    """Barres d'indice (+ IC), ligne de référence à 1 ; le nom complet des groupes s'affiche au survol."""
    df = df.copy()
    if "nom_complet" not in df:
        df["nom_complet"] = df[x].map(nom)
    base = alt.Chart(df).encode(x=alt.X(f"{x}:N", sort=None, title=x_titre, axis=alt.Axis(labelAngle=0)))
    tip = [alt.Tooltip("nom_complet:N", title="Nom"), alt.Tooltip("indice:Q", format=".2f", title="Indice")]
    if avec_ic and "ic_bas" in df and df["ic_bas"].notna().any():
        tip += [alt.Tooltip("ic_bas:Q", format=".2f", title="IC bas"), alt.Tooltip("ic_haut:Q", format=".2f", title="IC haut")]
    couleur = alt.condition(alt.datum.indice < 1, alt.value("#b8336a"), alt.value("#2f855a"))
    couches = [base.mark_bar(opacity=0.85).encode(y=alt.Y("indice:Q", title="Indice (1 = proportionnel)"),
                                                   color=couleur, tooltip=tip)]
    if avec_ic and "ic_bas" in df and df["ic_bas"].notna().any():
        couches.append(base.mark_errorbar(color="black").encode(y="ic_bas:Q", y2="ic_haut:Q"))
    couches.append(alt.Chart(pd.DataFrame({"y": [1]})).mark_rule(strokeDash=[5, 3], color="gray", size=2).encode(y="y:Q"))
    return alt.layer(*couches).properties(title=titre, height=300)


def boites(dist, titre, format_axe=None):
    """Boîtes à moustaches reconstruites à partir des quantiles publiés (q10, q25, q50, q75, q90)."""
    dist = dist.copy()
    dist["genre_lib"] = dist.genre.map(LIBELLE_GENRE)
    dist["nom_complet"] = dist.groupe_abrege.map(lambda g: "Assemblée entière" if g == "Tous" else nom(g))
    dist["groupe"] = dist.groupe_abrege.replace({"Tous": "Assemblée"})
    x_kw = {"title": None, "axis": alt.Axis(format=format_axe)} if format_axe else {"title": None}
    tip = [alt.Tooltip("nom_complet:N", title="Groupe"), alt.Tooltip("genre_lib:N", title="Genre"),
           alt.Tooltip("n:Q", title="Nombre de députés"), alt.Tooltip("q50:Q", title="Médiane", format=format_axe or ",.0f"),
           alt.Tooltip("q25:Q", title="Quart inférieur", format=format_axe or ",.0f"),
           alt.Tooltip("q75:Q", title="Quart supérieur", format=format_axe or ",.0f")]
    base = alt.Chart(dist).encode(y=alt.Y("groupe:N", title=None, sort=["Assemblée"]),
                                  color=alt.Color("genre_lib:N", scale=COULEURS, legend=alt.Legend(title=None)),
                                  yOffset="genre_lib:N", tooltip=tip)
    return alt.layer(
        base.mark_rule().encode(x=alt.X("q10:Q", **x_kw), x2="q90:Q"),
        base.mark_bar(size=10).encode(x="q25:Q", x2="q75:Q"),
        base.mark_tick(color="black", size=12, thickness=2).encode(x="q50:Q"),
    ).properties(title=titre, height=max(180, 42 * dist.groupe.nunique()))


# ---------------------------------------------------------------- en-tête et filtres
st.title("🏛️ Qui parle à l'Assemblée ?")
st.caption("Genre et activité parlementaire à l'Assemblée nationale, 17e législature (juillet 2024 – novembre 2026). "
           "Données ouvertes de l'Assemblée nationale (Licence ouverte).")
if META.get("provisoire") == "oui":
    st.warning(f"**Données provisoires** : agrégats calculés à partir d'une **maquette** de l'entrepôt ({META.get('source')}), "
               "en attendant celui produit par la chaîne FME. Les chiffres peuvent encore changer.", icon="🚧")

dep_all = T["A_DEPUTES"]
with st.sidebar:
    st.header("Filtres")
    groupes = sorted(g for g in dep_all.groupe_abrege.dropna().unique() if g != MASQUE)
    regions = sorted(r for r in dep_all.region.dropna().unique() if r != MASQUE)
    mois = sorted(T["A_PAROLE"].mois.dropna().unique())
    groupes_sel = st.multiselect("Groupe politique", groupes, placeholder="Tous", format_func=lambda g: f"{g} – {nom(g)}")
    regions_sel = st.multiselect("Région (de la circonscription)", regions, placeholder="Toutes")
    mois_sel = st.select_slider("Période", options=mois, value=(mois[0], mois[-1]))
    filtre_actif = bool(groupes_sel or regions_sel or mois_sel != (mois[0], mois[-1]))
    st.caption("Les marges d'incertitude (barres noires) sont calculées pour l'Assemblée entière : elles disparaissent "
               "quand un filtre est actif.")
    with st.expander("Sigles des groupes"):
        st.markdown("\n".join(f"- **{g}** : {nom(g)}" for g in groupes))
    st.divider()
    st.caption(f"Agrégats calculés le {META.get('date_calcul')}.")

dep_f = filtrer(dep_all, col_mois=None)
NF, NM, PART_SIEGES = sieges(dep_f)

accueil, parole, interruptions, votes, methode = st.tabs(
    ["En bref", "Parole", "Interruptions", "Votes", "Données et méthode"])

# ---------------------------------------------------------------- accueil
with accueil:
    st.subheader("Les députées pèsent-elles autant que les députés ?")
    st.markdown(
        "Pour chaque activité, on compare **ce que font les femmes** à **ce qu'elles feraient si chacun agissait autant**. "
        "C'est l'**indice de représentation** :\n\n"
        "> *Exemple* : les femmes occupent **38 %** des sièges et font **34 %** des prises de parole. "
        "Indice = 34 ÷ 38 = **0,90** : elles parlent **10 % de moins** que leur nombre le laisserait attendre.\n\n"
        "**1 = exactement proportionnel** · en dessous de 1 : moins qu'attendu · au-dessus de 1 : plus qu'attendu.")
    c1, c2, c3 = st.columns(3)
    for col, (cle, titre, quoi) in zip((c1, c2, c3), [
        ("interventions", "🗣️ Prise de parole", "prennent la parole"),
        ("interruptions_subies", "✋ Interruptions subies", "sont interrompues (compte tenu de leur temps de parole)"),
        ("votes_sps", "🗳️ Votes solennels", "votent"),
    ]):
        r = ic(cle)
        with col:
            if r is not None:
                st.metric(titre, f"{r.valeur:.2f}")
                st.markdown(f"Les députées {quoi} **{ecart_phrase(r.valeur)}**." + significatif(r.ic_bas, r.ic_haut))
    r = ic("interventions")
    if r is not None:
        st.info(f"Assemblée entière : **{int(r.n_femmes)} députées** et **{int(r.n_hommes)} députés** dont le genre est connu. "
                "Point de comparaison (Arcom, 2023) : à la télévision et à la radio, les femmes représentent 43 % des "
                "personnes présentes, mais seulement 34 % du temps de parole.")
    st.caption("Ces chiffres **décrivent** sans **expliquer** : un indice inférieur à 1 peut venir des fonctions occupées "
               "(présidents de groupe ou de commission, rapporteurs…), de la répartition des rôles dans les groupes, etc. "
               "Détails dans chaque onglet et dans « Données et méthode ».")

# ---------------------------------------------------------------- parole
with parole:
    st.subheader("Les députées prennent-elles la parole en proportion de leur nombre, selon l'heure de la séance ?")
    with st.expander("📖 Ce que l'on compte", expanded=True):
        st.markdown(
            "- **Une prise de parole** : chaque fois qu'un député s'exprime dans l'hémicycle (question au gouvernement, "
            "discours, défense d'un amendement, réponse…), même brièvement. S'il est interrompu puis reprend, cela reste "
            "**une seule** prise de parole. La présidence de séance (« La parole est à… ») n'est pas comptée.\n"
            "- **Les mots** : nombre de mots prononcés, sans les indications entre parenthèses du compte rendu "
            "(*Applaudissements*, *Exclamations*…). Cela mesure le **temps de parole**, plus proche de l'indicateur de l'Arcom.\n"
            "- On compare les deux : parler **souvent** n'est pas parler **longtemps**.")
    p = filtrer(T["A_PAROLE"])
    tot = p.groupby("genre")[["nb_interventions", "nb_mots"]].sum()
    if {"F", "M"} <= set(tot.index) and pd.notna(PART_SIEGES):
        part_i = tot.loc["F", "nb_interventions"] / tot.loc[["F", "M"], "nb_interventions"].sum()
        part_m = tot.loc["F", "nb_mots"] / tot.loc[["F", "M"], "nb_mots"].sum()
        a, b, c = st.columns(3)
        a.metric("Sièges occupés par des femmes", pct(PART_SIEGES), help=f"{NF} députées et {NM} députés")
        b.metric("Prises de parole faites par des femmes", pct(part_i), f"indice {indice(part_i, PART_SIEGES):.2f}",
                 delta_color="off", help="Indice = part des prises de parole ÷ part des sièges")
        c.metric("Mots prononcés par des femmes", pct(part_m), f"indice {indice(part_m, PART_SIEGES):.2f}",
                 delta_color="off", help="Indice = part des mots ÷ part des sièges")
        a_retenir(f"Avec {pct(PART_SIEGES)} des sièges, les députées font {pct(part_i)} des prises de parole "
                  f"({ecart_phrase(indice(part_i, PART_SIEGES))}) et prononcent {pct(part_m)} des mots "
                  f"({ecart_phrase(indice(part_m, PART_SIEGES))}).")

        st.markdown("#### Selon l'heure de la séance")
        lignes = []
        for cr in CRENEAUX:
            s = p[p.creneau == cr].groupby("genre")[["nb_interventions", "nb_mots"]].sum()
            for mesure, colm in (("prises de parole", "nb_interventions"), ("mots", "nb_mots")):
                if {"F", "M"} <= set(s.index):
                    v = indice(s.loc["F", colm] / s.loc[["F", "M"], colm].sum(), PART_SIEGES)
                    cle = "interventions" if mesure == "prises de parole" else "mots"
                    r = None if filtre_actif else ic(f"{cle}_{cr}")
                    lignes.append({"créneau": cr, "mesure": mesure, "indice": v, "nom_complet": f"Séances du {cr}",
                                   "ic_bas": r.ic_bas if r is not None else None, "ic_haut": r.ic_haut if r is not None else None})
        dfc = pd.DataFrame(lignes)
        g1, g2 = st.columns(2)
        with g1:
            st.altair_chart(barres_indice(dfc[dfc.mesure == "prises de parole"], "créneau",
                                          "Prises de parole : indice par moment de la journée"), width="stretch")
        with g2:
            st.altair_chart(barres_indice(dfc[dfc.mesure == "mots"], "créneau", "Mots : indice par moment de la journée"),
                            width="stretch")
        comment_lire(
            "- Chaque barre est l'**indice** des séances ouvertes **le matin** (avant 14 h), **l'après-midi** (14 h–21 h) "
            "ou **le soir** (après 21 h, souvent tard dans la nuit).\n"
            "- **Ligne pointillée = 1** : les femmes parlent exactement en proportion de leurs sièges. Barre **rose** : en dessous ; "
            "**verte** : au-dessus.\n"
            "- **Trait noir** : marge d'incertitude. Si elle traverse la ligne pointillée, la différence avec 1 n'est pas "
            "assurée (elle pourrait venir de quelques députés très actifs).\n"
            "- Limite : on connaît l'heure d'**ouverture** de la séance, pas l'heure de chaque prise de parole.")
        if len(dfc[dfc.mesure == "prises de parole"]):
            d = dfc[dfc.mesure == "prises de parole"].set_index("créneau").indice
            a_retenir(f"C'est en séance du **{d.idxmin()}** que les députées prennent le moins la parole (indice {d.min():.2f}) "
                      f"et en séance du **{d.idxmax()}** qu'elles la prennent le plus (indice {d.max():.2f})."
                      + ("" if filtre_actif else " Les marges d'incertitude se recouvrent : l'heure de la séance change peu "
                         "le constat d'ensemble." if (dfc[dfc.mesure == "prises de parole"].ic_bas.max()
                                                      < dfc[dfc.mesure == "prises de parole"].ic_haut.min()) else ""))

        st.markdown("#### Mois par mois")
        serie = p.groupby(["mois", "genre"]).nb_interventions.sum().unstack()
        if {"F", "M"} <= set(serie.columns):
            serie = pd.DataFrame({"mois": serie.index, "Part des prises de parole": serie.F / (serie.F + serie.M),
                                  "Part des sièges (référence)": PART_SIEGES}).melt("mois", var_name="série", value_name="part")
            st.altair_chart(alt.Chart(serie).mark_line(point=True).encode(
                x=alt.X("mois:O", title=None), y=alt.Y("part:Q", axis=alt.Axis(format="%"), title="Part des femmes"),
                color=alt.Color("série:N", scale=alt.Scale(range=["#b8336a", "gray"]), legend=alt.Legend(title=None, orient="top")),
                tooltip=["mois", "série", alt.Tooltip("part:Q", format=".1%")]).properties(height=280), width="stretch")
            comment_lire("- Ligne rose : part des prises de parole faites par des femmes chaque mois. Ligne grise : leur part "
                         "des sièges. Quand la rose passe sous la grise, elles parlent moins que leur poids ce mois-là.\n"
                         "- Les mois creux (été, intersessions) ont peu de séances : leurs valeurs varient davantage.")

    st.markdown("#### D'un député à l'autre")
    d = T["A_DISTRIB"]
    d = d[(d.indicateur == "interventions") & (d.groupe_abrege.isin(["Tous"] + (groupes_sel or groupes)))]
    st.altair_chart(boites(d, "Nombre de prises de parole par député, sur toute la période"), width="stretch")
    comment_lire(
        "- Une ligne par groupe (survolez pour le nom complet), une boîte rose pour les députées, une bleue pour les députés.\n"
        "- **Trait noir** : le député « du milieu » (médiane) ; la moitié en fait plus, l'autre moitié moins.\n"
        "- **Boîte** : la moitié centrale des députés (du quart inférieur au quart supérieur).\n"
        "- **Trait fin** : de 10 % à 90 % des députés ; les 10 % les plus et les moins actifs ne sont pas montrés.\n"
        f"- Pourquoi ce graphique : une moyenne peut être tirée par quelques très gros orateurs (présidents de groupe…). "
        f"La médiane, non. Les groupes où un genre compte moins de {SEUIL} députés sont masqués (anonymat).")
    tous = d[d.groupe_abrege == "Tous"].set_index("genre")
    if {"F", "M"} <= set(tous.index):
        a_retenir(f"La députée « médiane » a pris la parole **{tous.loc['F', 'q50']:.0f} fois**, le député médian "
                  f"**{tous.loc['M', 'q50']:.0f} fois**. Les écarts **entre députés d'un même genre** sont bien plus grands "
                  "que l'écart entre femmes et hommes.")

    st.markdown("#### À groupe politique égal")
    st.markdown("##### Pourquoi comparer à groupe égal ? L'effet de structure, chiffré")
    dg = dep_f[dep_f.genre.isin(["F", "M"])].groupby(["groupe_abrege", "genre"]).nb_deputes.sum().unstack().fillna(0)
    pgr = p[p.genre.isin(["F", "M"])].groupby("groupe_abrege").nb_interventions.sum()
    struct = pd.DataFrame({"deputes": dg.sum(axis=1), "part_femmes": dg.get("F", 0) / dg.sum(axis=1),
                           "interventions": pgr}).dropna()
    struct = struct[struct.deputes >= SEUIL]
    if len(struct) >= 2 and pd.notna(PART_SIEGES):
        struct["par_depute"] = struct.interventions / struct.deputes
        struct["groupe"], struct["nom_complet"] = struct.index, struct.index.map(nom)
        st.altair_chart(alt.Chart(struct).mark_circle(opacity=0.8, color="#4a5568").encode(
            x=alt.X("part_femmes:Q", title="Part de femmes dans le groupe", axis=alt.Axis(format="%")),
            y=alt.Y("par_depute:Q", title="Prises de parole par député du groupe"),
            size=alt.Size("deputes:Q", title="Députés", legend=None, scale=alt.Scale(range=[80, 1200])),
            tooltip=[alt.Tooltip("nom_complet:N", title="Groupe"), alt.Tooltip("deputes:Q", title="Députés"),
                     alt.Tooltip("part_femmes:Q", format=".0%", title="Part de femmes"),
                     alt.Tooltip("par_depute:Q", format=".0f", title="Prises de parole par député")]
        ) + alt.Chart(struct).mark_text(dy=-14, fontSize=11).encode(x="part_femmes:Q", y="par_depute:Q", text="groupe:N"),
            width="stretch")
        # contrefactuel : dans chaque groupe, les femmes parlent exactement autant que les hommes (indice interne = 1)
        part_attendue = (struct.interventions * struct.part_femmes).sum() / struct.interventions.sum()
        idx_structure = indice(part_attendue, PART_SIEGES)
        idx_observe = indice(part_i, PART_SIEGES)
        mn, mx = struct.part_femmes.idxmin(), struct.part_femmes.idxmax()
        lent, bavard = struct.par_depute.idxmin(), struct.par_depute.idxmax()
        comment_lire(
            "- Un cercle par groupe (taille = nombre de députés ; survolez pour le nom complet).\n"
            "- **Horizontalement** : la part de femmes dans le groupe. **Verticalement** : combien de fois, en moyenne, un "
            "député de ce groupe a pris la parole.\n"
            "- Si les groupes **riches en femmes** sont aussi ceux qui **parlent peu** (cercles en bas à droite), les femmes "
            "pèsent mécaniquement moins dans la parole totale, **même si, dans chaque groupe, elles parlent autant que les hommes**.\n"
            "- **Calcul de l'effet de structure** : on imagine que, dans chaque groupe, les députées prennent la parole exactement "
            "comme leurs collègues masculins. La part des femmes dans la parole totale ne dépend alors que de la composition "
            "et de l'activité des groupes. L'indice obtenu est celui « dû à la structure » ; l'écart avec l'indice observé est "
            "ce qui se passe **à l'intérieur** des groupes.")
        a_retenir(
            f"La part de femmes varie de **{pct(struct.part_femmes.min())}** ({mn}, {nom(mn)}) à **{pct(struct.part_femmes.max())}** "
            f"({mx}, {nom(mx)}), et un député du groupe **{bavard}** prend en moyenne **{struct.par_depute.max() / struct.par_depute.min():.1f} fois** "
            f"plus la parole qu'un député du groupe **{lent}**. Si, dans chaque groupe, les femmes parlaient exactement autant que "
            f"les hommes, l'indice global serait de **{idx_structure:.2f}** du seul fait de la composition des groupes ; il est "
            f"observé à **{idx_observe:.2f}**. "
            + ("La composition des groupes explique donc **à elle seule** une partie de l'écart global : c'est pourquoi on compare "
               "aussi à groupe égal ci-dessous." if idx_structure < 0.995 else
               "Ici, la composition des groupes ne crée pas d'écart : l'écart observé vient de ce qui se passe **à l'intérieur** "
               "des groupes, que le graphique ci-dessous détaille."))
    gi = IC[(IC.portee_type == "groupe") & (IC.indicateur == "interventions")].rename(columns={"portee": "groupe", "valeur": "indice"})
    if groupes_sel:
        gi = gi[gi.groupe.isin(groupes_sel)]
    st.altair_chart(barres_indice(gi, "groupe", "Indice des prises de parole des femmes, à l'intérieur de chaque groupe"),
                    width="stretch")
    comment_lire(
        "- Ici on compare les femmes et les hommes **d'un même groupe** : part des prises de parole du groupe faites par ses "
        "députées ÷ part des députées dans le groupe.\n"
        "- Pourquoi : les groupes n'ont pas tous la même part de femmes, ni le même temps de parole (graphique ci-dessus). "
        "Un écart global pourrait venir de là (« effet de structure ») ; le calcul ci-dessus mesure cette part, et ce "
        "graphique montre ce qui reste **à l'intérieur** de chaque groupe.\n"
        f"- Survolez une barre pour le nom du groupe. Seuls les groupes ayant au moins {SEUIL} députées et {SEUIL} députés sont montrés.")
    if len(gi):
        nets = gi[(gi.ic_haut < 1)].groupe.tolist()
        a_retenir((f"Dans **{len(nets)} groupe(s)** ({', '.join(nets)}), les députées prennent nettement moins la parole que "
                   "leurs collègues masculins du même groupe. " if nets else
                   "Dans aucun groupe l'écart n'est assez net pour être affirmé. ")
                  + "Ailleurs, l'écart est faible ou incertain.")

# ---------------------------------------------------------------- interruptions
with interruptions:
    st.subheader("Les députées sont-elles plus souvent interrompues, et par qui ?")
    with st.expander("📖 Ce que l'on compte", expanded=True):
        st.markdown(
            "- **Une interruption** : une exclamation lancée depuis les bancs pendant qu'un autre député a la parole. Le "
            "compte rendu la note au milieu du discours (« M. X : *C'est faux !* »).\n"
            "- **Qui est interrompu** : le député qui avait la parole à ce moment-là.\n"
            "- **Interruption à plusieurs** (« M. X et M. Y ») : comptée **une fois pour chacun** des interrompants.\n"
            "- Pour comparer équitablement, on rapporte les interruptions reçues **au nombre de prises de parole** : "
            "quelqu'un qui parle deux fois plus a mécaniquement plus d'occasions d'être interrompu.")
    it = T["A_INTERRUPTION"]
    it_f = filtrer(it, col_groupe="groupe_interrompu", col_region="region_interrompu")
    recues = it_f[it_f.genre_interrompu.isin(["F", "M"])].groupby("genre_interrompu").nb_interruptions.sum()
    faites = filtrer(T["A_PAROLE"]).groupby("genre").nb_interventions.sum()
    if {"F", "M"} <= set(recues.index) and {"F", "M"} <= set(faites.index):
        taux = (recues / faites[["F", "M"]] * 100).rename("taux").reset_index().rename(columns={"genre_interrompu": "genre"})
        taux["genre_lib"] = taux.genre.map(LIBELLE_GENRE)
        idx = indice(recues.F / recues.sum(), faites.F / faites[["F", "M"]].sum())
        r = None if filtre_actif else ic("interruptions_subies")
        a, b = st.columns([1, 2])
        with a:
            st.metric("Interruptions reçues pour 100 prises de parole — députées", f"{taux.set_index('genre').taux['F']:.0f}")
            st.metric("— députés", f"{taux.set_index('genre').taux['M']:.0f}")
        with b:
            st.altair_chart(alt.Chart(taux).mark_bar().encode(
                x=alt.X("taux:Q", title="Interruptions reçues pour 100 prises de parole"),
                y=alt.Y("genre_lib:N", title=None), color=alt.Color("genre_lib:N", scale=COULEURS, legend=None),
                tooltip=[alt.Tooltip("genre_lib:N", title="Genre"), alt.Tooltip("taux:Q", format=".0f", title="Pour 100 prises de parole")]
            ).properties(height=150), width="stretch")
        comment_lire(
            "- Pour 100 prises de parole d'une députée, combien d'interruptions reçoit-elle en moyenne ? Même chose pour les députés.\n"
            "- Une prise de parole peut recevoir plusieurs interruptions : le chiffre peut dépasser 100 dans les débats houleux.")
        a_retenir(f"Pour 100 prises de parole, les députées reçoivent **{taux.set_index('genre').taux['F']:.0f} interruptions** "
                  f"et les députés **{taux.set_index('genre').taux['M']:.0f}**. Rapporté à leur temps de parole, les députées "
                  f"sont interrompues **{ecart_phrase(idx)}** (indice {idx:.2f})."
                  + (significatif(r.ic_bas, r.ic_haut) if r is not None else "")
                  + " Hypothèses à discuter (non testées ici) : nature des prises de parole (questions, rapports…), "
                    "groupes plus ou moins exposés aux débats houleux.")

    st.markdown("#### Par qui ? Les groupes qui interrompent")
    attendu = faites.get("F", 0) / faites[["F", "M"]].sum() if {"F", "M"} <= set(faites.index) else float("nan")
    pg = filtrer(it[it.genre_interrompu.isin(["F", "M"])], col_groupe=None, col_region="region_interrompu")
    pg = pg[~pg.groupe_interrompant.isin(["inconnu", MASQUE])].groupby(["groupe_interrompant", "genre_interrompu"]).nb_interruptions.sum().unstack().fillna(0)
    if {"F", "M"} <= set(pg.columns):
        pg = pd.DataFrame({"groupe": pg.index, "nb": pg.F + pg.M, "part_f": pg.F / (pg.F + pg.M)})
        pg["indice"] = pg.part_f / attendu
        pg = pg[pg.nb >= 100]
        st.altair_chart(barres_indice(pg, "groupe", "Ce groupe vise-t-il davantage les femmes quand il interrompt ?",
                                      avec_ic=False), width="stretch")
        comment_lire(
            f"- Les députées font **{pct(attendu)}** des prises de parole. Un groupe qui interromprait au hasard viserait donc "
            f"des femmes dans {pct(attendu)} de ses interruptions.\n"
            "- **Barre au-dessus de 1** (verte) : ce groupe interrompt **davantage** les femmes que ce hasard ; **en dessous** (rose) : "
            "moins.\n"
            "- Survolez une barre pour le nom complet du groupe. Seuls les groupes ayant lancé au moins 100 interruptions apparaissent.\n"
            "- Attention : un groupe interrompt surtout ses **adversaires**. S'ils comptent beaucoup de femmes, l'indice monte "
            "sans que le genre soit en cause.")
        haut, bas = pg.sort_values("indice").iloc[-1], pg.sort_values("indice").iloc[0]
        a_retenir(f"Le groupe **{haut.groupe}** ({nom(haut.groupe)}) est celui dont les interruptions visent le plus les "
                  f"femmes ({pct(haut.part_f)} de ses interruptions, indice {haut.indice:.2f}) ; le groupe **{bas.groupe}** "
                  f"({nom(bas.groupe)}) celui qui les vise le moins ({pct(bas.part_f)}, indice {bas.indice:.2f}).")

    st.markdown("#### Par région de la circonscription (complément)")
    dr = dep_all[dep_all.genre.isin(["F", "M"])].groupby("region").nb_deputes.sum()
    fa = filtrer(it, col_groupe="groupe_interrompant", col_region=None).groupby("region_interrompant").nb_interruptions.sum()
    su = filtrer(it, col_groupe="groupe_interrompu", col_region=None).groupby("region_interrompu").nb_interruptions.sum()
    reg = pd.DataFrame({"Députés de la région": dr, "Interruptions lancées, par député": fa / dr,
                        "Interruptions reçues, par député": su / dr}).dropna(subset=["Députés de la région"])
    reg["Petit effectif (< 10)"] = reg["Députés de la région"].lt(10).map({True: "⚠️ oui", False: ""})
    st.dataframe(reg.sort_values("Députés de la région", ascending=False).style.format(
        {"Interruptions lancées, par député": "{:.1f}", "Interruptions reçues, par député": "{:.1f}", "Députés de la région": "{:.0f}"}),
        width="stretch")
    comment_lire(
        "- Combien d'interruptions, **en moyenne par député de la région**, ont été lancées et reçues.\n"
        "- La région est liée à la couleur politique : pour comparer, filtrez sur un groupe (barre latérale).\n"
        "- Les petites régions (Corse, outre-mer, Français de l'étranger) ont trop peu de députés pour conclure.")

# ---------------------------------------------------------------- votes
with votes:
    st.subheader("Les députées participent-elles autant aux votes, et suivent-elles autant leur groupe ?")
    with st.expander("📖 Ce que l'on compte", expanded=True):
        st.markdown(
            "- **Scrutin** : un vote par lequel chaque député se prononce nominativement (pour, contre, abstention).\n"
            "- **Scrutin solennel** : vote important (ensemble d'un texte) pour lequel **tous** les députés sont convoqués : "
            "c'est là que la participation est la plus parlante. Les **scrutins ordinaires** ont souvent une centaine de votants.\n"
            "- **Participation** : votes émis ÷ (nombre de députés × nombre de scrutins). La source ne liste pas les absents.\n"
            "- **Suivre son groupe** : voter comme la majorité de son groupe sur ce scrutin. Calculé sur les votes exprimés, "
            "hors motions de censure (la source n'y indique pas la position des groupes).")
    types = {"Scrutins solennels": ["SPS"], "Scrutins ordinaires": ["SPO"], "Motions de censure": ["MOC"], "Tous les scrutins": None}
    choix = st.radio("Scrutins", list(types), horizontal=True)
    v = filtrer(T["A_VOTE"])
    s = T["A_SCRUTINS"]
    s = s[(s.mois >= mois_sel[0]) & (s.mois <= mois_sel[1])]
    if types[choix]:
        v, s = v[v.type_scrutin.isin(types[choix])], s[s.type_scrutin.isin(types[choix])]
    nb_scr = int(s.nb_scrutins.sum())
    agg = v.groupby("genre")[["nb_votes", "nb_alignes", "nb_alignables"]].sum()
    if {"F", "M"} <= set(agg.index) and nb_scr:
        part = {"F": agg.loc["F", "nb_votes"] / (NF * nb_scr), "M": agg.loc["M", "nb_votes"] / (NM * nb_scr)}
        alig = {g: agg.loc[g, "nb_alignes"] / agg.loc[g, "nb_alignables"] if agg.loc[g, "nb_alignables"] else float("nan") for g in "FM"}
        idx = indice(agg.loc["F", "nb_votes"] / agg.loc[["F", "M"], "nb_votes"].sum(), PART_SIEGES)
        r = ic("votes_sps") if (choix == "Scrutins solennels" and not filtre_actif) else None
        a, b, c = st.columns(3)
        a.metric("Participation des députées", pct(part["F"]), help=f"sur {nb_scr} scrutins")
        b.metric("Participation des députés", pct(part["M"]), help=f"sur {nb_scr} scrutins")
        c.metric("Indice de participation des femmes", f"{idx:.2f}")
        a_retenir(f"Sur {nb_scr} {choix.lower()}, une députée a pris part en moyenne à **{pct(part['F'])}** des votes, un député à "
                  f"**{pct(part['M'])}** : les députées votent **{ecart_phrase(idx)}**."
                  + (significatif(r.ic_bas, r.ic_haut) if r is not None else "")
                  + f" Elles suivent la position de leur groupe dans **{alig['F']:.1%}** des cas, les députés dans **{alig['M']:.1%}**.")
        st.caption("Limite : un député arrivé en cours de législature est compté sur toute la période ; 12 scrutins dont "
                   "le groupe n'est pas identifiable dans la source sont exclus du calcul « suit son groupe ».")

        ag = v[v.genre.isin(["F", "M"])].groupby(["groupe_abrege", "genre"])[["nb_alignes", "nb_alignables"]].sum().reset_index()
        ag = ag[ag.nb_alignables > 0]
        ag["taux"] = ag.nb_alignes / ag.nb_alignables
        ag["genre_lib"], ag["nom_complet"] = ag.genre.map(LIBELLE_GENRE), ag.groupe_abrege.map(nom)
        st.altair_chart(alt.Chart(ag).mark_bar().encode(
            y=alt.Y("groupe_abrege:N", title=None), yOffset="genre_lib:N",
            x=alt.X("taux:Q", title="Part des votes conformes à la majorité du groupe", axis=alt.Axis(format="%"),
                    scale=alt.Scale(domain=[0.5, 1])),
            color=alt.Color("genre_lib:N", scale=COULEURS, legend=alt.Legend(title=None, orient="top")),
            tooltip=[alt.Tooltip("nom_complet:N", title="Groupe"), alt.Tooltip("genre_lib:N", title="Genre"),
                     alt.Tooltip("taux:Q", format=".1%", title="Votes conformes au groupe")]
        ).properties(title="Suivre son groupe : députées et députés d'un même groupe", height=430), width="stretch")
        comment_lire("- Pour chaque groupe (survolez pour le nom complet), la part des votes de ses députées (rose) et de ses "
                     "députés (bleu) conformes à la position majoritaire du groupe.\n"
                     "- L'axe commence à 50 % pour rendre visibles des écarts souvent faibles : la discipline de vote est très forte partout.")

        sm = s.groupby("mois").nb_scrutins.sum()
        vm = v[v.genre.isin(["F", "M"])].groupby(["mois", "genre"]).nb_votes.sum().unstack()
        if {"F", "M"} <= set(vm.columns):
            serie = pd.DataFrame({"mois": vm.index, "Députées": vm.F / (NF * sm.reindex(vm.index)),
                                  "Députés": vm.M / (NM * sm.reindex(vm.index))}).melt("mois", var_name="genre_lib", value_name="participation").dropna()
            st.altair_chart(alt.Chart(serie).mark_line(point=True).encode(
                x=alt.X("mois:O", title=None), y=alt.Y("participation:Q", axis=alt.Axis(format="%"), title="Participation"),
                color=alt.Color("genre_lib:N", scale=COULEURS, legend=alt.Legend(title=None, orient="top")),
                tooltip=["mois", alt.Tooltip("genre_lib:N", title="Genre"), alt.Tooltip("participation:Q", format=".1%")]
            ).properties(title="Participation mois par mois", height=280), width="stretch")

    d = T["A_DISTRIB"]
    ind = "participation_sps" if choix == "Scrutins solennels" else "participation_tous"
    d = d[(d.indicateur == ind) & (d.groupe_abrege.isin(["Tous"] + (groupes_sel or groupes)))]
    st.altair_chart(boites(d, "Participation par député, sur toute la période", format_axe="%"), width="stretch")
    comment_lire("- Même lecture que dans l'onglet Parole : trait noir = député médian, boîte = moitié centrale des députés.")

# ---------------------------------------------------------------- méthode
with methode:
    st.subheader("Données et méthode")
    st.markdown("""
**Sources** : data.assemblee-nationale.fr (Licence ouverte), téléchargées le 18/11/2026 : députés en exercice (CSV),
comptes rendus des débats (665 séances, XML), scrutins et votes nominatifs (9 969 scrutins, JSON).

**Chaîne de traitement** (FME, architecture « médaillon ») : **bronze** (copie fidèle des fichiers) → **silver**
(nettoyage, contrôles de qualité, table des rejets) → **gold** (entrepôt en étoile : prises de parole, interruptions,
votes, décrits par la date et l'heure, le député et le groupe). Ce tableau de bord ne lit que des **agrégats** calculés à
partir de cet entrepôt : aucune donnée par député n'est publiée.

**Définitions**
- *Indice de représentation* : part des femmes dans l'activité ÷ part attendue (part des sièges ; pour les
  interruptions, part des prises de parole). 1 = proportionnel.
- *Marge d'incertitude* (« intervalle de confiance à 95 % ») : on tire 1 000 fois au hasard, avec remise, un ensemble
  de députées et de députés de même taille, et on recalcule l'indice. 95 % des résultats tombent dans la marge affichée.
  On tire des **députés** et non des prises de parole, car celles d'un même député se ressemblent.
- *Genre* : déduit de la civilité (« M. », « Mme ») dans les comptes rendus ; « non déterminé » pour les 9 députés
  n'ayant jamais parlé (exclus des indices).
- *Moment de la journée* : heure d'ouverture de la séance (matin < 14 h, après-midi 14 h–21 h, soir ≥ 21 h).

**Confidentialité** : aucune case de moins de 5 députés n'est publiée. Quand un croisement genre × groupe × région compte moins de 5 députés, sa région est remplacée par « (masqué) » ; si le genre × groupe lui-même compte moins de 5 députés, le groupe aussi. Les totaux restent exacts ; seuls les filtres très fins perdent ces cases.

**Limites** : groupe politique **actuel** (pas d'historique des changements de groupe) ; genre déduit de la civilité ;
heure de la séance et non de chaque prise de parole ; absents non listés dans les votes ; les ministres et anciens députés
sont exclus des indices ; résultats **descriptifs**, sans explication causale.
""")
    st.markdown("**Comptages**")
    st.dataframe(T["A_METHODE"].rename(columns={"libelle": "élément", "valeur": "nombre"}), hide_index=True, width="stretch")
    st.markdown("**Groupes politiques**")
    st.dataframe(pd.DataFrame({"sigle": list(NOM_GROUPE), "nom": list(NOM_GROUPE.values())}), hide_index=True, width="stretch")
    st.markdown("**Provenance des agrégats**")
    st.dataframe(T["A_META"], hide_index=True, width="stretch")
