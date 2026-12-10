"""
Calcule les tués attendus et l'indice observé / attendu par département (2021-2025),
puis écrit le résultat dans BigQuery (table analyse.indice_departements) pour Power BI.

Prérequis :
    - transformation/seeds/departements.csv (python ingestion/referentiel_departements.py)
    - dbt build déjà lancé (table marts.mart_usagers)

Utilisation, depuis la racine du projet :
    python analyse/exporter_indices.py --projet accidents-routiers --cle cle-bigquery.json
    python analyse/exporter_indices.py --essai     (calcule et affiche, sans rien écrire)
"""

import argparse
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

import modele as m

RACINE = Path(__file__).resolve().parents[1]
DEPARTEMENTS = RACINE / "transformation" / "seeds" / "departements.csv"
DATASET = "analyse"
TABLE = "indice_departements"


def calculer():
    brut = m.lire_donnees()
    d, exclusions = m.preparer(brut)
    print(f"{len(d):,} usagers analysés ; ajustement du modèle (environ une minute)...".replace(",", " "))
    resultat = m.ajuster(d)

    indices = m.indice_departements(d, resultat)
    noms = pd.read_csv(DEPARTEMENTS, dtype=str)
    indices = indices.merge(noms, on="code_departement", how="left", validate="one_to_one")
    sans_nom = indices.loc[indices["nom_departement"].isna(), "code_departement"].tolist()
    if sans_nom:
        raise SystemExit(f"Codes sans nom dans departements.csv : {sans_nom}")

    indices["periode"] = "2021-2025"
    indices["date_calcul"] = datetime.now(timezone.utc)
    colonnes = ["code_departement", "nom_departement", "zone", "periode", "usagers", "tues",
                "tues_attendus", "ecart_tues", "indice", "indice_ic_bas", "indice_ic_haut",
                "signal", "date_calcul"]
    return indices[colonnes].sort_values("code_departement").reset_index(drop=True)


def ecrire(df, projet, cle):
    from google.cloud import bigquery
    from google.oauth2 import service_account

    identifiants = service_account.Credentials.from_service_account_file(str(cle))
    client = bigquery.Client(project=projet, credentials=identifiants)
    dataset = bigquery.Dataset(f"{projet}.{DATASET}")
    dataset.location = "EU"
    client.create_dataset(dataset, exists_ok=True)
    config = bigquery.LoadJobConfig(write_disposition="WRITE_TRUNCATE")
    client.load_table_from_dataframe(df, f"{projet}.{DATASET}.{TABLE}", job_config=config).result()
    print(f"{len(df)} lignes écrites dans {projet}.{DATASET}.{TABLE}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--projet", help="Identifiant du projet Google Cloud")
    p.add_argument("--cle", help="Chemin de la clé du compte de service")
    p.add_argument("--essai", action="store_true", help="Calcule et affiche, sans écrire dans BigQuery")
    args = p.parse_args()

    resultats = calculer()
    apercu = resultats.sort_values("indice", ascending=False)
    pd.set_option("display.width", 160)
    print(apercu[["code_departement", "nom_departement", "zone", "tues", "tues_attendus", "indice", "signal"]]
          .round(2).head(10).to_string(index=False))
    print(resultats["signal"].value_counts().to_string())

    if args.essai:
        print("Mode essai : rien n'a été écrit dans BigQuery.")
    else:
        if not args.projet or not args.cle:
            raise SystemExit("Indique --projet et --cle, ou utilise --essai.")
        ecrire(resultats, args.projet, args.cle)
