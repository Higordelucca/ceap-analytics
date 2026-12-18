-- Um fornecedor por documento (CNPJ ou CPF pseudonimizado).
with base as (
    select *
    from {{ ref('fct_despesas') }}
    where fornecedor_documento is not null
),

nome_mais_usado as (
    select fornecedor_documento, fornecedor_nome
    from base
    where fornecedor_nome is not null
    group by fornecedor_documento, fornecedor_nome
    qualify row_number() over (
        partition by fornecedor_documento order by count(*) desc, fornecedor_nome
    ) = 1
),

categoria_principal as (
    select fornecedor_documento, categoria
    from base
    group by fornecedor_documento, categoria
    qualify row_number() over (
        partition by fornecedor_documento order by sum(valor_liquido) desc, categoria
    ) = 1
)

select
    b.fornecedor_documento,
    min(n.fornecedor_nome)          as fornecedor_nome,
    min(b.fornecedor_tipo)          as fornecedor_tipo,
    min(c.categoria)                as categoria_principal,
    count(*)                              as n_despesas,
    count(distinct b.deputado_id)         as n_deputados,
    sum(b.valor_liquido)                  as valor_total,
    min(b.competencia)                    as primeira_competencia,
    max(b.competencia)                    as ultima_competencia
from base b
left join nome_mais_usado n using (fornecedor_documento)
left join categoria_principal c using (fornecedor_documento)
group by b.fornecedor_documento
