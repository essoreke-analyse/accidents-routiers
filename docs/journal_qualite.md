# Journal de qualité des données

Chaque problème rencontré dans les données BAAC est consigné ici : ce qui a été constaté, son impact, la décision prise et la preuve (test, rapport ou modèle dbt). Les rapports produits automatiquement à chaque chargement sont dans `rapports/`.

| # | Constat | Impact si on l'ignore | Décision | Où c'est traité | Preuve |
|---|---|---|---|---|---|
| 1 | **En 2022, l'identifiant d'accident s'appelle `Accident_Id`** dans le fichier des caractéristiques, au lieu de `Num_Acc` (les autres années et les autres fichiers utilisent `Num_Acc`). | Impossible de relier les accidents 2022 à leurs lieux, véhicules et usagers : l'année entière serait perdue ou mal jointe. | Détecté par le contrôle « colonnes clés présentes », qui a bloqué le chargement. Colonne renommée en `num_acc` à l'ingestion, et changement signalé dans le rapport. | Ingestion (`qualite.py`, fonction `harmoniser`) | Test `test_colonne_renommee_en_2022_harmonisee` ; rapport `qualite_ingestion_2022.md` |
| 2 | **Plusieurs lieux pour un même accident à partir de 2023** (environ 15 700 accidents par an, soit 29 %). En 2021 et 2022, un seul lieu par accident. | En joignant les lieux aux usagers, une même personne est comptée plusieurs fois : le nombre de tués et tous les taux sont faux. | Signalé en ATTENTION à l'ingestion. Règle de dédoublonnage à définir dans dbt, compatible avec les deux formats. | dbt (à venir) | Rapports 2023 à 2025 ; test dbt d'unicité (à venir) |
| 3 | **La gravité n'est pas codée dans l'ordre** : 1 = indemne, 2 = tué, 3 = blessé hospitalisé, 4 = blessé léger. | Une moyenne ou un tri sur ce code n'a aucun sens. | Valeurs autorisées contrôlées à l'ingestion ; recodage explicite dans dbt. | Ingestion et dbt | Contrôle « gravité dans les valeurs autorisées » |
| 4 | **L'indicateur « blessé hospitalisé » n'est pas comparable avant et après 2018** (changement de saisie par les forces de l'ordre, d'après la documentation de l'ONISR). | Une évolution artificielle des blessés graves dans le temps. | Les analyses dans le temps s'appuient sur les **tués**, un indicateur stable. | Analyse | Documentation ONISR |
| 5 | **Plusieurs formes de valeurs manquantes** : `-1`, ` -1` (avec une espace), `N/A`, cellules vides, parfois `0`. | Des valeurs manquantes comptées comme de vraies modalités. | Données brutes chargées telles quelles ; conversion en valeurs manquantes dans dbt. | dbt (à venir) | Tests dbt (à venir) |
| 6 | **Identifiants avec espaces insécables** (ex. « 155 975 242 »). | Des jointures qui échouent silencieusement. | Espaces ignorés dans les contrôles de liens à l'ingestion ; nettoyage dans dbt. | Ingestion et dbt | Test `test_espaces_insecables_dans_les_identifiants_ignores` |
| 7 | **Virgules décimales** dans les coordonnées GPS et certaines largeurs. | Coordonnées illisibles comme nombres. | Conversion dans dbt. | dbt (à venir) | Tests dbt (à venir) |
| 8 | **Retour à la ligne caché dans l'en-tête `id_vehicule`** du fichier véhicules 2025. | Colonne introuvable par son nom. | Noms de colonnes nettoyés à la lecture. | Ingestion (`lire_csv`) | Chargement 2025 sans erreur |
| 9 | **Les données ne contiennent que des accidents corporels.** | Conclure à tort sur le *risque* d'avoir un accident (on ne connaît pas les trajets sans accident). | L'analyse porte sur la **gravité** des accidents, pas sur leur fréquence. Limite écrite dans le README. | Analyse | README |

## Contrôles de cohérence sur 2021-2025

| Année | Accidents | Tués |
|---|---|---|
| 2021 | 56 518 | 3 219 |
| 2022 | 55 302 | 3 550 |
| 2023 | 54 822 | 3 398 |
| 2024 | 54 402 | 3 432 |
| 2025 | 55 093 | 3 515 |

Les colonnes des quatre fichiers sont identiques sur les cinq années, après harmonisation de 2022.
