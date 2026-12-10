# Accidents de la route en France : qu'est-ce qui rend un accident mortel ?

Projet de data analyse sur les accidents corporels de la circulation routière, avec une chaîne de traitement complète dans le cloud.

**Question :** quand un accident survient, qu'est-ce qui le rend mortel ? (lieu, conditions, usagers impliqués)

**Limite assumée :** les données ne contiennent que des accidents. On mesure donc la **gravité** des accidents, pas le **risque** d'en avoir un.

## Données

Bases de données annuelles des accidents corporels de la circulation routière (fichier BAAC), publiées par l'Observatoire national interministériel de la sécurité routière (ONISR) sur [data.gouv.fr](https://www.data.gouv.fr/fr/datasets/base-de-donnees-accidents-corporels-de-la-circulation/).

Chaque année comprend 4 fichiers reliés par l'identifiant d'accident `Num_Acc` : caractéristiques, lieux, véhicules et usagers.

## Architecture

```
data.gouv.fr (CSV)  →  Python  →  BigQuery (raw)  →  dbt (nettoyage, tests)  →  analyse Python  →  Power BI
```

1. **Ingestion** (`ingestion/`) : récupération automatique des fichiers sur data.gouv.fr via son API (`sources.py`), contrôles de qualité avant chargement (`qualite.py`, rapport dans `rapports/`), puis chargement des fichiers bruts dans le dataset `raw` de BigQuery (`charger_bigquery.py`).
2. **Transformation** (`transformation/`, dbt), en trois couches :
   - `staging` : une vue par fichier, toutes années empilées ; types, valeurs manquantes et identifiants nettoyés ;
   - `intermediate` : un seul lieu par accident ;
   - `marts` : les tables d'analyse, avec les codes traduits en libellés lisibles (référence `seeds/libelles_codes.csv`, tirée de la documentation de l'ONISR). `mart_usagers` compte une ligne par usager (variable cible : `est_tue`) ; `mart_accidents` une ligne par accident (`est_mortel`, nombre de tués et de blessés).
3. **Analyse** (`analyse/`) : régression logistique sur le fait d'être tué, dans le notebook [`regression_mortalite.ipynb`](analyse/regression_mortalite.ipynb). Le code réutilisable (lecture BigQuery, préparation, modèle, graphiques) est dans `analyse/modele.py`.
4. **Visualisation** (Power BI, à venir).

## Principaux résultats (2021-2025)

Régression logistique sur 618 983 usagers impliqués dans un accident corporel, dont 17 094 tués. Résultats **à autres facteurs égaux**, exprimés en odds ratios (cote d'être tué, par rapport à une modalité de référence) :

- **Usagers vulnérables** : par rapport à un occupant de voiture, la cote est multipliée par environ 5,6 pour un piéton, 4,5 pour un cycliste et 3,1 pour un usager de deux-roues motorisé.
- **Âge** : multipliée par environ 5,3 à partir de 75 ans, par rapport aux 25-34 ans.
- **Violence du choc** : multipliée par environ 6,1 en cas de choc contre un arbre, 3,4 pour un choc frontal, 4,5 sur une route à 130 km/h (par rapport à 40-50 km/h).
- **Nuit sans éclairage** : multipliée par environ 2 par rapport au plein jour.

Testé sur 2025 après un apprentissage sur 2021-2024, le modèle obtient une AUC de 0,84. Ces résultats décrivent des associations, pas des causes : le détail, les vérifications et les limites sont dans le notebook.

![Odds ratios](analyse/figures/odds_ratios.png)

## Qualité des données

La qualité est contrôlée à deux niveaux :

- **à l'ingestion** (`ingestion/qualite.py`) : colonnes attendues, fichiers non vides, identifiants uniques, liens entre les tables, année cohérente, valeurs de gravité autorisées. Une erreur bloque le chargement ; une anomalie est signalée dans le rapport `rapports/qualite_ingestion_<année>.md` ;
- **dans dbt** (`transformation/models/_modeles.yml`) : unicité et présence des identifiants, liens entre les tables, codes autorisés d'après la documentation de l'ONISR, plages de valeurs, et taux maximal de valeurs manquantes par année (test maison `taux_manquants_max`), pour être alertée si la collecte change.

Les pièges des données BAAC sont recensés, avec la décision prise pour chacun, dans le [journal de qualité](docs/journal_qualite.md). Certains sont déjà traités à l'ingestion (colonne renommée en 2022, en-têtes mal formés), d'autres dans dbt (plusieurs lieux pour un même accident, gravité non ordonnée, valeurs manquantes codées de plusieurs façons, espaces insécables, virgules décimales, vitesses impossibles).

**Valeurs manquantes.** À l'ingestion, elles sont volontairement conservées telles quelles, pour garder une copie fidèle des données publiées. Elles sont traitées dans dbt, variable par variable, car leur codage n'est pas uniforme : « -1 » signifie toujours « non renseigné », mais « 0 » veut dire « non renseigné » pour le motif du trajet, « aucun équipement » pour l'équipement de sécurité et « inconnue » pour la manœuvre. Aucune valeur n'est inventée : les manquants restent visibles et leur taux est testé. Le détail est dans le journal de qualité.

## Lancer l'ingestion

```
pip install -r requirements.txt
pytest -q
python ingestion/charger_bigquery.py --annees 2025 --essai
python ingestion/charger_bigquery.py --annees 2021-2025 --projet accidents-routiers --cle cle-bigquery.json
```

La clé du compte de service n'est jamais publiée (voir `.gitignore`).

## Lancer la transformation (dbt)

```
cd transformation
$env:DBT_PROJET_GCP = "<identifiant du projet Google Cloud>"
dbt debug
dbt build
```

`dbt build` charge la table des libellés, crée les vues et les tables dans BigQuery et lance tous les tests. Un test vérifie aussi que les jointures ne perdent ni ne dupliquent aucune ligne et que le nombre de tués reste identique d'une couche à l'autre. La connexion utilise la même clé que l'ingestion (`../cle-bigquery.json` par défaut, modifiable avec la variable `DBT_CLE_BIGQUERY`). Le fichier `profiles.yml` ne contient aucun secret.

## Lancer l'analyse

Ouvrir `analyse/regression_mortalite.ipynb` dans VS Code ou Jupyter, choisir l'environnement `.venv` du projet, puis tout exécuter (Restart, puis Run All). La première exécution lit `marts.mart_usagers` dans BigQuery et en garde une copie dans `data/` ; les suivantes utilisent cette copie.

## Préparer les données du tableau de bord

```
python ingestion/referentiel_departements.py
python analyse/exporter_indices.py --projet accidents-routiers --cle cle-bigquery.json
```

Le premier script télécharge la liste officielle des départements (code officiel géographique de l'Insee) dans `transformation/seeds/departements.csv`, chargée par dbt. Le second calcule, pour chaque département, les tués attendus d'après le modèle et l'indice observé / attendu, et les écrit dans la table BigQuery `analyse.indice_departements`, lue par Power BI. Le cadrage du tableau de bord est dans [`docs/cadrage_tableau_de_bord.md`](docs/cadrage_tableau_de_bord.md).

*Auteure : Essoréké KIHEOU*
