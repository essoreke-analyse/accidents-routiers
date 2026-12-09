"""
Récupère automatiquement les fichiers BAAC sur data.gouv.fr, sans téléchargement manuel.

data.gouv.fr expose une API publique qui liste les fichiers (« ressources ») d'un jeu de données.
On y cherche, pour chaque année, les 4 fichiers : caractéristiques, lieux, véhicules, usagers.

Les noms des fichiers changent d'une année à l'autre (Caract_2025.csv, caract-2023.csv,
carcteristiques-2022.csv...), d'où des motifs de recherche tolérants.
Le fichier « vehicules-immatricules-baac » est un autre fichier : il est volontairement exclu.
"""

import re
from pathlib import Path
from urllib.parse import urlparse

import requests

API_JEU_DE_DONNEES = (
    "https://www.data.gouv.fr/api/1/datasets/"
    "base-de-donnees-accidents-corporels-de-la-circulation/"
)

TABLES = ["caracteristiques", "lieux", "vehicules", "usagers"]

MOTIFS = {
    "caracteristiques": re.compile(r"^(caract|carcteristiques|caracteristiques)[-_ ]?(\d{4})\.csv$"),
    "lieux": re.compile(r"^lieux[-_ ]?(\d{4})\.csv$"),
    "vehicules": re.compile(r"^vehicules[-_ ]?(\d{4})\.csv$"),
    "usagers": re.compile(r"^usagers[-_ ]?(\d{4})\.csv$"),
}


def _noms_possibles(ressource: dict) -> list[str]:
    """Le titre affiché et le nom du fichier dans l'URL, en minuscules."""
    noms = [str(ressource.get("title", "")).strip().lower()]
    url = ressource.get("url") or ressource.get("latest") or ""
    noms.append(Path(urlparse(url).path).name.lower())
    return noms


def _identifier(ressource: dict) -> tuple[str, int] | None:
    """Renvoie (table, année) si la ressource est l'un des 4 fichiers attendus."""
    for nom in _noms_possibles(ressource):
        for table, motif in MOTIFS.items():
            m = motif.match(nom)
            if m:
                return table, int(m.groups()[-1])
    return None


def lister_fichiers(timeout: int = 30) -> dict[tuple[str, int], str]:
    """Interroge l'API et renvoie {(table, année): url de téléchargement}."""
    reponse = requests.get(API_JEU_DE_DONNEES, timeout=timeout)
    reponse.raise_for_status()
    fichiers = {}
    for ressource in reponse.json().get("resources", []):
        cle = _identifier(ressource)
        if cle and cle not in fichiers:
            fichiers[cle] = ressource.get("url") or ressource.get("latest")
    return fichiers


def telecharger_annee(annee: int, dossier: Path, forcer: bool = False) -> dict[str, Path]:
    """Télécharge les 4 fichiers d'une année dans dossier/annee/. Les fichiers déjà présents sont réutilisés."""
    fichiers = lister_fichiers()
    manquants = [t for t in TABLES if (t, annee) not in fichiers]
    if manquants:
        disponibles = sorted({a for (_, a) in fichiers})
        raise FileNotFoundError(
            f"Année {annee} : fichiers introuvables sur data.gouv.fr pour {manquants}. "
            f"Années disponibles : {disponibles}"
        )
    cible = Path(dossier) / str(annee)
    cible.mkdir(parents=True, exist_ok=True)
    chemins = {}
    for table in TABLES:
        chemin = cible / f"{table}.csv"
        if forcer or not chemin.exists():
            print(f"  téléchargement {table} {annee}...")
            with requests.get(fichiers[(table, annee)], stream=True, timeout=120) as r:
                r.raise_for_status()
                with open(chemin, "wb") as f:
                    for bloc in r.iter_content(chunk_size=1 << 20):
                        f.write(bloc)
        chemins[table] = chemin
    return chemins
