-- Só despesas de deputados (sem lideranças), com atributos usados nas análises e no modelo.
select
    *,
    data_emissao is not null and isodow(data_emissao) in (6, 7)   as emitida_fim_de_semana,
    data_emissao is null
        or abs(datediff('month', data_emissao, competencia)) > 12  as data_inconsistente,
    valor_liquido < 0                                            as is_estorno
from {{ ref('stg_despesas') }}
where not is_lideranca
