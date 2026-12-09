{#
  Par défaut, dbt nomme les datasets "<dataset du profil>_<schema>" (dev_staging).
  On garde des noms simples : staging, intermediate, marts.
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
