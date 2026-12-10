-- Une ligne par usager impliqué, avec les informations de son accident, du lieu
-- et de son véhicule, et les codes traduits en libellés.
-- C'est la table d'analyse : la variable cible est est_tue.
with usagers as (
    select * from {{ ref('stg_usagers') }}
),

accidents as (
    select * from {{ ref('stg_caracteristiques') }}
),

lieux as (
    select * from {{ ref('int_lieux_par_accident') }}
),

vehicules as (
    select * from {{ ref('stg_vehicules') }}
),

assemblage as (
    select
        u.id_usager,
        u.num_acc,
        u.id_vehicule,
        u.annee,

        -- Quand
        a.date_accident,
        a.heure_accident,
        extract(hour from a.heure_accident)                            as heure,
        extract(dayofweek from a.date_accident) in (1, 7)              as est_weekend,  -- 1 = dimanche, 7 = samedi

        -- Où
        a.departement,
        a.latitude,
        a.longitude,
        {{ libelle('agglomeration', 'a.code_agglomeration') }}          as agglomeration,
        {{ libelle('intersection', 'a.code_intersection') }}            as intersection,
        {{ libelle('categorie_route', 'l.code_categorie_route') }}      as categorie_route,
        l.vitesse_max,
        l.nb_lieux,
        {{ libelle('trace', 'l.code_trace') }}                          as trace_route,
        {{ libelle('profil', 'l.code_profil') }}                        as profil_route,

        -- Conditions
        {{ libelle('luminosite', 'a.code_luminosite') }}                as luminosite,
        {{ libelle('meteo', 'a.code_meteo') }}                          as meteo,
        {{ libelle('surface', 'l.code_surface') }}                      as surface,
        {{ libelle('collision', 'a.code_collision') }}                  as type_collision,

        -- Véhicule de l'usager (pour un piéton : le véhicule qui l'a heurté)
        v.code_categorie_vehicule,
        {{ libelle('categorie_vehicule', 'v.code_categorie_vehicule') }} as categorie_vehicule,
        {{ libelle('obstacle_fixe', 'v.code_obstacle_fixe') }}          as obstacle_fixe,
        {{ libelle('obstacle_mobile', 'v.code_obstacle_mobile') }}      as obstacle_mobile,
        {{ libelle('manoeuvre', 'v.code_manoeuvre') }}                  as manoeuvre,

        -- Usager
        {{ libelle('categorie_usager', 'u.code_categorie_usager') }}    as categorie_usager,
        {{ libelle('sexe', 'u.code_sexe') }}                            as sexe,
        case
            when u.annee - u.annee_naissance between 0 and 110
                then u.annee - u.annee_naissance
        end                                                            as age,
        {{ libelle('trajet', 'u.code_trajet') }}                        as motif_trajet,
        {{ libelle('equipement', 'u.code_equipement_1') }}              as equipement_principal,

        -- Gravité (variable cible)
        {{ libelle('gravite', 'u.code_gravite') }}                      as gravite,
        u.est_tue

    from usagers as u
    left join accidents as a on a.num_acc = u.num_acc
    left join lieux as l on l.num_acc = u.num_acc
    left join vehicules as v on v.id_vehicule = u.id_vehicule
)

select
    *,

    -- Regroupements pour l'analyse et Power BI
    case
        when heure between 0 and 5 then '00h-06h'
        when heure between 6 and 9 then '06h-10h'
        when heure between 10 and 15 then '10h-16h'
        when heure between 16 and 19 then '16h-20h'
        when heure between 20 and 23 then '20h-24h'
    end                                                                as tranche_horaire,

    case
        when vitesse_max is null then 'Non renseigné'
        when vitesse_max <= 30 then '30 km/h ou moins'
        when vitesse_max <= 50 then '40-50 km/h'
        when vitesse_max <= 80 then '60-80 km/h'
        when vitesse_max <= 110 then '90-110 km/h'
        else '130 km/h'
    end                                                                as tranche_vitesse,

    case
        when age is null then 'Non renseigné'
        when age < 18 then '0-17 ans'
        when age < 25 then '18-24 ans'
        when age < 35 then '25-34 ans'
        when age < 45 then '35-44 ans'
        when age < 55 then '45-54 ans'
        when age < 65 then '55-64 ans'
        when age < 75 then '65-74 ans'
        else '75 ans et plus'
    end                                                                as tranche_age,

    case
        when code_categorie_vehicule is null then 'Non renseigné'
        when code_categorie_vehicule in (1, 80) then 'Vélo'
        when code_categorie_vehicule in (50, 60) then 'Engin de déplacement personnel'
        when code_categorie_vehicule in (2, 30, 31, 32, 33, 34, 41, 42, 43) then 'Deux ou trois-roues motorisé'
        when code_categorie_vehicule in (3, 7) then 'Voiture'
        when code_categorie_vehicule = 10 then 'Utilitaire'
        when code_categorie_vehicule in (13, 14, 15, 16, 17) then 'Poids lourd'
        when code_categorie_vehicule in (37, 38) then 'Bus ou car'
        else 'Autre'
    end                                                                as groupe_vehicule,

    -- Pour un piéton, groupe_vehicule décrit le véhicule qui l'a heurté.
    -- mode_deplacement décrit l'usager lui-même : à utiliser pour comparer la gravité.
    case
        when categorie_usager = 'Piéton' then 'Piéton'
        when code_categorie_vehicule is null then 'Non renseigné'
        when code_categorie_vehicule in (1, 80) then 'Vélo'
        when code_categorie_vehicule in (50, 60) then 'Engin de déplacement personnel'
        when code_categorie_vehicule in (2, 30, 31, 32, 33, 34, 41, 42, 43) then 'Deux ou trois-roues motorisé'
        when code_categorie_vehicule in (3, 7) then 'Voiture'
        when code_categorie_vehicule = 10 then 'Utilitaire'
        when code_categorie_vehicule in (13, 14, 15, 16, 17) then 'Poids lourd'
        when code_categorie_vehicule in (37, 38) then 'Bus ou car'
        else 'Autre'
    end                                                                as mode_deplacement

from assemblage
