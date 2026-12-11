-- Une ligne par accident : conditions, lieu et bilan humain.
-- Sert aux indicateurs de Power BI (nombre d'accidents, part d'accidents mortels).
with usagers as (
    select
        num_acc,
        count(*)                                                     as nb_usagers,
        count(distinct id_vehicule)                                  as nb_vehicules,
        countif(est_tue)                                             as nb_tues,
        countif(gravite = 'Blessé hospitalisé')                      as nb_blesses_hospitalises,
        countif(gravite = 'Blessé léger')                            as nb_blesses_legers,
        countif(est_tue is null)                                     as nb_gravite_inconnue,
        countif(mode_deplacement = 'Piéton') > 0                     as implique_pieton,
        countif(mode_deplacement = 'Vélo') > 0                       as implique_velo,
        countif(mode_deplacement = 'Deux ou trois-roues motorisé') > 0 as implique_deux_roues_motorise,
        countif(groupe_vehicule = 'Poids lourd') > 0                 as implique_poids_lourd
    from {{ ref('mart_usagers') }}
    group by num_acc
)

select
    a.num_acc,
    a.annee,
    a.date_accident,
    a.heure_accident,
    a.departement,
    a.commune,
    c.nom_commune,
    a.latitude,
    a.longitude,
    {{ libelle('agglomeration', 'a.code_agglomeration') }}   as agglomeration,
    {{ libelle('categorie_route', 'l.code_categorie_route') }} as categorie_route,
    l.vitesse_max,
    l.voie,
    -- Numéro de route normalisé (« AUTOROUTE A23 » -> A23, « RD 643 » ou « 643 » sur une départementale -> D643).
    -- Seulement pour les autoroutes, nationales et départementales dont la voie contient un numéro.
    case
        when l.code_categorie_route in (1, 2, 3) and regexp_contains(upper(l.voie), r'[0-9]')
            then concat(case l.code_categorie_route when 1 then 'A' when 2 then 'N' else 'D' end,
                        regexp_extract(upper(l.voie), r'([0-9]+)'))
    end                                                      as route,
    {{ libelle('luminosite', 'a.code_luminosite') }}         as luminosite,
    {{ libelle('meteo', 'a.code_meteo') }}                   as meteo,
    {{ libelle('collision', 'a.code_collision') }}           as type_collision,
    coalesce(u.nb_usagers, 0)                                as nb_usagers,
    coalesce(u.nb_vehicules, 0)                              as nb_vehicules,
    coalesce(u.nb_tues, 0)                                   as nb_tues,
    coalesce(u.nb_blesses_hospitalises, 0)                   as nb_blesses_hospitalises,
    coalesce(u.nb_blesses_legers, 0)                         as nb_blesses_legers,
    coalesce(u.nb_gravite_inconnue, 0)                       as nb_gravite_inconnue,
    coalesce(u.nb_tues, 0) > 0                               as est_mortel,
    coalesce(u.implique_pieton, false)                       as implique_pieton,
    coalesce(u.implique_velo, false)                         as implique_velo,
    coalesce(u.implique_deux_roues_motorise, false)          as implique_deux_roues_motorise,
    coalesce(u.implique_poids_lourd, false)                  as implique_poids_lourd
from {{ ref('stg_caracteristiques') }} as a
left join {{ ref('int_lieux_par_accident') }} as l on l.num_acc = a.num_acc
left join usagers as u on u.num_acc = a.num_acc
left join {{ ref('communes') }} as c on c.code_commune = a.commune
