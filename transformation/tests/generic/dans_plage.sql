{# Échoue pour chaque valeur non manquante en dehors de [min, max]. #}
{% test dans_plage(model, column_name, min, max) %}

select {{ column_name }}
from {{ model }}
where {{ column_name }} is not null
  and ({{ column_name }} < {{ min }} or {{ column_name }} > {{ max }})

{% endtest %}
