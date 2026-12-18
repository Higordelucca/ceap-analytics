import plotly.graph_objects as go
import streamlit as st
from lib import AZUL, brl_curto, load, numero, rodape, titulo_categoria

st.title("Fornecedores")
st.markdown(
    "Quem recebe o dinheiro da cota. Fornecedores pessoa física aparecem com um código "
    "(`PF-...`) no lugar do CPF."
)

fornecedores = load("fornecedores")
dep_forn = load("deputado_fornecedor")
deputados = load("deputados")

categorias = sorted(fornecedores["categoria_principal"].dropna().unique(), key=titulo_categoria)
c1, c2 = st.columns([2, 1])
cats = c1.multiselect(
    "Categoria principal", categorias, format_func=titulo_categoria, placeholder="Todas"
)
so_exclusivos = c2.toggle(
    "Só fornecedores de um único deputado",
    help="Empresas que receberam a cota de apenas um deputado em todo o período.",
)

f = fornecedores
if cats:
    f = f[f["categoria_principal"].isin(cats)]
if so_exclusivos:
    f = f[f["n_deputados"] == 1]
f = f.sort_values("valor_total", ascending=False)

k1, k2, k3 = st.columns(3)
k1.metric("Fornecedores", numero(len(f)))
k2.metric("Total recebido", brl_curto(f["valor_total"].sum()))
top10 = f["valor_total"].head(10).sum() / f["valor_total"].sum() if len(f) else 0
k3.metric("Parte dos 10 maiores", f"{top10:.0%}")

top = f.head(15)[::-1]
fig = go.Figure(
    go.Bar(
        x=top["valor_total"],
        y=top["fornecedor_nome"].str.slice(0, 42),
        orientation="h",
        marker_color=AZUL,
        text=[brl_curto(v) for v in top["valor_total"]],
        textposition="outside",
        cliponaxis=False,
        customdata=top[["n_deputados", "n_despesas"]],
        hovertemplate=(
            "<b>%{y}</b><br>R$ %{x:,.0f}<br>%{customdata[0]} deputados · "
            "%{customdata[1]} notas<extra></extra>"
        ),
    )
)
fig.update_layout(title="15 maiores fornecedores", height=520, xaxis_visible=False, separators=",.")
st.plotly_chart(fig, width="stretch")

st.subheader("Ranking")
ranking = f.head(500).assign(categoria_principal=f["categoria_principal"].map(titulo_categoria))
colunas = [
    "fornecedor_nome",
    "fornecedor_documento",
    "fornecedor_tipo",
    "categoria_principal",
    "n_deputados",
    "n_despesas",
    "valor_total",
]
st.dataframe(
    ranking[colunas],
    hide_index=True,
    width="stretch",
    column_config={
        "fornecedor_nome": "Fornecedor",
        "fornecedor_documento": "CNPJ / código",
        "fornecedor_tipo": "Tipo",
        "categoria_principal": "Categoria principal",
        "n_deputados": st.column_config.NumberColumn("Deputados", format="localized"),
        "n_despesas": st.column_config.NumberColumn("Notas", format="localized"),
        "valor_total": st.column_config.NumberColumn("Total (R$)", format="localized"),
    },
)

st.subheader("Quem pagou este fornecedor")
opcoes = f.head(500)
if opcoes.empty:
    st.stop()
doc = st.selectbox(
    "Fornecedor",
    opcoes["fornecedor_documento"],
    format_func=opcoes.set_index("fornecedor_documento")["fornecedor_nome"].get,
)
pagantes = (
    dep_forn[dep_forn["fornecedor_documento"] == doc]
    .merge(deputados[["deputado_id", "nome_parlamentar", "partido", "uf"]], on="deputado_id")
    .sort_values("valor_total", ascending=False)
)
st.dataframe(
    pagantes[["nome_parlamentar", "partido", "uf", "n_despesas", "valor_total"]],
    hide_index=True,
    width="stretch",
    column_config={
        "nome_parlamentar": "Deputado",
        "partido": "Partido",
        "uf": "UF",
        "n_despesas": st.column_config.NumberColumn("Notas", format="localized"),
        "valor_total": st.column_config.NumberColumn("Total (R$)", format="localized"),
    },
)

rodape()
