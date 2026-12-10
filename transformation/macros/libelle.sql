{#
  Traduit un code en libellé lisible, d'après la table de référence seeds/libelles_codes.csv
  (construite à partir de la documentation de l'ONISR).
  - code manquant (NULL)          -> 'Non renseigné'
  - code absent de la référence   -> 'Code inconnu (x)', repéré par le test sans_code_inconnu
  L'alias ref_libelle est volontairement long : un alias court comme « l » serait confondu
  par BigQuery avec l'alias d'une table du modèle appelant (l = lieux).
#}
{% macro libelle(variable, colonne) -%}
    coalesce(
        (select ref_libelle.libelle
         from {{ ref('libelles_codes') }} as ref_libelle
         where ref_libelle.variable = '{{ variable }}'
           and ref_libelle.code = cast({{ colonne }} as string)),
        case
            when {{ colonne }} is null then 'Non renseigné'
            else concat('Code inconnu (', cast({{ colonne }} as string), ')')
        end
    )
{%- endmacro %}
