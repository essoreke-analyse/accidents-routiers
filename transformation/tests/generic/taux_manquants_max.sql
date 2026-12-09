{#
  Échoue si la part de valeurs manquantes (NULL) d'une colonne dépasse un seuil.
  Sert d'alarme si la collecte de l'ONISR change une année.
  Le test renvoie une ligne par année au-dessus du seuil.
#}
{% test taux_manquants_max(model, column_name, seuil, par='annee') %}

select
    {{ par }},
    count(*) as nb_lignes,
    countif({{ column_name }} is null) / count(*) as taux_manquants
from {{ model }}
group by {{ par }}
having countif({{ column_name }} is null) / count(*) > {{ seuil }}

{% endtest %}
