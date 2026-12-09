# Accidents de la route en France : qu'est-ce qui rend un accident mortel ?

Projet de data analyse sur les accidents corporels de la circulation routière, avec une chaîne de traitement complète dans le cloud.

**Question :** quand un accident survient, qu'est-ce qui le rend mortel ? (lieu, conditions, usagers impliqués)

**Limite assumée :** les données ne contiennent que des accidents. On mesure donc la **gravité** des accidents, pas le **risque** d'en avoir un.

## Données

Bases de données annuelles des accidents corporels de la circulation routière (fichier BAAC), publiées par l'Observatoire national interministériel de la sécurité routière (ONISR) sur [data.gouv.fr](https://www.data.gouv.fr/fr/datasets/base-de-donnees-accidents-corporels-de-la-circulation/).

Chaque année comprend 4 fichiers reliés par l'identifiant d'accident `Num_Acc` : caractéristiques, lieux, véhicules et usagers.

## Architecture

```
data.gouv.fr (CSV)  →  Python  →  BigQuery (raw)  →  dbt (nettoyage, tests)  →  Power BI
```

1. **Ingestion** (`ingestion/`) : récupération automatique des fichiers sur data.gouv.fr via son API (`sources.py`), contrôles de qualité avant chargement (`qualite.py`, rapport dans `rapports/`), puis chargement des fichiers bruts dans le dataset `raw` de BigQuery (`charger_bigquery.py`).
2. **Transformation** (dbt, à venir) : nettoyage, décodage des variables, jointures et tests de qualité.
3. **Visualisation** (Power BI, à venir).

## Qualité des données

La qualité est contrôlée à deux niveaux :

- **à l'ingestion** (`ingestion/qualite.py`) : colonnes attendues, fichiers non vides, identifiants uniques, liens entre les tables, année cohérente, valeurs de gravité autorisées. Une erreur bloque le chargement ; une anomalie est signalée dans le rapport `rapports/qualite_ingestion_<année>.md` ;
- **dans dbt** (à venir) : tests sur les données nettoyées et décodées.

Les pièges des données BAAC sont recensés, avec la décision prise pour chacun, dans le [journal de qualité](docs/journal_qualite.md). Certains sont déjà traités à l'ingestion (colonne renommée en 2022, en-têtes mal formés), d'autres le seront dans dbt (plusieurs lieux pour un même accident, gravité non ordonnée, valeurs manquantes codées de plusieurs façons, espaces insécables, virgules décimales).

**Valeurs manquantes.** À l'ingestion, elles sont volontairement conservées telles quelles, pour garder une copie fidèle des données publiées. Leur traitement se fera dans dbt, variable par variable, car leur codage n'est pas uniforme : « -1 » signifie toujours « non renseigné », mais « 0 » veut dire « non renseigné » pour le motif du trajet, « aucun équipement » pour l'équipement de sécurité et « inconnue » pour la manœuvre. Le profil des valeurs manquantes par variable et par année est détaillé dans le journal de qualité.

## Lancer l'ingestion

```
pip install -r requirements.txt
pytest -q
python ingestion/charger_bigquery.py --annees 2025 --essai
python ingestion/charger_bigquery.py --annees 2021-2025 --projet accidents-routiers --cle cle-bigquery.json
```

La clé du compte de service n'est jamais publiée (voir `.gitignore`).

*Auteure : Essoréké KIHEOU*
