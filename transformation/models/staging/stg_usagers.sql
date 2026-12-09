-- Une ligne par usager impliqué (conducteur, passager ou piéton).
with source as (
    {{ union_annees('usagers') }}
)

select
    {{ identifiant('id_usager') }}                                as id_usager,
    {{ identifiant('id_vehicule') }}                              as id_vehicule,
    {{ identifiant('num_acc') }}                                  as num_acc,
    safe_cast(annee_fichier as int64)                            as annee,
    {{ texte('num_veh') }}                                       as num_veh,
    {{ code('place') }}                                          as code_place,
    {{ code('catu') }}                                           as code_categorie_usager,
    -- Gravité : 1 indemne, 2 tué, 3 blessé hospitalisé, 4 blessé léger (codes NON ordonnés).
    {{ code('grav') }}                                           as code_gravite,
    case
        when {{ code('grav') }} = 2 then true
        when {{ code('grav') }} in (1, 3, 4) then false
    end                                                          as est_tue,
    {{ code('sexe') }}                                           as code_sexe,
    {{ code('an_nais') }}                                        as annee_naissance,
    {{ code('trajet', codes_inconnus=['0']) }}                   as code_trajet,             -- 0 = non renseigné
    -- secu : 0 = aucun équipement (conservé), 8 = non déterminable (-> NULL).
    {{ code('secu1', codes_inconnus=['8']) }}                    as code_equipement_1,
    {{ code('secu2', codes_inconnus=['8']) }}                    as code_equipement_2,
    {{ code('secu3', codes_inconnus=['8']) }}                    as code_equipement_3,
    {{ code('locp', codes_inconnus=['9']) }}                     as code_localisation_pieton, -- 9 = inconnue
    -- actp contient des lettres (A, B) : gardé en texte. B = inconnue -> NULL.
    case when {{ texte('actp') }} = 'B' then null else {{ texte('actp') }} end
                                                                 as code_action_pieton,
    {{ code('etatp') }}                                          as code_etat_pieton
from source
