"""
Construit les tables de référence géographiques, chargées ensuite par dbt (seeds) :

- transformation/seeds/departements.csv : départements et collectivités d'outre-mer
  (code officiel géographique de l'Insee, millésime 2025), avec leur population
  municipale (recensement 2022, populations de référence en vigueur au 1er janvier 2025) ;
- transformation/seeds/communes.csv : nom de chaque commune et arrondissement municipal
  (Paris, Lyon, Marseille), pour afficher les communes les plus touchées.

Millésime 2025 : c'est le dernier qui correspond aux données 2021-2025
(au 1er janvier 2026, Mayotte change de code : 976 devient 976R).
Mayotte n'a pas de population de référence 2022 dans le fichier de l'Insee :
sa population reste vide, et le taux par habitant n'y est pas calculé.

Utilisation :
    python ingestion/referentiel_departements.py
"""

import io
import zipfile
from pathlib import Path

import pandas as pd
import requests

RACINE = Path(__file__).resolve().parents[1]
SEEDS = RACINE / "transformation" / "seeds"

COG = "https://www.insee.fr/fr/statistiques/fichier/8377162/"
SOURCES = {
    # Départements (métropole et départements d'outre-mer)
    "departements": COG + "v_departement_2025.csv",
    # Collectivités d'outre-mer (Saint-Pierre-et-Miquelon, Polynésie française...)
    "collectivites_outre_mer": COG + "v_comer_2025.csv",
    # Communes et arrondissements municipaux
    "communes": COG + "v_commune_2025.csv",
    # Populations de référence 2022 (France hors Mayotte), fichier d'ensemble en csv zippé
    "populations": "https://www.insee.fr/fr/statistiques/fichier/8290591/ensemble.zip",
}


def telecharger(url):
    reponse = requests.get(url, timeout=120)
    reponse.raise_for_status()
    return reponse.content


def lire_csv(contenu, sep=","):
    df = pd.read_csv(io.StringIO(contenu.decode("utf-8-sig")), dtype=str, sep=sep)
    df.columns = [c.strip().upper() for c in df.columns]
    return df


def populations_departements():
    archive = zipfile.ZipFile(io.BytesIO(telecharger(SOURCES["populations"])))
    noms = [n for n in archive.namelist() if "departement" in n.lower() and n.lower().endswith(".csv")]
    if not noms:
        raise SystemExit(f"Fichier des départements introuvable dans l'archive : {archive.namelist()}")
    df = lire_csv(archive.read(noms[0]), sep=";")
    # Selon les millésimes, le code du département s'appelle CODDEP ou DEP.
    if "CODDEP" not in df.columns and "DEP" in df.columns:
        df = df.rename(columns={"DEP": "CODDEP"})
    manquantes = {"CODDEP", "PMUN"} - set(df.columns)
    if manquantes:
        raise SystemExit(f"Colonnes absentes du fichier de population : {manquantes} (colonnes : {list(df.columns)})")
    df["population"] = pd.to_numeric(df["PMUN"].str.replace(r"\s", "", regex=True), errors="raise").astype(int)
    return df.rename(columns={"CODDEP": "code_departement"})[["code_departement", "population"]]


def construire_departements():
    dep = lire_csv(telecharger(SOURCES["departements"]))
    comer = lire_csv(telecharger(SOURCES["collectivites_outre_mer"]))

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

    pop = populations_departements()
    table = table.merge(pop, on="code_departement", how="left", validate="one_to_one")
    metropole_sans_pop = table.loc[(table["zone"] == "Métropole") & table["population"].isna(), "code_departement"].tolist()
    if metropole_sans_pop:
        raise SystemExit(f"Départements de métropole sans population : {metropole_sans_pop}")
    table["population"] = table["population"].astype("Int64")
    return table.sort_values("code_departement")


def construire_communes():
    com = lire_csv(telecharger(SOURCES["communes"]))
    # COM : communes ; ARM : arrondissements municipaux, utilisés par les fichiers BAAC
    # pour Paris, Lyon et Marseille. Les communes déléguées et associées sont écartées.
    com = com[com["TYPECOM"].isin(["COM", "ARM"])]
    table = com.rename(columns={"COM": "code_commune", "LIBELLE": "nom_commune"})[["code_commune", "nom_commune"]]
    if table["code_commune"].duplicated().any():
        raise SystemExit("Codes commune en double dans le référentiel")
    return table.sort_values("code_commune")


if __name__ == "__main__":
    SEEDS.mkdir(parents=True, exist_ok=True)
    dep = construire_departements()
    dep.to_csv(SEEDS / "departements.csv", index=False, encoding="utf-8")
    print(f"{len(dep)} départements et collectivités écrits dans transformation/seeds/departements.csv")
    print(dep["zone"].value_counts().to_string())
    print(f"Population de la métropole : {dep.loc[dep['zone'] == 'Métropole', 'population'].sum():,}".replace(",", " "))
    print(f"Sans population : {dep.loc[dep['population'].isna(), 'nom_departement'].tolist()}")

    com = construire_communes()
    com.to_csv(SEEDS / "communes.csv", index=False, encoding="utf-8")
    print(f"{len(com)} communes et arrondissements municipaux écrits dans transformation/seeds/communes.csv")
