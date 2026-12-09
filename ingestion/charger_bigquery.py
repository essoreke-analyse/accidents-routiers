"""
Pipeline d'ingestion : data.gouv.fr  ->  contrôles de qualité  ->  BigQuery (dataset raw).

Principe (ELT) :
- les fichiers sont récupérés automatiquement sur data.gouv.fr (aucun téléchargement manuel) ;
- des contrôles de qualité sont faits avant tout chargement, et un rapport est enregistré ;
- les données sont chargées telles qu'elles sont publiées, toutes en texte : le nettoyage
  (valeurs manquantes, décodage des variables, formats) se fait ensuite dans dbt, en SQL.

Exemples :
    # Essai : télécharge 2025, contrôle la qualité, n'envoie rien à BigQuery
    python ingestion/charger_bigquery.py --annees 2025 --essai

    # Chargement réel de 2021 à 2025
    python ingestion/charger_bigquery.py --annees 2021-2025 --projet accidents-routiers --cle cle-bigquery.json
"""

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from qualite import bloquant, controler, harmoniser, lire_csv, rapport_markdown  # noqa: E402
from sources import TABLES, telecharger_annee  # noqa: E402

DATASET_RAW = "raw"
LOCALISATION = "EU"
RACINE = Path(__file__).resolve().parent.parent


def lire_annees(texte: str) -> list[int]:
    """'2025' -> [2025] ; '2021-2025' -> [2021, ..., 2025] ; '2023,2025' -> [2023, 2025]."""
    annees = []
    for morceau in texte.split(","):
        if "-" in morceau:
            debut, fin = (int(x) for x in morceau.split("-"))
            annees += list(range(debut, fin + 1))
        else:
            annees.append(int(morceau))
    return annees


def charger_table(client, projet: str, nom_table: str, df) -> None:
    from google.cloud import bigquery

    table_id = f"{projet}.{DATASET_RAW}.{nom_table}"
    config = bigquery.LoadJobConfig(
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        schema=[bigquery.SchemaField(col, "STRING") for col in df.columns],
    )
    client.load_table_from_dataframe(df, table_id, job_config=config).result()
    print(f"    {table_id} : {client.get_table(table_id).num_rows} lignes")


def main() -> None:
    p = argparse.ArgumentParser(description="Ingestion des accidents de la route dans BigQuery.")
    p.add_argument("--annees", required=True, help="Ex. 2025, 2021-2025 ou 2023,2025")
    p.add_argument("--dossier", default=str(RACINE / "data"), help="Dossier local des fichiers téléchargés")
    p.add_argument("--forcer", action="store_true", help="Retélécharger même si les fichiers existent")
    p.add_argument("--projet", help="Identifiant du projet Google Cloud")
    p.add_argument("--cle", help="Chemin de la clé JSON du compte de service")
    p.add_argument("--essai", action="store_true", help="Télécharger et contrôler sans rien envoyer à BigQuery")
    args = p.parse_args()

    client = None
    if not args.essai:
        if not args.projet or not args.cle:
            raise SystemExit("Indique --projet et --cle, ou utilise --essai.")
        from google.cloud import bigquery
        from google.oauth2 import service_account

        client = bigquery.Client(
            project=args.projet,
            credentials=service_account.Credentials.from_service_account_file(args.cle),
        )
        dataset = bigquery.Dataset(f"{args.projet}.{DATASET_RAW}")
        dataset.location = LOCALISATION
        client.create_dataset(dataset, exists_ok=True)

    dossier_rapports = RACINE / "rapports"
    dossier_rapports.mkdir(exist_ok=True)

    for annee in lire_annees(args.annees):
        print(f"\n=== Année {annee} ===")
        chemins = telecharger_annee(annee, Path(args.dossier), forcer=args.forcer)
        tables, harmonisations = {}, {}
        for t in TABLES:
            tables[t], harmonisations[t] = harmoniser(lire_csv(chemins[t]))

        controles = controler(tables, annee, harmonisations)
        rapport = dossier_rapports / f"qualite_ingestion_{annee}.md"
        rapport.write_text(rapport_markdown(controles, annee), encoding="utf-8")
        for c in controles:
            if c.statut != "OK":
                print(f"  [{c.statut}] {c.table} : {c.nom} ({c.detail})")
        print(f"  Rapport de qualité : {rapport}")

        if bloquant(controles):
            print(f"  ERREUR bloquante : l'année {annee} n'est pas chargée.")
            continue
        if args.essai:
            print("  Mode essai : rien n'est envoyé à BigQuery.")
            continue

        horodatage = datetime.now(timezone.utc).isoformat(timespec="seconds")
        for table, df in tables.items():
            df = df.assign(annee_fichier=str(annee), date_chargement=horodatage)
            charger_table(client, args.projet, f"{table}_{annee}", df)


if __name__ == "__main__":
    main()
