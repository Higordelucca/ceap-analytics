# Cota Parlamentar em dados

Pipeline de dados, análise e detecção de despesas atípicas na **Cota para o Exercício da
Atividade Parlamentar (CEAP)** da Câmara dos Deputados, de 2019 a 2025.

**1,55 milhão de despesas · 1.145 deputados · R$ 1,54 bilhão reembolsado**

**[Abrir o app](https://cotaparlamentar.streamlit.app/)**

[![CI](https://github.com/Higordelucca/ceap-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/Higordelucca/ceap-analytics/actions/workflows/ci.yml)

![Página Município do app, com Criciúma selecionada](docs/municipio.jpg)

## Principais achados

- **Divulgação é um terço de tudo.** R$ 515 milhões (33%) foram para divulgação da atividade
  parlamentar: impulsionamento em redes sociais, gráficas e agências. É mais que passagens
  aéreas e combustível somados.
- **A divulgação some no período eleitoral.** Em 2022 ela cai de R$ 6 milhões por mês para
  cerca de R$ 0,1 milhão entre junho e setembro e volta em outubro, depois da eleição.
- **Fornecedores de um deputado só levam R$ 530 milhões.** São 37,6 mil empresas e pessoas que
  receberam a cota de um único deputado em sete anos. Isso é comum em escritório e divulgação
  local, mas é também onde se concentram as despesas mais atípicas.
- **Mudança no sistema de passagens.** O gasto em passagens via RPA caiu de R$ 55 milhões
  (2019) para menos de R$ 1 milhão (2025), enquanto o SIGEPA, sistema próprio da Câmara,
  assumiu.
- **Distância de Brasília pesa.** Deputados do Acre, Amapá e Roraima gastam em média mais de
  R$ 42 mil por mês, contra R$ 35 mil da média geral. O teto da cota é maior para esses estados.
- **2020 foi o ano mais barato** (R$ 173 milhões), com sessões remotas na pandemia.

> **Atípico não é irregular.** O modelo aponta despesas que fogem do padrão para alguém ler a
> nota fiscal. Muitas têm explicação legítima.

## O app

| Página | O que mostra |
|---|---|
| Visão geral | gasto mensal por categoria, ranking de categorias e média por UF, com filtros |
| Deputados | perfil de cada deputado: série mensal, maiores fornecedores e despesas atípicas |
| Fornecedores | quem mais recebe, fornecedores de um único deputado e quem pagou cada um |
| Município | quem a cidade ajudou a eleger em 2018 e 2022 e quanto esses deputados gastaram |
| Despesas atípicas | as 5.000 despesas que mais fogem do padrão, com o motivo e o link da nota |
| Metodologia | fontes, pipeline, privacidade e limites do modelo |

## Arquitetura

```
Câmara (ZIP anual)                      TSE (votação por município, 2018 e 2022)
   │  ceap ingest                          │  ceap tse
   ▼                                       ▼
data/raw/*.parquet                      ref/*.parquet  (versionado, ~1 MB)
   │                                       │
   └───────────────┬───────────────────────┘
                   │  dbt build   DuckDB: staging → intermediate → marts, 31 testes
                   ▼
            data/ceap.duckdb
                   │  ceap anomalias   scikit-learn: Isolation Forest + regras explicáveis
                   ▼
              ml.anomalias
                   │  ceap export      tabelas agregadas, ~12 MB
                   ▼
            app/data/*.parquet  ──►  Streamlit (6 páginas)
```

| Camada | Ferramenta | O que garante |
|---|---|---|
| Ingestão | Polars, requests | download idempotente, tipos corretos, dados pessoais removidos |
| Contrato | pandera | schema estrito, UF válida, mês e ano no intervalo |
| Transformação | dbt-duckdb | chaves únicas, integridade referencial, total preservado entre camadas |
| Eleições | TSE, DuckDB | votos por município ligados ao deputado pelo hash do CPF |
| Modelo | scikit-learn | score determinístico (seed fixa) com motivos em português |
| App | Streamlit, Plotly | lê só agregados leves, roda no plano gratuito |
| CI | GitHub Actions | lint, testes e pipeline de ponta a ponta a cada push |
| Atualização | GitHub Actions | pipeline completo toda segunda-feira, com commit dos dados do app |

## Como rodar

Pré-requisito: [uv](https://docs.astral.sh/uv/).

```bash
make install      # dependências
make all          # ingestão, dbt, anomalias e exportação (~2 min, baixa ~50 MB)
make app          # abre o app em http://localhost:8501
```

Outros comandos:

```bash
make test                 # testes unitários
make lint                 # ruff
make ingest ANOS=2024     # só um ano
make tse                  # refaz os votos por município (baixa ~1 GB do TSE)
```

Os votos por município ficam em `ref/` e vão para o Git, então `make all` não precisa baixar
os arquivos do TSE. Só é preciso rodar `make tse` de novo depois de uma eleição.

## Estrutura

```
src/ceap_analytics/   ingestão, schema, eleições, anomalias, exportação e CLI
dbt/                  modelos e testes de dados
ref/                  votos por município (TSE), tabelas pequenas versionadas
app/                  app Streamlit (views/ tem uma página por arquivo)
tests/                testes unitários (pytest)
.github/workflows/    CI e atualização semanal
```

## Modelo de anomalias

Cada despesa recebe atributos relativos à sua categoria, porque R$ 20 mil é normal para
divulgação e absurdo para táxi:

- distância robusta (mediana e MAD) do valor até o típico da categoria;
- razão entre o valor e o percentil 99 da categoria;
- fornecedor exclusivo de um único deputado;
- concentração do gasto do deputado no fornecedor;
- outra nota com mesmo valor, fornecedor e mês;
- emissão em fim de semana, só em categorias em que isso é incomum;
- valor redondo acima de R$ 1.000;
- data de emissão ausente ou distante da competência.

Um Isolation Forest (300 árvores) ordena as despesas. As regras traduzem o score em motivos
legíveis. Não existem rótulos de fraude confirmada, então a validação é qualitativa: ler as
notas do topo da lista.

## Privacidade

- O CPF dos deputados só é usado como hash, para cruzar Câmara e TSE. O número não é gravado.
- O nome de passageiros não entra no projeto.
- Fornecedores pessoa física aparecem como `PF-` seguido de um hash, sem o CPF.

## Fonte

- [Dados Abertos da Câmara dos Deputados](https://dadosabertos.camara.leg.br/): arquivos anuais
  da cota parlamentar.
- [Dados Abertos do TSE](https://dadosabertos.tse.jus.br/): candidatos e votação por município
  nas eleições de 2018 e 2022.

Todos os dados são públicos.
