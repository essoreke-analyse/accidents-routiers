-- Une ligne par accident : date, heure, lieu administratif, conditions.
with source as (
    {{ union_annees('caracteristiques') }}
)

select
    {{ identifiant('num_acc') }}                                  as num_acc,
    safe_cast(annee_fichier as int64)                            as annee,
    date(
        safe_cast({{ texte('an') }} as int64),
        safe_cast({{ texte('mois') }} as int64),
        safe_cast({{ texte('jour') }} as int64)
    )                                                            as date_accident,
    safe_cast(concat({{ texte('hrmn') }}, ':00') as time)       as heure_accident,  -- "07:32" -> 07:32:00
    {{ code('lum') }}                                            as code_luminosite,
    {{ code('agg') }}                                            as code_agglomeration,
    {{ code('int') }}                                            as code_intersection,
    {{ code('atm') }}                                            as code_meteo,
    {{ code('col') }}                                            as code_collision,
    {{ texte('dep') }}                                           as departement,
    {{ texte('com') }}                                           as commune,
    {{ texte('adr') }}                                           as adresse,
    {{ decimal('lat') }}                                         as latitude,
    {{ decimal('long') }}                                        as longitude
from source
