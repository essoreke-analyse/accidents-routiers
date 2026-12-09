-- Une ligne par véhicule impliqué.
with source as (
    {{ union_annees('vehicules') }}
)

select
    {{ identifiant('id_vehicule') }}                              as id_vehicule,
    {{ identifiant('num_acc') }}                                  as num_acc,
    safe_cast(annee_fichier as int64)                            as annee,
    {{ texte('num_veh') }}                                       as num_veh,
    {{ code('senc', codes_inconnus=['0']) }}                     as code_sens_circulation,   -- 0 = inconnu
    {{ code('catv', codes_inconnus=['0']) }}                     as code_categorie_vehicule, -- 0 = indéterminable
    {{ code('obs') }}                                            as code_obstacle_fixe,      -- 0 = sans objet, conservé
    {{ code('obsm') }}                                           as code_obstacle_mobile,    -- 0 = aucun, conservé
    {{ code('choc') }}                                           as code_point_choc,         -- 0 = aucun, conservé
    {{ code('manv', codes_inconnus=['0']) }}                     as code_manoeuvre,          -- 0 = inconnue
    {{ code('motor', codes_inconnus=['0']) }}                    as code_motorisation,       -- 0 = inconnue
    {{ code('occutc') }}                                         as nb_occupants_transport_commun
from source
