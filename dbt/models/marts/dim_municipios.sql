-- Municípios com eleição registrada no TSE, com resumo da votação em deputados da cota.
with nomes as (
    select
        municipio_chave,
        min(uf)              as uf,
        min(municipio_nome)  as municipio_nome
    from {{ ref('stg_tse_votos_total') }}
    group by municipio_chave
),

votos as (
    select
        municipio_chave,
        count(distinct deputado_id)  as n_deputados_votados
    from {{ ref('fct_votos_municipio') }}
    group by municipio_chave
)

select
    n.municipio_chave,
    n.uf,
    n.municipio_nome,
    coalesce(v.n_deputados_votados, 0)  as n_deputados_votados
from nomes n
left join votos v using (municipio_chave)
