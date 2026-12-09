-- Une ligne par lieu. Depuis 2023, un accident peut avoir plusieurs lieux
-- (une ligne par voie à une intersection) : le choix d'un lieu par accident
-- se fait dans intermediate/int_lieux_par_accident.
with source as (
    {{ union_annees('lieux') }}
)

select
    {{ identifiant('num_acc') }}                                  as num_acc,
    safe_cast(annee_fichier as int64)                            as annee,
    {{ code('catr') }}                                           as code_categorie_route,
    {{ texte('voie') }}                                          as voie,
    {{ code('circ') }}                                           as code_regime_circulation,
    -- 0 voie est impossible : 0 vaut « non renseigné » (doc ONISR, p. 3).
    -- "#ERREUR" et "#VALEURMULTI" deviennent NULL via safe_cast.
    {{ code('nbv', codes_inconnus=['0']) }}                      as nombre_voies,
    {{ code('vosp') }}                                           as code_voie_reservee,      -- 0 = sans objet, conservé
    {{ code('prof') }}                                           as code_profil,
    {{ code('plan') }}                                           as code_trace,
    {{ code('surf') }}                                           as code_surface,
    {{ code('infra') }}                                          as code_infrastructure,     -- 0 = aucun, conservé
    {{ code('situ') }}                                           as code_situation,          -- 0 = aucun, conservé
    {{ decimal('lartpc') }}                                      as largeur_terre_plein,
    -- larrout : 68 à 95 % de valeurs manquantes selon l'année, gardée mais écartée de l'analyse.
    {{ decimal('larrout') }}                                     as largeur_chaussee,
    -- Vitesse : les valeurs hors de 5-130 km/h (0, 500, 900...) sont des erreurs de saisie.
    case
        when safe_cast({{ texte('vma') }} as int64) between 5 and 130
            then safe_cast({{ texte('vma') }} as int64)
    end                                                          as vitesse_max,
    safe_cast({{ texte('vma') }} as int64) is not null
        and safe_cast({{ texte('vma') }} as int64) not between 5 and 130
                                                                 as vitesse_max_incoherente
from source
