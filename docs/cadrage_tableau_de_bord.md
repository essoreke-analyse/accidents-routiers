# Note de cadrage : tableau de bord « Mortalité routière » pour un conseil départemental

*Version 3, décembre 2026. Version 2 : design retenu et interactions (parties 9 et 10). Version 3 : évolutions après la première version du tableau de bord (partie 11).*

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

## 9. Design retenu

Maquettes : canevas « Tableau de bord mortalité routière : pistes de design », page « Synthèse : 5 pages ».

- Fond blanc, barre de navigation latérale bleu profond (#12263A) avec la page active en bleu vif (#2F5BEA), une seule police (Segoe UI).
- Titres rédigés comme des constats, calculés selon le département choisi (« Dans le Nord, un tué sur quatre est un piéton »).
- Une seule couleur d'accent, le bleu vif, pour le département choisi ; la France en gris pour comparaison.
- Sources et définitions regroupées en bas de la barre latérale et sur la page Méthode, pour ne pas encombrer les autres pages.

## 10. Interactions

Les maquettes montrent un état figé (le Nord) ; le tableau de bord est interactif.

**Sur toutes les pages**
- Filtre « Département » en liste déroulante avec recherche, appliqué à toutes les pages ; filtre « Année » là où il a du sens.
- Navigation par boutons dans la barre latérale, avec la page active bien visible.
- Infobulles au survol de chaque graphique, avec les nombres et pas seulement les pourcentages.
- Bouton « Réinitialiser les filtres ».

**1. Vue d'ensemble** : chiffres clés, courbe et constats recalculés pour le département et l'année choisis ; un clic sur un constat mène à la page qui le détaille.

**2. Comparaison** : carte de France des départements colorée selon l'indice observé / attendu ; recherche d'un département, mis en évidence sur la carte et dans le classement ; choix Métropole ou Outre-mer ; infobulle avec tués, tués attendus et intervalle de confiance.

**3. Où agir** : la carte des accidents mortels au centre de la page ; filtres par année, type de route, localisation (agglomération ou non) et luminosité ; un clic sur une barre (par exemple « En agglomération ») filtre la carte ; infobulle par accident (date, route, nombre de tués, conditions).

**4. Qui protéger** : un clic sur un mode de déplacement (piéton, vélo, deux-roues...) met à jour le détail à droite (âge, lieu, nuit), comparé à la France.

**5. Méthode et limites** : page fixe, avec le lien vers le dépôt GitHub.

## 11. Évolutions après la première version

La première version a été relue comme le ferait l'utilisateur. Plusieurs choix ont changé.

| Changement | Pourquoi |
|---|---|
| La carte GPS des accidents mortels est remplacée par le classement des 15 routes et des 10 communes qui comptent le plus de tués | Un nuage de points ne dit pas où agir. Un chef de service raisonne par route et par commune : « l'A23 compte 11 tués en cinq ans » se traduit directement en programme de travaux. |
| Ajout des tués par million d'habitants (population municipale Insee) | C'est l'indicateur officiel de l'ONISR pour comparer les territoires ; il complète l'indice observé / attendu, qui reste propre à ce projet. |
| Avertissement automatique sous 20 tués | Dans un petit département ou sur une seule année, un pourcentage peut reposer sur trois ou quatre décès. |
| Carte de France dessinée par une mesure DAX en SVG | Les cartes Azure Maps demandent une connexion à un compte ; la carte doit fonctionner partout. Limite : elle n'est pas cliquable, le choix du département se fait avec le filtre. |
| Nouvelle page « Fiche département » | Le tableau de bord est consulté quelques fois par an, souvent pour préparer une réunion : une page de synthèse à exporter en PDF répond à cet usage. |
| Bouton « Réinitialiser les filtres » et date des données dans la barre latérale | Savoir de quand datent les chiffres et revenir à la vue France en un clic. |

**Décisions sur les points ouverts de la partie 8**

- **Outre-mer :** l'indice et la carte portent sur les 96 départements de métropole ; les classements des routes et des communes gardent toute la France, avec le nom du département.
- **Période de l'indice :** 5 ans cumulés, pour limiter l'effet des petits nombres.
- **Département de démonstration :** le Nord, qui a beaucoup d'accidents et un indice nettement au-dessus de 1.
