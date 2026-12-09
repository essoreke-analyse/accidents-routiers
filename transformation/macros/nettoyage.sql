{#
  Règles de nettoyage communes, appliquées colonne par colonne dans la couche staging.
  Les données brutes (dataset raw) sont toutes en texte et ne sont jamais modifiées.
#}

{# Texte sans espaces autour (espaces insécables compris, code 160) ; " -1", "N/A" et cellule vide deviennent NULL. #}
{% macro texte(colonne) -%}
    nullif(nullif(nullif(trim(replace({{ colonne }}, code_points_to_string([160]), ' ')), ''), '-1'), 'N/A')
{%- endmacro %}

{# Identifiant : on retire tous les espaces, y compris insécables ("267 638" -> "267638"). #}
{% macro identifiant(colonne) -%}
    nullif(regexp_replace({{ colonne }}, r'[\s\x{00A0}\x{202F}]', ''), '')
{%- endmacro %}

{#
  Code numérique. codes_inconnus : codes qui, d'après la documentation de l'ONISR,
  signifient « non renseigné » ou « inconnu » pour CETTE variable (souvent 0, pas toujours).
  Ils deviennent NULL. Les autres codes, y compris 0 quand il a un vrai sens
  (« aucun équipement », « sans objet »), sont conservés.
#}
{% macro code(colonne, codes_inconnus=[]) -%}
    {%- if codes_inconnus | length > 0 -%}
    case
        when {{ texte(colonne) }} in ({% for c in codes_inconnus %}'{{ c }}'{% if not loop.last %}, {% endif %}{% endfor %}) then null
        else safe_cast({{ texte(colonne) }} as int64)
    end
    {%- else -%}
    safe_cast({{ texte(colonne) }} as int64)
    {%- endif -%}
{%- endmacro %}

{# Nombre décimal écrit avec une virgule ("49,518536" -> 49.518536). #}
{% macro decimal(colonne) -%}
    safe_cast(replace({{ texte(colonne) }}, ',', '.') as float64)
{%- endmacro %}

{# Empile une table brute sur toutes les années listées dans la variable annees. #}
{% macro union_annees(table) -%}
    {%- for annee in var('annees') %}
    select * from {{ source('raw', table ~ '_' ~ annee) }}
    {%- if not loop.last %}
    union all
    {%- endif -%}
    {%- endfor %}
{%- endmacro %}
