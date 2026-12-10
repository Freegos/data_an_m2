"""Prototype du bronze : data/raw/ -> data/bronze/bronze.sqlite.

Outil de préparation, hors chaîne livrée (D26) : fme/01_bronze.fmw doit produire
EXACTEMENT les mêmes tables, colonnes et comptages (contrat bronze, voir CONTRAT).

Règles du bronze :
- copie fidèle : toutes les valeurs restent en TEXT, telles que dans la source
  (dates brutes, nombres en texte, identifiants avec ou sans « PA », balises dans le texte) ;
- les sources sont lues directement dans les zip (D07), sans décompression sur disque ;
- chaque ligne porte ses métadonnées d'ingestion : source_fichier (nom du fichier lu sans
  extension, comme fme_basename dans FME) et date_chargement (heure locale ISO, sans fuseau).

Lancement, depuis la racine du dépôt :  py scripts/python/bronze.py
Bibliothèque standard uniquement.
"""

import csv
import json
import sqlite3
import sys
import time
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
RAW = RACINE / "data" / "raw"
SORTIE = RACINE / "data" / "bronze" / "bronze.sqlite"

CSV_DEPUTES = "liste_deputes_excel.csv"
ZIP_DEBATS = "debats_syseron.xml.zip"
ZIP_SCRUTINS = "Scrutins.json.zip"

NS = "{http://schemas.assemblee-nationale.fr/referentiel}"
INGESTION = ["source_fichier", "date_chargement"]

# Contrat bronze : table -> colonnes (hors colonnes d'ingestion, ajoutées à la fin).
CONTRAT = {
    # CSV des députés, une ligne par député (en-têtes renommés en snake_case).
    "B_DEPUTE": [
        "identifiant", "prenom", "nom", "region", "departement",
        "num_circonscription", "profession", "groupe_complet", "groupe_abrege",
    ],
    # XML des débats : une ligne par fichier (compteRendu/uid + metadonnees).
    "B_SEANCE": [
        "uid", "seance_ref", "session_ref", "date_seance", "date_seance_jour",
        "num_seance_jour", "num_seance", "session",
    ],
    # XML des débats : une ligne par élément <paragraphe> (tous, avec ou sans orateur).
    # Clé : (uid_compte_rendu, id_syceron). ordre_absolu_seance n'est PAS unique (14 doublons).
    # texte : contenu brut de <texte>, balises internes comprises (<br/>, <italique>…).
    "B_PARAGRAPHE": [
        "uid_compte_rendu", "id_syceron", "ordre_absolu_seance", "valeur_ptsodj",
        "ordinal_prise", "id_acteur", "id_mandat", "code_grammaire", "code_style",
        "roledebat", "nb_orateurs", "texte", "texte_stime",
    ],
    # XML des débats : une ligne par <orateur> d'un paragraphe (1 040 paragraphes en ont 2 ou 3).
    # rang : position de l'orateur dans le paragraphe, à partir de 0 (comme une liste FME).
    "B_ORATEUR": [
        "uid_compte_rendu", "id_syceron", "rang", "nom", "id", "qualite",
    ],
    # JSON des scrutins : une ligne par fichier (scrutin).
    "B_SCRUTIN": [
        "uid", "numero", "seance_ref", "session_ref", "date_scrutin",
        "code_type_vote", "libelle_type_vote", "sort_code", "titre",
        "nombre_votants", "suffrages_exprimes",
        "decompte_pour", "decompte_contre", "decompte_abstentions", "decompte_non_votants",
    ],
    # JSON : une ligne par bloc ventilationVotes.organe.groupes.groupe[].
    "B_SCRUTIN_GROUPE": [
        "scrutin_uid", "organe_ref", "nombre_membres_groupe", "position_majoritaire",
        "decompte_pour", "decompte_contre", "decompte_abstentions", "decompte_non_votants",
    ],
    # JSON : une ligne par votant de decompteNominatif.{pours,contres,abstentions,nonVotants}.
    # position : nom du bloc d'origine (pours, contres, abstentions, nonVotants).
    # votant_format : « objet » si votant est un objet unique, « liste » sinon (défaut profilé).
    "B_VOTANT": [
        "scrutin_uid", "organe_ref", "position", "acteur_ref", "mandat_ref",
        "par_delegation", "cause_position_vote", "num_place", "votant_format",
    ],
}

POSITIONS = ["pours", "contres", "abstentions", "nonVotants"]


def creer_base(chemin: Path) -> sqlite3.Connection:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    if chemin.exists():
        chemin.unlink()
    cnx = sqlite3.connect(chemin)
    cnx.execute("PRAGMA journal_mode = OFF")
    cnx.execute("PRAGMA synchronous = OFF")
    for table, colonnes in CONTRAT.items():
        cols = ", ".join(f"{c} TEXT" for c in colonnes + INGESTION)
        cnx.execute(f"CREATE TABLE {table} ({cols})")
    return cnx


def inserer(cnx, table, lignes):
    n = len(CONTRAT[table]) + len(INGESTION)
    cnx.executemany(f"INSERT INTO {table} VALUES ({', '.join('?' * n)})", lignes)


def texte_ou_none(v):
    """Valeur JSON -> texte fidèle (None reste NULL, booléens et nombres en texte)."""
    if v is None:
        return None
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)
    return str(v)


# ---------------------------------------------------------------- CSV députés
def charger_deputes(cnx, horodatage):
    chemin = RAW / CSV_DEPUTES
    with open(chemin, encoding="latin-1", newline="") as f:
        lecteur = csv.reader(f, delimiter=";")
        next(lecteur)  # en-tête
        lignes = [row + [Path(CSV_DEPUTES).stem, horodatage] for row in lecteur if row]
    inserer(cnx, "B_DEPUTE", lignes)
    return len(lignes)


# ---------------------------------------------------------------- XML débats
def local(tag):
    return tag.rsplit("}", 1)[-1]


def contenu_brut(elem):
    """Contenu de l'élément, balises internes comprises, sans espace de noms."""
    morceaux = [elem.text or ""]
    for enfant in elem:
        nom = local(enfant.tag)
        interieur = contenu_brut(enfant)
        morceaux.append(f"<{nom}>{interieur}</{nom}>" if interieur else f"<{nom}/>")
        morceaux.append(enfant.tail or "")
    return "".join(morceaux)


def trouver_texte(elem, chemin):
    e = elem.find(chemin)
    return e.text if e is not None else None


def charger_debats(cnx, horodatage):
    nb_seances = nb_par = nb_ora = 0
    with zipfile.ZipFile(RAW / ZIP_DEBATS) as z:
        noms = sorted(n for n in z.namelist() if n.endswith(".xml"))
        for i, nom in enumerate(noms, 1):
            source = Path(nom).stem  # = fme_basename
            racine = ET.fromstring(z.read(nom))
            uid = trouver_texte(racine, f"{NS}uid")
            meta = racine.find(f"{NS}metadonnees")
            seance = [
                uid,
                trouver_texte(racine, f"{NS}seanceRef"),
                trouver_texte(racine, f"{NS}sessionRef"),
                trouver_texte(meta, f"{NS}dateSeance"),
                trouver_texte(meta, f"{NS}dateSeanceJour"),
                trouver_texte(meta, f"{NS}numSeanceJour"),
                trouver_texte(meta, f"{NS}numSeance"),
                trouver_texte(meta, f"{NS}session"),
                source, horodatage,
            ]
            inserer(cnx, "B_SEANCE", [seance])
            nb_seances += 1

            lignes, lignes_o = [], []
            for p in racine.iter(f"{NS}paragraphe"):
                a = p.attrib
                orateurs = p.findall(f"{NS}orateurs/{NS}orateur")
                t = p.find(f"{NS}texte")
                lignes.append([
                    uid, a.get("id_syceron"), a.get("ordre_absolu_seance"),
                    a.get("valeur_ptsodj"), a.get("ordinal_prise"),
                    a.get("id_acteur"), a.get("id_mandat"), a.get("code_grammaire"),
                    a.get("code_style"), a.get("roledebat"),
                    str(len(orateurs)),
                    contenu_brut(t) if t is not None else None,
                    t.get("stime") if t is not None else None,
                    source, horodatage,
                ])
                for rang, o in enumerate(orateurs):
                    lignes_o.append([
                        uid, a.get("id_syceron"), str(rang),
                        trouver_texte(o, f"{NS}nom"), trouver_texte(o, f"{NS}id"),
                        trouver_texte(o, f"{NS}qualite"),
                        source, horodatage,
                    ])
            inserer(cnx, "B_PARAGRAPHE", lignes)
            inserer(cnx, "B_ORATEUR", lignes_o)
            nb_par += len(lignes)
            nb_ora += len(lignes_o)
            if i % 100 == 0:
                print(f"  débats : {i}/{len(noms)} fichiers", flush=True)
    return nb_seances, nb_par, nb_ora


# ---------------------------------------------------------------- JSON scrutins
def g(d, *cles):
    """Accès imbriqué tolérant aux null."""
    for c in cles:
        if not isinstance(d, dict):
            return None
        d = d.get(c)
    return d


def en_liste(v):
    """Défaut « votant objet ou liste » : renvoie (liste, format)."""
    if v is None:
        return [], None
    if isinstance(v, list):
        return v, "liste"
    return [v], "objet"


def charger_scrutins(cnx, horodatage):
    nb_scr = nb_grp = nb_vot = 0
    with zipfile.ZipFile(RAW / ZIP_SCRUTINS) as z:
        noms = sorted(n for n in z.namelist() if n.endswith(".json"))
        for i, nom in enumerate(noms, 1):
            source = Path(nom).stem  # = fme_basename
            s = json.loads(z.read(nom).decode("utf-8"))["scrutin"]
            uid = s.get("uid")
            dec = g(s, "syntheseVote", "decompte")
            inserer(cnx, "B_SCRUTIN", [[texte_ou_none(x) for x in [
                uid, s.get("numero"), s.get("seanceRef"), s.get("sessionRef"),
                s.get("dateScrutin"),
                g(s, "typeVote", "codeTypeVote"), g(s, "typeVote", "libelleTypeVote"),
                g(s, "sort", "code"), s.get("titre"),
                g(s, "syntheseVote", "nombreVotants"),
                g(s, "syntheseVote", "suffragesExprimes"),
                g(dec, "pour"), g(dec, "contre"), g(dec, "abstentions"), g(dec, "nonVotants"),
            ]] + [source, horodatage]])
            nb_scr += 1

            groupes, _ = en_liste(g(s, "ventilationVotes", "organe", "groupes", "groupe"))
            lignes_g, lignes_v = [], []
            for grp in groupes:
                org = grp.get("organeRef")
                dv = g(grp, "vote", "decompteVoix")
                lignes_g.append([texte_ou_none(x) for x in [
                    uid, org, grp.get("nombreMembresGroupe"),
                    g(grp, "vote", "positionMajoritaire"),
                    g(dv, "pour"), g(dv, "contre"), g(dv, "abstentions"), g(dv, "nonVotants"),
                ]] + [source, horodatage])
                nominatif = g(grp, "vote", "decompteNominatif") or {}
                for pos in POSITIONS:
                    votants, fmt = en_liste(g(nominatif, pos, "votant"))
                    for v in votants:
                        lignes_v.append([texte_ou_none(x) for x in [
                            uid, org, pos, v.get("acteurRef"), v.get("mandatRef"),
                            v.get("parDelegation"), v.get("causePositionVote"),
                            v.get("numPlace"), fmt,
                        ]] + [source, horodatage])
            inserer(cnx, "B_SCRUTIN_GROUPE", lignes_g)
            inserer(cnx, "B_VOTANT", lignes_v)
            nb_grp += len(lignes_g)
            nb_vot += len(lignes_v)
            if i % 1000 == 0:
                print(f"  scrutins : {i}/{len(noms)} fichiers", flush=True)
    return nb_scr, nb_grp, nb_vot


def main():
    debut = time.time()
    horodatage = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")  # = @DateTimeFormat(@DateTimeNow(),%Y-%m-%dT%H:%M:%S)
    cnx = creer_base(SORTIE)
    print(f"Bronze -> {SORTIE.relative_to(RACINE)}  (chargement {horodatage})")

    n = charger_deputes(cnx, horodatage)
    print(f"  B_DEPUTE : {n}")
    s, p, o = charger_debats(cnx, horodatage)
    print(f"  B_SEANCE : {s}   B_PARAGRAPHE : {p}   B_ORATEUR : {o}")
    sc, gr, vo = charger_scrutins(cnx, horodatage)
    print(f"  B_SCRUTIN : {sc}   B_SCRUTIN_GROUPE : {gr}   B_VOTANT : {vo}")

    cnx.commit()
    cnx.close()
    print(f"Terminé en {time.time() - debut:.0f} s.")


if __name__ == "__main__":
    sys.exit(main())
