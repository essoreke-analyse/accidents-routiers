# Note de cadrage : tableau de bord « Mortalité routière » pour un conseil départemental

*Version 1, décembre 2026. À valider avant toute construction dans Power BI.*

## 1. Pour qui ?

**Utilisateur principal :** la direction des routes d'un conseil départemental, et l'élu en charge des routes et des mobilités.

**Ce qu'il gère :** le réseau des routes départementales, sur lequel ont lieu près de la moitié des décès (45 % des tués de 2021 à 2025 sur les routes départementales hors agglomération). Il décide des aménagements (glissières, dégagement des abords, carrefours), des limitations de vitesse sur son réseau et de l'ordre de priorité des travaux, avec un budget limité.

**Usage attendu :** une consultation quelques fois par an, pour préparer un programme de travaux, une commission ou un bilan annuel. L'utilisateur n'est pas statisticien : aucun odds ratio ni terme technique à l'écran.

## 2. Pour décider quoi ? Les quatre questions

| # | Question du décideur | Décision qu'elle éclaire |
|---|---|---|
| Q1 | Quelle est la situation sur mon département, et comment évolue-t-elle ? | Faire le bilan annuel, fixer un objectif |
| Q2 | Mon département fait-il mieux ou moins bien que ce qu'on attendrait, vu le type de ses accidents ? | Savoir s'il y a un problème propre au territoire |
| Q3 | Où et dans quelles conditions meurt-on sur mon réseau ? | Choisir les routes et les types d'aménagement prioritaires |
| Q4 | Qui sont les victimes ? | Cibler les usagers à protéger (deux-roues, piétons âgés, cyclistes) |

## 3. Avec quels indicateurs ?

| Indicateur | Définition | Question |
|---|---|---|
| Accidents corporels | Accidents avec au moins une victime, relevés par les forces de l'ordre | Q1 |
| Tués | Personnes décédées sur le coup ou dans les 30 jours | Q1 |
| Part d'accidents mortels | Accidents avec au moins un tué / accidents corporels | Q1 |
| Évolution 2021-2025 | Tués par année, comparés à la moyenne nationale | Q1 |
| Tués attendus | Somme des probabilités d'être tué prédites par la régression pour chaque usager du département, avec les effets moyens de la France entière | Q2 |
| Indice observé / attendu | Tués observés / tués attendus. 1 = comme attendu ; au-dessus de 1 = plus de tués qu'attendu | Q2 |
| Répartition des tués | Par type de route, localisation (agglomération ou non), obstacle heurté, vitesse autorisée, luminosité | Q3 |
| Carte des accidents mortels | Position GPS de chaque accident mortel | Q3 |
| Répartition des tués par usager | Mode de déplacement, âge, sexe | Q4 |

Chaque pourcentage sera affiché avec le **nombre** correspondant : « 45 % des tués » ne dit rien sans « 7 653 tués ».

## 4. Pages

1. **Vue d'ensemble (Q1).** Chiffres clés de l'année et de la période, courbe 2021-2025, comparaison avec la France. Un filtre « département » en haut, commun à toutes les pages.
2. **Comparaison des départements (Q2).** Carte de France colorée selon l'indice observé / attendu, et classement. Avertissement visible sur les limites (voir partie 6).
3. **Où agir ? (Q3).** Répartition des tués par type de route et par obstacle heurté, carte des accidents mortels du département, filtres par type de route et par période.
4. **Qui protéger ? (Q4).** Répartition des tués par mode de déplacement et par âge, comparée à la France.
5. **Méthode et limites.** Source, définitions, règles de qualité, lien vers le dépôt GitHub.

## 5. Données nécessaires

| Besoin | Source | État |
|---|---|---|
| Accidents et bilan humain | `marts.mart_accidents` (BigQuery) | Disponible |
| Usagers, obstacles, âges | `marts.mart_usagers` (BigQuery) | Disponible |
| Tués attendus par département | Nouvelle table, calculée en Python à partir du modèle de régression, puis chargée dans BigQuery | À construire |
| Noms des départements | Référentiel officiel de l'Insee (code officiel géographique), en seed dbt | À ajouter |

Connexion : Power BI Desktop, connecteur Google BigQuery, en mode import (les données changent une fois par an).

## 6. Précautions d'interprétation à afficher

- **Gravité, pas risque :** les données ne contiennent que des accidents. Le tableau de bord ne mesure pas le risque d'avoir un accident (il faudrait connaître le trafic).
- **Associations, pas causes :** l'indice observé / attendu signale un écart, il ne l'explique pas.
- **Pratiques d'enregistrement :** les forces de l'ordre n'enregistrent pas toutes les accidents de la même façon. Par exemple, Paris et la petite couronne ont environ trois fois moins de tués qu'attendu, ce qui peut venir de nombreux accidents légers enregistrés plutôt que d'une sécurité réellement trois fois meilleure. L'indice doit être lu comme un signal à vérifier.
- **Petits nombres :** dans un département peu peuplé, quelques décès de plus ou de moins font varier fortement l'indice d'une année sur l'autre. L'indice sera calculé sur 5 ans, avec un intervalle de confiance.

## 7. Hors du périmètre

- Le risque par kilomètre parcouru (pas de données de trafic).
- L'évaluation de l'effet d'un aménagement réalisé (il faudrait des données avant et après sur les sites concernés).
- Les accidents sans victime (absents du fichier BAAC).

## 8. Points à décider

- **Outre-mer :** garder les départements et territoires d'outre-mer dans les comparaisons, ou les afficher à part, leur contexte routier étant très différent ?
- **Période de l'indice :** 5 ans cumulés (plus stable) ou année par année (plus réactif) ?
- **Département de démonstration :** pour les captures du portfolio, quel département mettre en avant ?
