-- Um deputado por linha. Nome, UF e partido vêm da despesa mais recente.
with ultima as (
    select
        deputado_id,
        nome_parlamentar,
        uf,
        partido
    from {{ ref('fct_despesas') }}
    qualify row_number() over (
        partition by deputado_id order by competencia desc, despesa_id desc
    ) = 1
),

totais as (
    select
        deputado_id,
        count(*)                         as n_despesas,
        sum(valor_liquido)               as valor_total,
        count(distinct competencia)      as meses_com_gasto,
        min(competencia)                 as primeira_competencia,
        max(competencia)                 as ultima_competencia,
        count(distinct partido)          as n_partidos
    from {{ ref('fct_despesas') }}
    group by deputado_id
)

select
    u.deputado_id,
    u.nome_parlamentar,
    u.uf,
    u.partido,
    t.n_despesas,
    t.valor_total,
    t.meses_com_gasto,
    t.valor_total / nullif(t.meses_com_gasto, 0)  as valor_medio_mensal,
    t.primeira_competencia,
    t.ultima_competencia,
    t.n_partidos,
    'https://www.camara.leg.br/internet/deputado/bandep/' || u.deputado_id || '.jpg'  as url_foto,
    'https://www.camara.leg.br/deputados/' || u.deputado_id                           as url_perfil
from ultima u
join totais t using (deputado_id)
