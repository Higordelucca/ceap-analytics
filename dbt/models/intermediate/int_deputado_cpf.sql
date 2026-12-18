-- Liga o id da Câmara ao hash do CPF, usado para cruzar com o TSE.
select distinct deputado_id, deputado_cpf_hash
from {{ ref('stg_despesas') }}
where deputado_id is not null and deputado_cpf_hash is not null
