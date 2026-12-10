# Journal de qualité des données

Chaque problème rencontré dans les données BAAC est consigné ici : ce qui a été constaté, son impact, la décision prise et la preuve (test, rapport ou modèle dbt). Les rapports produits automatiquement à chaque chargement sont dans `rapports/`. Les modèles et tests dbt sont dans `transformation/`.

| # | Constat | Impact si on l'ignore | Décision | Où c'est traité | Preuve |
|---|---|---|---|---|---|
| 1 | **En 2022, l'identifiant d'accident s'appelle `Accident_Id`** dans le fichier des caractéristiques, au lieu de `Num_Acc` (les autres années et les autres fichiers utilisent `Num_Acc`). | Impossible de relier les accidents 2022 à leurs lieux, véhicules et usagers : l'année entière serait perdue ou mal jointe. | Détecté par le contrôle « colonnes clés présentes », qui a bloqué le chargement. Colonne renommée en `num_acc` à l'ingestion, et changement signalé dans le rapport. | Ingestion (`qualite.py`, fonction `harmoniser`) | Test `test_colonne_renommee_en_2022_harmonisee` ; rapport `qualite_ingestion_2022.md` |
| 2 | **Plusieurs lieux pour un même accident à partir de 2023** (environ 15 700 accidents par an, soit 29 %) : une ligne par voie à une intersection. La catégorie de route est toujours identique entre ces lignes, mais la vitesse maximale diffère dans environ 30 % des cas. En 2021 et 2022, un seul lieu par accident. | En joignant les lieux aux usagers, une même personne est comptée plusieurs fois : le nombre de tués et tous les taux sont faux. | Un seul lieu gardé par accident : la voie dont la vitesse maximale autorisée est la plus élevée (règle déterministe, utile pour étudier la gravité). Le nombre de lieux est conservé (`nb_lieux`). | dbt, `int_lieux_par_accident` | Test dbt `unique` sur `num_acc` |
| 3 | **La gravité n'est pas codée dans l'ordre** : 1 = indemne, 2 = tué, 3 = blessé hospitalisé, 4 = blessé léger. | Une moyenne ou un tri sur ce code n'a aucun sens. | Valeurs autorisées contrôlées à l'ingestion et dans dbt ; indicateur explicite `est_tue` (vrai, faux, ou manquant si la gravité est inconnue). | Ingestion et dbt, `stg_usagers` | Test `accepted_values` ; tués par année identiques à l'ingestion |
| 4 | **L'indicateur « blessé hospitalisé » n'est pas comparable avant et après 2018** (changement de saisie par les forces de l'ordre, d'après la documentation de l'ONISR). | Une évolution artificielle des blessés graves dans le temps. | Les analyses dans le temps s'appuient sur les **tués**, un indicateur stable. | Analyse | Documentation ONISR |
| 5 | **Plusieurs formes de valeurs manquantes** : ` -1` (toujours avec une espace devant), `N/A` (adresse), cellules vides (année de naissance). Et **`0` n'a pas le même sens selon la variable** : « non renseigné » pour le motif du trajet, « aucun équipement » pour l'équipement de sécurité, « inconnue » pour la manœuvre et la motorisation, « sans objet » pour la voie réservée (d'après la documentation de l'ONISR). | Des valeurs manquantes comptées comme de vraies modalités, ou au contraire des réponses réelles (« aucun équipement ») prises pour des manquants. | Données brutes chargées telles quelles. Dans dbt, une règle **par variable** (macro `code`) : ` -1`, `N/A` et vide deviennent NULL partout ; les codes « non renseigné » ou « inconnu » propres à chaque variable aussi (trajet 0, manœuvre 0, motorisation 0, sens 0, catégorie de véhicule 0, équipement 8, localisation du piéton 9, action du piéton B). Les `0` qui ont un vrai sens sont conservés. Pas d'imputation. | dbt, couche `staging` | Tests `accepted_values` et `taux_manquants_max` |
| 6 | **Identifiants avec espaces insécables** (ex. « 155 975 242 »). | Des jointures qui échouent silencieusement. | Espaces ignorés dans les contrôles de liens à l'ingestion ; tous les espaces retirés dans dbt (macro `identifiant`). | Ingestion et dbt | Tests `relationships` usagers → véhicules → accidents |
| 7 | **Virgules décimales** dans les coordonnées GPS et les largeurs. | Coordonnées illisibles comme nombres. | Virgule remplacée par un point puis conversion (macro `decimal`). | dbt, couche `staging` | Tests `dans_plage` sur latitude et longitude |
| 8 | **Retour à la ligne caché dans l'en-tête `id_vehicule`** du fichier véhicules 2025. | Colonne introuvable par son nom. | Noms de colonnes nettoyés à la lecture. | Ingestion (`lire_csv`) | Chargement 2025 sans erreur |
| 9 | **Les données ne contiennent que des accidents corporels.** | Conclure à tort sur le *risque* d'avoir un accident (on ne connaît pas les trajets sans accident). | L'analyse porte sur la **gravité** des accidents, pas sur leur fréquence. Limite écrite dans le README. | Analyse | README |
| 10 | **La vitesse maximale autorisée (`vma`) semble beaucoup plus souvent manquante depuis 2023** : 1,5 % des lignes en 2021-2022, environ 6 % en 2023-2025. **Cause trouvée :** ces manquants concernent surtout les voies secondaires des accidents à plusieurs lieux. Une fois un seul lieu gardé par accident (point 2), le taux retombe entre 1,4 % et 2,0 % chaque année. | Une fausse rupture dans le temps, et une variable jugée moins fiable qu'elle ne l'est. | Rupture expliquée par le changement de format, pas par la collecte. Seuil d'alerte à 8 % dans dbt. Voir le point 16 sur le lien avec la gravité. | dbt et analyse | Test `taux_manquants_max` ; comparaison `stg_lieux` / `int_lieux_par_accident` |
| 11 | **La largeur de la route (`larrout`) est manquante à 68-95 %** selon les années. | Une variable inexploitable, ou des conclusions sur une petite partie non représentative des accidents. | Colonne gardée dans `stg_lieux` mais écartée de l'analyse. | Analyse | Profil ci-dessous |
| 12 | **Vitesses impossibles** : 0, 1, 2, 500, 900 km/h... (165 lignes sur 5 ans). | Des moyennes et des catégories de vitesse faussées. | Valeurs hors de 5-130 km/h mises à NULL, avec un indicateur `vitesse_max_incoherente` pour les retrouver. | dbt, `stg_lieux` | Test `dans_plage` (5-130) |
| 13 | **Le nombre de voies contient du texte** (`#VALEURMULTI` : 128 lignes depuis 2023, `#ERREUR` : 1 ligne en 2022) **et des 0** (8 944 lignes). | Conversion en nombre impossible, ou des routes « à 0 voie ». | Texte et 0 mis à NULL (0 = non renseigné selon la documentation). Le taux de manquants passe ainsi à 3 % avant 2023 et 9 % ensuite. | dbt, `stg_lieux` | Test `dans_plage` (1-12) |
| 14 | **Le motif du trajet est inconnu pour près de 30 % des usagers** (code 0 « non renseigné » en plus des -1), et **l'équipement de sécurité est « non déterminable » pour 13 à 14 %**. | Des variables qui paraissent complètes mais ne le sont pas. | Convertis en NULL et signalés ; à utiliser avec prudence dans l'analyse, avec une modalité « non renseigné » visible. | dbt et analyse | Taux calculés sur `stg_usagers` |
| 15 | **Gravité inconnue pour 419 usagers** (60 en 2021, 241 en 2022, 118 en 2023), en lien avec l'ajout des usagers en fuite depuis 2021 (documentation ONISR). | Variable cible manquante pour ces usagers. | `est_tue` laissé à NULL, usagers exclus des calculs de gravité ; alerte si le taux dépasse 0,5 %. | dbt, `stg_usagers` | Test `taux_manquants_max` |
| 16 | **Les vitesses manquantes ne sont pas réparties au hasard** : 5,7 % des usagers concernés sont tués, contre 1,1 % (30 km/h ou moins) à 5,5 % (60-80 km/h) quand la vitesse est connue (2021-2025, un lieu par accident). | Supprimer ces lignes ferait baisser artificiellement la mortalité mesurée et biaiserait la régression. | Lignes conservées, avec une modalité « Non renseigné » dans `tranche_vitesse`, analysée comme les autres. | dbt, `mart_usagers` ; analyse | Taux de tués par tranche de vitesse |
| 17 | **Aucun usager au sexe ou à l'âge non renseigné n'est tué** (12 436 usagers au sexe inconnu, 751 autres à l'âge inconnu, 2021-2025). D'après la documentation de l'ONISR, il s'agit surtout des usagers en fuite, ajoutés aux fichiers depuis 2021. | Dans la régression, une modalité sans aucun tué ne peut pas être estimée (l'odds ratio part vers zéro et le modèle devient instable). | Ces usagers sont écartés de la régression (environ 2 % des usagers) ; le nombre d'exclusions est affiché dans le notebook. Le taux global de tués du modèle est donc un peu plus élevé, mais les comparaisons entre groupes sont peu affectées. | Analyse (`analyse/modele.py`, fonction `preparer`) | Tableau des exclusions dans le notebook |

## Contrôles de cohérence sur 2021-2025

| Année | Accidents | Tués |
|---|---|---|
| 2021 | 56 518 | 3 219 |
| 2022 | 55 302 | 3 550 |
| 2023 | 54 822 | 3 398 |
| 2024 | 54 402 | 3 432 |
| 2025 | 55 093 | 3 515 |

Les colonnes des quatre fichiers sont identiques sur les cinq années, après harmonisation de 2022.

## Profil des valeurs manquantes dans les fichiers bruts (en % des lignes)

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
