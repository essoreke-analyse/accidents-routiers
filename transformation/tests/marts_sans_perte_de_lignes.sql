-- Les jointures de la couche marts ne doivent ni perdre ni dupliquer de lignes,
-- et le nombre de tués doit rester identique à celui des données nettoyées.
-- Le test échoue s'il renvoie une ligne.
with controles as (
    select 'usagers' as controle,
           (select count(*) from {{ ref('stg_usagers') }}) as attendu,
           (select count(*) from {{ ref('mart_usagers') }}) as obtenu
    union all
    select 'tues',
           (select countif(est_tue) from {{ ref('stg_usagers') }}),
           (select countif(est_tue) from {{ ref('mart_usagers') }})
    union all
    select 'accidents',
           (select count(*) from {{ ref('stg_caracteristiques') }}),
           (select count(*) from {{ ref('mart_accidents') }})
    union all
    select 'tues dans mart_accidents',
           (select countif(est_tue) from {{ ref('stg_usagers') }}),
           (select sum(nb_tues) from {{ ref('mart_accidents') }})
)

select * from controles where attendu != obtenu
