-- Chaque code ne doit avoir qu'un seul libellé, sinon les traductions sont ambiguës.
select variable, code, count(*) as nb
from {{ ref('libelles_codes') }}
group by variable, code
having count(*) > 1
