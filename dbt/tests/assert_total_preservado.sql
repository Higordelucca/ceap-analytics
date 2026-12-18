-- O total do fato precisa bater com o total de deputados na staging (nenhuma linha perdida).
with stg as (
    select sum(valor_liquido) as total from {{ ref('stg_despesas') }} where not is_lideranca
),
fct as (
    select sum(valor_liquido) as total from {{ ref('fct_despesas') }}
),
agg as (
    select sum(valor_total) as total from {{ ref('agg_gastos_mensais') }}
)
select *
from stg, fct, agg
where abs(stg.total - fct.total) > 0.01
   or abs(stg.total - agg.total) > 0.01
