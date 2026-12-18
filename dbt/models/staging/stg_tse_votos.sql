select
    ano_eleicao,
    uf,
    municipio_chave,
    municipio_nome,
    deputado_cpf_hash,
    nome_urna,
    partido_eleicao,
    situacao_eleicao,
    votos
from {{ source('referencia', 'tse_votos_municipio') }}
