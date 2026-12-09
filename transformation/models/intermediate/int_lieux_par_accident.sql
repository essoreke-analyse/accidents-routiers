-- Un seul lieu par accident.
-- Depuis 2023, environ 16 000 accidents par an ont plusieurs lieux (une ligne par voie
-- à une intersection). La catégorie de route est toujours la même entre ces lignes,
-- mais la vitesse maximale diffère dans environ 30 % des cas.
-- Règle retenue : garder la voie dont la vitesse maximale autorisée est la plus élevée,
-- règle déterministe et utile pour étudier la gravité. Le nombre de lieux est conservé.
with lieux as (
    select
        *,
        count(*) over (partition by num_acc) as nb_lieux,
        row_number() over (
            partition by num_acc
            order by vitesse_max desc nulls last, nombre_voies desc nulls last, voie
        ) as rang
    from {{ ref('stg_lieux') }}
)

select * except (rang)
from lieux
where rang = 1
