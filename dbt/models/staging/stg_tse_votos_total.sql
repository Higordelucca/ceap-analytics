select
    ano_eleicao,
    uf,
    municipio_chave,
    municipio_nome,
    votos_total
from {{ source('referencia', 'tse_votos_total_municipio') }}
