-- Camada de staging: tipos já vêm da ingestão; aqui entram rótulos e flags simples.
select
    despesa_id,
    deputado_id,
    deputado_cpf_hash,
    deputado_id is null                                   as is_lideranca,
    nome_parlamentar,
    nullif(uf, 'NA')                                      as uf,
    partido,
    legislatura,
    categoria_id,
    categoria,
    especificacao,
    fornecedor_nome,
    fornecedor_documento,
    case
        when fornecedor_documento like 'PF-%' then 'PF'
        when length(fornecedor_documento) = 14 then 'PJ'
        else 'Outro'
    end                                                   as fornecedor_tipo,
    numero_documento,
    tipo_documento_id,
    case tipo_documento_id
        when 0 then 'Nota fiscal'
        when 1 then 'Recibo'
        when 2 then 'Despesa no exterior'
        when 4 then 'Nota fiscal eletrônica'
        else 'Outro'
    end                                                   as tipo_documento,
    data_emissao,
    make_date(ano::int, mes::int, 1)                      as competencia,
    ano,
    mes,
    coalesce(valor_documento, 0)                          as valor_documento,
    coalesce(valor_glosa, 0)                              as valor_glosa,
    valor_liquido,
    coalesce(valor_restituicao, 0)                        as valor_restituicao,
    parcela,
    trecho,
    documento_id,
    url_documento
from {{ source('camara', 'despesas') }}
