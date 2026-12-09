"""
Contrôles de qualité faits AVANT le chargement dans BigQuery.

Trois niveaux :
- ERREUR : le fichier est inutilisable (colonne clé absente, fichier vide, identifiant en double...).
  Le chargement est bloqué.
- ATTENTION : une anomalie à connaître et à traiter dans dbt (valeurs inattendues, liens cassés...).
- OK : le contrôle est passé.

Le résultat est un rapport lisible (Markdown), conservé dans le dépôt pour garder la trace
de l'état des données à chaque chargement.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

COLONNES_CLES = {
    "caracteristiques": ["num_acc", "jour", "mois", "an", "hrmn", "lum", "dep", "agg", "atm", "col"],
    "lieux": ["num_acc", "catr", "vma"],
    "vehicules": ["num_acc", "id_vehicule", "catv"],
    "usagers": ["num_acc", "id_vehicule", "catu", "grav", "sexe", "an_nais"],
}

# Colonnes renommées selon les années (ex. 2022 : « Accident_Id » au lieu de « Num_Acc »)
RENOMMAGES = {"accident_id": "num_acc"}

# Gravité : 1 = indemne, 2 = tué, 3 = blessé hospitalisé, 4 = blessé léger (-1 = non renseigné)
GRAVITE_AUTORISEE = {"1", "2", "3", "4", "-1"}


@dataclass
class Controle:
    table: str
    nom: str
    statut: str  # OK, ATTENTION ou ERREUR
    detail: str


def lire_csv(chemin: Path) -> pd.DataFrame:
    """Lit un fichier BAAC en texte brut, quel que soit son encodage ou son séparateur."""
    brut = Path(chemin).read_bytes()
    for encodage in ("utf-8", "latin-1"):
        try:
            texte = brut.decode(encodage)
            break
        except UnicodeDecodeError:
            continue
    premiere_ligne = texte.splitlines()[0] if texte else ""
    separateur = ";" if premiere_ligne.count(";") >= premiere_ligne.count(",") else ","
    df = pd.read_csv(chemin, sep=separateur, dtype=str, keep_default_na=False, encoding=encodage)
    df.columns = [c.strip().strip('"').lower() for c in df.columns]
    return df


def harmoniser(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Renomme les colonnes dont le nom a changé selon les années, et renvoie la liste des changements."""
    changements = [f"{a} -> {b}" for a, b in RENOMMAGES.items() if a in df.columns and b not in df.columns]
    df = df.rename(columns={a: b for a, b in RENOMMAGES.items() if a in df.columns and b not in df.columns})
    return df, changements


def _ids(serie: pd.Series) -> set:
    """Identifiants normalisés : sans espaces ni espaces insécables."""
    return set(serie.str.replace(r"[\s  ]", "", regex=True))


def controler(tables: dict[str, pd.DataFrame], annee: int,
              harmonisations: dict[str, list[str]] | None = None) -> list[Controle]:
    res = []
    for nom, changements in (harmonisations or {}).items():
        if changements:
            res.append(Controle(nom, "noms de colonnes harmonisés", "ATTENTION", ", ".join(changements)))

    for nom, df in tables.items():
        manquantes = [c for c in COLONNES_CLES[nom] if c not in df.columns]
        res.append(Controle(nom, "colonnes clés présentes",
                            "ERREUR" if manquantes else "OK",
                            f"manquantes : {manquantes}" if manquantes else f"{len(df.columns)} colonnes"))
        res.append(Controle(nom, "fichier non vide", "ERREUR" if df.empty else "OK", f"{len(df)} lignes"))
        doublons = int(df.duplicated().sum())
        res.append(Controle(nom, "lignes entièrement en double",
                            "ATTENTION" if doublons else "OK", f"{doublons} lignes"))

    caract = tables["caracteristiques"]
    if "num_acc" in caract:
        n_dup = int(caract["num_acc"].duplicated().sum())
        res.append(Controle("caracteristiques", "un accident = une ligne (num_acc unique)",
                            "ERREUR" if n_dup else "OK", f"{n_dup} identifiants en double"))

        accidents = _ids(caract["num_acc"])
        for nom in ["lieux", "vehicules", "usagers"]:
            if "num_acc" in tables[nom]:
                orphelins = _ids(tables[nom]["num_acc"]) - accidents
                res.append(Controle(nom, "chaque ligne renvoie à un accident connu",
                                    "ATTENTION" if orphelins else "OK", f"{len(orphelins)} num_acc inconnus"))

        if "an" in caract:
            annees = set(caract["an"].str.strip())
            res.append(Controle("caracteristiques", "année cohérente avec le fichier",
                                "OK" if annees == {str(annee)} else "ATTENTION",
                                f"valeurs trouvées : {sorted(annees)}"))

    lieux = tables["lieux"]
    if "num_acc" in lieux:
        multiples = int((lieux.groupby("num_acc").size() > 1).sum())
        res.append(Controle("lieux", "accidents avec plusieurs lieux (à dédoublonner dans dbt)",
                            "ATTENTION" if multiples else "OK", f"{multiples} accidents concernés"))

    veh, usa = tables["vehicules"], tables["usagers"]
    if "id_vehicule" in veh and "id_vehicule" in usa:
        sans_vehicule = _ids(usa["id_vehicule"]) - _ids(veh["id_vehicule"])
        res.append(Controle("usagers", "chaque usager renvoie à un véhicule connu",
                            "ATTENTION" if sans_vehicule else "OK", f"{len(sans_vehicule)} id_vehicule inconnus"))

    if "grav" in usa:
        valeurs = set(usa["grav"].str.strip())
        inattendues = valeurs - GRAVITE_AUTORISEE
        res.append(Controle("usagers", "gravité dans les valeurs autorisées",
                            "ATTENTION" if inattendues else "OK",
                            f"valeurs inattendues : {sorted(inattendues)}" if inattendues else "1, 2, 3, 4 ou -1"))
        tues = int((usa["grav"].str.strip() == "2").sum())
        res.append(Controle("usagers", "nombre de personnes tuées", "OK", f"{tues} tués"))

    return res


def bloquant(controles: list[Controle]) -> bool:
    return any(c.statut == "ERREUR" for c in controles)


def rapport_markdown(controles: list[Controle], annee: int) -> str:
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lignes = [f"# Contrôles de qualité à l'ingestion : année {annee}", "",
              f"Généré le {date}.", "",
              "| Table | Contrôle | Statut | Détail |", "|---|---|---|---|"]
    lignes += [f"| {c.table} | {c.nom} | {c.statut} | {c.detail} |" for c in controles]
    return "\n".join(lignes) + "\n"
