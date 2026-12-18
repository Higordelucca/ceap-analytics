{% docs __overview__ %}
# Cota Parlamentar em dados

Modelagem dos gastos da **Cota para o Exercício da Atividade Parlamentar (CEAP)** da Câmara dos
Deputados, de 2019 até o ano atual, cruzados com os votos por município do TSE.

## Camadas

| Camada | Materialização | Papel |
|---|---|---|
| `staging` | view | renomeia, tipa e rotula as fontes, sem regra de negócio |
| `intermediate` | view | filtros e atributos derivados usados por mais de um mart |
| `marts` | tabela | tabelas finais lidas pelo app e pelo modelo de anomalias |

## Fontes

- **camara.despesas:** arquivos anuais da CEAP, limpos e validados com pandera na ingestão.
- **referencia.tse_\***: votos por município (2018 e 2022), versionados em `ref/`.

## Testes

Além de chaves únicas, nulos, valores aceitos e integridade referencial, dois testes de
negócio garantem a consistência do pipeline:

- `assert_total_preservado`: o total reembolsado é igual em staging, no fato e no agregado;
- `assert_votos_unicos`: um registro por eleição, município e deputado.

Use o botão de linhagem (canto inferior direito) para ver o caminho das fontes até os marts.

Código: [github.com/Higordelucca/ceap-analytics](https://github.com/Higordelucca/ceap-analytics) ·
App: [cotaparlamentar.streamlit.app](https://cotaparlamentar.streamlit.app/)

© 2026 Higor Vitali De Lucca · código sob a licença MIT · projeto independente, sem vínculo com
a Câmara dos Deputados nem com o TSE.
{% enddocs %}

{% docs despesa_id %}
Chave da despesa no formato `ano-linha` (ex.: `2024-0000123`): ano do arquivo oficial mais a
posição da linha. O `ideDocumento` da Câmara não serve como chave, porque se repete e vale 0 em
milhares de linhas.
{% enddocs %}

{% docs deputado_id %}
Identificador do deputado na Câmara (`ideCadastro`). É o mesmo usado nas URLs do site da Câmara.
{% enddocs %}

{% docs deputado_cpf_hash %}
Hash SHA-256 (16 primeiros caracteres) do CPF do deputado. Serve só para cruzar Câmara e TSE,
que publicam o CPF. O número em si não é gravado.
{% enddocs %}

{% docs nome_parlamentar %}
Nome parlamentar como publicado pela Câmara.
{% enddocs %}

{% docs uf %}
Sigla da UF. Na CEAP, é a UF pela qual o deputado foi eleito; nulo para lideranças partidárias.
{% enddocs %}

{% docs partido %}
Sigla do partido do deputado na data da despesa.
{% enddocs %}

{% docs categoria %}
Subcota da CEAP (ex.: divulgação, combustível, passagem aérea), com o nome oficial em caixa alta.
{% enddocs %}

{% docs categoria_id %}
Código numérico da subcota na Câmara (`numSubCota`).
{% enddocs %}

{% docs fornecedor_documento %}
CNPJ do fornecedor com 14 dígitos. Para pessoa física, `PF-` seguido de um hash do CPF, que
agrupa as despesas do mesmo fornecedor sem exibir o número.
{% enddocs %}

{% docs fornecedor_nome %}
Nome do fornecedor em caixa alta, como informado na nota.
{% enddocs %}

{% docs fornecedor_tipo %}
`PJ` para CNPJ, `PF` para pessoa física e `Outro` para documento ausente ou fora do padrão.
{% enddocs %}

{% docs tipo_documento %}
Tipo do comprovante: nota fiscal, nota fiscal eletrônica, recibo, despesa no exterior ou outro.
{% enddocs %}

{% docs data_emissao %}
Data de emissão da nota. Pode faltar ou estar longe da competência; nesses casos
`data_inconsistente` é verdadeiro.
{% enddocs %}

{% docs competencia %}
Primeiro dia do mês de competência da despesa. É o eixo de tempo usado em todo o projeto.
{% enddocs %}

{% docs ano %}
Ano de competência.
{% enddocs %}

{% docs mes %}
Mês de competência (1 a 12).
{% enddocs %}

{% docs valor_documento %}
Valor bruto do comprovante, em reais.
{% enddocs %}

{% docs valor_glosa %}
Parte do valor que a Câmara não reembolsou (glosa), em reais.
{% enddocs %}

{% docs valor_liquido %}
Valor efetivamente reembolsado (documento menos glosa), em reais. Negativo em estornos, como
compensação de passagens.
{% enddocs %}

{% docs url_documento %}
Link para o PDF do comprovante no site da Câmara, quando disponível.
{% enddocs %}

{% docs n_despesas %}
Quantidade de despesas (linhas) agregadas.
{% enddocs %}

{% docs n_deputados %}
Quantidade de deputados distintos.
{% enddocs %}

{% docs valor_total %}
Soma de `valor_liquido`, em reais.
{% enddocs %}

{% docs municipio_chave %}
Chave do município: UF mais nome sem acento, espaço ou pontuação (ex.: `SC-CRICIUMA`).
Municípios renomeados entre 2018 e 2022 usam a chave do nome atual.
{% enddocs %}

{% docs municipio_nome %}
Nome do município como publicado pelo TSE, em caixa alta e com acentos.
{% enddocs %}

{% docs ano_eleicao %}
Ano da eleição: 2018 (mandato 2019-2023) ou 2022 (mandato 2023-2027).
{% enddocs %}

{% docs votos %}
Votos nominais válidos do candidato no município, somando todas as zonas.
{% enddocs %}

{% docs votos_total %}
Total de votos nominais válidos para deputado federal no município, de todos os candidatos.
{% enddocs %}

{% docs nome_urna %}
Nome de urna do candidato.
{% enddocs %}

{% docs partido_eleicao %}
Partido pelo qual o candidato disputou a eleição.
{% enddocs %}

{% docs situacao_eleicao %}
Resultado do candidato no TSE (ex.: eleito por QP, eleito por média, suplente).
{% enddocs %}
