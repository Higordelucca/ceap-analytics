-- Agregado leve para séries temporais e comparações por UF, partido e categoria.
select
    competencia,
    ano,
    mes,
    uf,
    partido,
    categoria,
    count(*)                      as n_despesas,
    count(distinct deputado_id)   as n_deputados,
    sum(valor_liquido)            as valor_total
from {{ ref('fct_despesas') }}
group by all
