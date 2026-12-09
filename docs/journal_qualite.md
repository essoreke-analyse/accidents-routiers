# Journal de qualité des données

Chaque problème rencontré dans les données BAAC est consigné ici : ce qui a été constaté, son impact, la décision prise et la preuve (test, rapport ou modèle dbt). Les rapports produits automatiquement à chaque chargement sont dans `rapports/`.

| # | Constat | Impact si on l'ignore | Décision | Où c'est traité | Preuve |
|---|---|---|---|---|---|
| 1 | **En 2022, l'identifiant d'accident s'appelle `Accident_Id`** dans le fichier des caractéristiques, au lieu de `Num_Acc` (les autres années et les autres fichiers utilisent `Num_Acc`). | Impossible de relier les accidents 2022 à leurs lieux, véhicules et usagers : l'année entière serait perdue ou mal jointe. | Détecté par le contrôle « colonnes clés présentes », qui a bloqué le chargement. Colonne renommée en `num_acc` à l'ingestion, et changement signalé dans le rapport. | Ingestion (`qualite.py`, fonction `harmoniser`) | Test `test_colonne_renommee_en_2022_harmonisee` ; rapport `qualite_ingestion_2022.md` |
| 2 | **Plusieurs lieux pour un même accident à partir de 2023** (environ 15 700 accidents par an, soit 29 %). En 2021 et 2022, un seul lieu par accident. | En joignant les lieux aux usagers, une même personne est comptée plusieurs fois : le nombre de tués et tous les taux sont faux. | Signalé en ATTENTION à l'ingestion. Règle de dédoublonnage à définir dans dbt, compatible avec les deux formats. | dbt (à venir) | Rapports 2023 à 2025 ; test dbt d'unicité (à venir) |
| 3 | **La gravité n'est pas codée dans l'ordre** : 1 = indemne, 2 = tué, 3 = blessé hospitalisé, 4 = blessé léger. | Une moyenne ou un tri sur ce code n'a aucun sens. | Valeurs autorisées contrôlées à l'ingestion ; recodage explicite dans dbt. | Ingestion et dbt | Contrôle « gravité dans les valeurs autorisées » |
| 4 | **L'indicateur « blessé hospitalisé » n'est pas comparable avant et après 2018** (changement de saisie par les forces de l'ordre, d'après la documentation de l'ONISR). | Une évolution artificielle des blessés graves dans le temps. | Les analyses dans le temps s'appuient sur les **tués**, un indicateur stable. | Analyse | Documentation ONISR |
| 5 | **Plusieurs formes de valeurs manquantes** : ` -1` (toujours avec une espace devant), `N/A` (adresse), cellules vides (année de naissance). Et **`0` n'a pas le même sens selon la variable** : « non renseigné » pour le motif du trajet, « aucun équipement » pour l'équipement de sécurité, « inconnue » pour la manœuvre et la motorisation, « sans objet » pour la voie réservée (d'après la documentation de l'ONISR). | Des valeurs manquantes comptées comme de vraies modalités, ou au contraire des réponses réelles (« aucun équipement ») prises pour des manquants. | Données brutes chargées telles quelles. Dans dbt, une règle **par variable**, d'après la documentation : ` -1` toujours converti en valeur manquante ; `0` converti seulement quand il signifie « non renseigné » ou « inconnue ». Pas d'imputation : les manquants restent visibles (« non renseigné ») et leur taux est suivi. | dbt (à venir) | Profil ci-dessous ; tests dbt (à venir) |
| 10 | **La vitesse maximale autorisée (`vma`) est beaucoup plus souvent manquante depuis 2023** : 1,5 % en 2021-2022, environ 6 % en 2023-2025, au moment où apparaissent les lieux multiples. | Une hausse artificielle des « non renseigné » dans le temps, et un biais si les manquants ne sont pas répartis au hasard (par exemple selon le type de route ou la gravité). | Signaler la rupture ; vérifier dans l'analyse si le taux de manquants dépend de la gravité avant d'utiliser `vma`. | Analyse | Profil ci-dessous |
| 11 | **La largeur de la route (`larrout`) est manquante à 68-95 %** selon les années. | Une variable inexploitable, ou des conclusions sur une petite partie non représentative des accidents. | Variable écartée de l'analyse. | Analyse | Profil ci-dessous |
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

## Profil des valeurs manquantes (en % des lignes)

Valeurs comptées comme manquantes : ` -1`, `N/A` et cellules vides. Le code `0` n'est pas compté ici, car son sens dépend de la variable (voir le point 5).

| Variable | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Vitesse maximale autorisée (`vma`) | 1,5 | 1,6 | 6,5 | 5,2 | 6,0 |
| Régime de circulation (`circ`) | 5,7 | 5,7 | 7,1 | 6,2 | 5,8 |
| Nombre de voies (`nbv`) | 1,0 | 1,0 | 5,9 | 5,9 | 5,6 |
| Largeur de la route (`larrout`) | 95,2 | 93,0 | 74,2 | 69,2 | 67,8 |
| Adresse (`adr`) | 1,0 | 2,2 | 2,5 | 4,2 | 3,8 |
| Année de naissance (`an_nais`) | 2,4 | 2,3 | 2,1 | 2,1 | 2,0 |
| Sexe (`sexe`) | 2,4 | 2,2 | 1,9 | 1,9 | 1,8 |
| Motif du trajet (`trajet`) | 2,5 | 2,3 | 2,0 | 2,1 | 2,0 |
| Gravité (`grav`) | 0,0 | 0,2 | 0,1 | 0,0 | 0,0 |

Les variables clés des accidents (éclairage, météo, type de collision, intersection, coordonnées, catégorie de route et de véhicule) sont complètes à plus de 99,8 %.
