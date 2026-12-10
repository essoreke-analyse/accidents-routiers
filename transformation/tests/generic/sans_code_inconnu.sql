{# Échoue si un code n'a pas trouvé de libellé dans seeds/libelles_codes.csv. #}
{% test sans_code_inconnu(model, column_name) %}

select {{ column_name }}
from {{ model }}
where starts_with({{ column_name }}, 'Code inconnu')

{% endtest %}
