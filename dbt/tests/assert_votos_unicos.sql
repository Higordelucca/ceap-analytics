-- Um registro por eleição, município e deputado.
select ano_eleicao, municipio_chave, deputado_id, count(*) as n
from {{ ref('fct_votos_municipio') }}
group by all
having count(*) > 1
