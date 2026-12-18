-- Votos de cada deputado que usou a cota, por município e eleição.
with votos as (
    select v.*, d.deputado_id
    from {{ ref('stg_tse_votos') }} v
    join {{ ref('int_deputado_cpf') }} d using (deputado_cpf_hash)
),

total_candidato as (
    select ano_eleicao, deputado_id, sum(votos) as votos_candidato
    from votos
    group by all
)

select
    v.ano_eleicao,
    v.municipio_chave,
    v.uf,
    v.deputado_id,
    v.nome_urna,
    v.partido_eleicao,
    v.situacao_eleicao,
    v.votos,
    t.votos_total                                as votos_total_municipio,
    v.votos / nullif(t.votos_total, 0)           as participacao_no_municipio,
    v.votos / nullif(c.votos_candidato, 0)       as participacao_no_candidato
from votos v
join {{ ref('stg_tse_votos_total') }} t using (ano_eleicao, municipio_chave)
join total_candidato c using (ano_eleicao, deputado_id)
where v.votos > 0
