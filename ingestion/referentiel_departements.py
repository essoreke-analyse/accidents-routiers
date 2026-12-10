"""
Télécharge la liste officielle des départements et des collectivités d'outre-mer
(code officiel géographique de l'Insee, millésime 2025) et écrit la table de
référence transformation/seeds/departements.csv, chargée ensuite par dbt.

Millésime 2025 : c'est le dernier qui correspond aux données 2021-2025
(au 1er janvier 2026, Mayotte change de code : 976 devient 976R).

Utilisation :
    python ingestion/referentiel_departements.py
"""

import io
from pathlib import Path

import pandas as pd
import requests

RACINE = Path(__file__).resolve().parents[1]
SORTIE = RACINE / "transformation" / "seeds" / "departements.csv"

SOURCES = {
    # Départements (métropole et départements d'outre-mer)
    "departements": "https://www.insee.fr/fr/statistiques/fichier/8377162/v_departement_2025.csv",
    # Collectivités d'outre-mer (Saint-Pierre-et-Miquelon, Polynésie française...)
    "collectivites_outre_mer": "https://www.insee.fr/fr/statistiques/fichier/8377162/v_comer_2025.csv",
}


def telecharger(url):
    reponse = requests.get(url, timeout=60)
    reponse.raise_for_status()
    df = pd.read_csv(io.StringIO(reponse.content.decode("utf-8-sig")), dtype=str)
    df.columns = [c.strip().upper() for c in df.columns]
    return df


def construire():
    dep = telecharger(SOURCES["departements"])
    comer = telecharger(SOURCES["collectivites_outre_mer"])

    dep = dep.rename(columns={"DEP": "code_departement", "LIBELLE": "nom_departement"})
    comer = comer.rename(columns={"COMER": "code_departement", "LIBELLE": "nom_departement"})
    table = pd.concat([dep[["code_departement", "nom_departement"]],
                       comer[["code_departement", "nom_departement"]]], ignore_index=True)

    table["code_departement"] = table["code_departement"].str.strip()
    table["zone"] = table["code_departement"].str.len().map({2: "Métropole", 3: "Outre-mer"})
    if table["zone"].isna().any():
        raise SystemExit(f"Codes inattendus : {table.loc[table['zone'].isna(), 'code_departement'].tolist()}")
    if table["code_departement"].duplicated().any():
        raise SystemExit("Codes en double dans le référentiel")
    return table.sort_values("code_departement")


if __name__ == "__main__":
    table = construire()
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(SORTIE, index=False, encoding="utf-8")
    print(f"{len(table)} départements et collectivités écrits dans {SORTIE.relative_to(RACINE)}")
    print(table["zone"].value_counts().to_string())
