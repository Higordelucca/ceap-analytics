import streamlit as st
from lib import AUTOR, REPO, brl_curto, direitos, meta, numero, periodo

st.title("Metodologia")
m = meta()
inicio, fim = periodo()
n_despesas = numero(m.get("n_despesas", 0))
n_deputados = numero(m.get("n_deputados", 0))
total = brl_curto(m.get("valor_total", 0))

st.markdown(
    f"""
### Fonte

Arquivos anuais da CEAP publicados em
[dadosabertos.camara.leg.br](https://dadosabertos.camara.leg.br/swagger/api.html#staticfile),
competências de **{inicio} a {fim}**, atualizadas toda semana:
{n_despesas} despesas de {n_deputados} deputados, somando {total}.
Gastos de lideranças partidárias ficam de fora das análises.

Votos por município vêm do [Repositório de Dados Eleitorais do TSE](https://dadosabertos.tse.jus.br/),
eleições de 2018 e 2022, cargo de deputado federal, votos nominais válidos.

### Pipeline

1. **Ingestão (Python + Polars):** baixa o ZIP de cada ano, converte tipos e valida o
   contrato dos dados com **pandera** antes de gravar Parquet.
2. **Transformação (dbt + DuckDB):** camadas `staging`, `intermediate` e `marts`, com testes
   de chave única, nulos, valores aceitos, integridade referencial e um teste que garante
   que nenhum real se perde entre as camadas.
3. **Modelo (scikit-learn):** score de anomalia, descrito abaixo.
4. **Eleições (TSE):** soma os votos de cada candidato por município e liga ao deputado da
   Câmara pelo hash do CPF, que as duas fontes publicam.
5. **Exportação:** tabelas agregadas e leves em Parquet, que este app lê.

### Privacidade

- O CPF dos deputados só é usado como hash, para cruzar Câmara e TSE. O número não é
  gravado.
- O nome de passageiros não entra no projeto.
- Fornecedores pessoa física aparecem com um código (`PF-` + hash), sem o CPF. O código é
  estável, então ainda dá para somar gastos do mesmo fornecedor.

### Como o score de anomalia funciona

Cada despesa recebe atributos **relativos à sua categoria**, porque R$ 20 mil é normal para
divulgação e absurdo para táxi:

| Atributo | O que mede |
|---|---|
| Valor relativo | distância robusta (mediana e MAD) do log do valor até o típico da categoria |
| Razão do percentil 99 | valor dividido pelo percentil 99 da categoria |
| Fornecedor exclusivo | fornecedor que recebeu de um único deputado em todo o período |
| Concentração | parte do gasto total do deputado que foi para esse fornecedor |
| Repetição | outra nota com o mesmo valor, fornecedor e mês |
| Fim de semana | nota emitida sábado ou domingo, em categorias em que isso é incomum |
| Valor redondo | valor acima de R$ 1.000 e múltiplo de R$ 100 |
| Data inconsistente | data de emissão ausente ou a mais de 12 meses da competência |

Um **Isolation Forest** (300 árvores) ordena as despesas pelo quanto são fáceis de isolar.
As regras acima traduzem o resultado em motivos legíveis.

### Limites

- **Atípico não é irregular.** O modelo não sabe se o serviço foi prestado. Ele só aponta o
  que foge do padrão para alguém ler a nota.
- Não há rótulos de fraude confirmada, então não existe métrica de acerto. A validação é
  qualitativa: ler as notas do topo da lista.
- Partido e UF da página *Deputados* são os da despesa mais recente.
- Municípios do TSE são ligados pelo nome sem acento e pela UF. Na página *Município*,
  "base eleitoral" é a cidade que deu 5% ou mais de todos os votos do deputado.
"""
)

st.markdown(
    f"""
### Licença e uso

- **Código:** © {AUTOR}, sob a [licença MIT]({REPO}/blob/main/LICENSE). Pode ser usado, copiado e
  modificado, desde que o aviso de copyright e a licença sejam mantidos.
- **Dados:** são dados abertos publicados pela Câmara dos Deputados e pelo TSE. Ao reutilizar,
  cite as fontes originais.
- **Independência:** projeto pessoal, sem vínculo com a Câmara dos Deputados, o TSE ou partidos.
- **Responsabilidade:** os números refletem o que os órgãos publicam. Despesa atípica não é
  acusação de irregularidade; confira sempre a nota fiscal original.
"""
)

direitos()
