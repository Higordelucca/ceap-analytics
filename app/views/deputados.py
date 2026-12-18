import plotly.graph_objects as go
import streamlit as st
from lib import (
    AVISO_ANOMALIA,
    agrupar_outras,
    brl,
    brl_curto,
    cores_por_categoria,
    load,
    numero,
    rodape,
    titulo_categoria,
    top_categorias,
)

st.title("Deputados")

deputados = load("deputados").sort_values("valor_total", ascending=False)
dep_mes = load("deputado_categoria_mensal")
dep_forn = load("deputado_fornecedor")
anomalias = load("anomalias")

rotulos = {
    r.deputado_id: f"{r.nome_parlamentar} ({r.partido or 's/ partido'}-{r.uf})"
    for r in deputados.itertuples()
}
dep_id = st.selectbox(
    "Escolha um deputado",
    options=list(rotulos),
    format_func=rotulos.get,
    index=0,
    help="Lista ordenada pelo total gasto no período. Digite para buscar pelo nome.",
)
dep = deputados.set_index("deputado_id").loc[dep_id]

c_foto, c_info = st.columns([1, 6])
c_foto.image(dep["url_foto"], width=110)
with c_info:
    st.subheader(dep["nome_parlamentar"])
    st.markdown(
        f"{dep['partido'] or 'Sem partido'} · {dep['uf']} · [perfil na Câmara]({dep['url_perfil']})"
    )
    if dep["n_partidos"] > 1:
        st.caption(f"Usou a cota por {dep['n_partidos']} partidos diferentes no período.")

# Média de quem é do mesmo estado, porque o teto da cota muda por UF.
mesma_uf = deputados[deputados["uf"] == dep["uf"]]
media_uf = mesma_uf["valor_medio_mensal"].median()
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total no período", brl_curto(dep["valor_total"]))
k2.metric(
    "Média mensal",
    brl(dep["valor_medio_mensal"]),
    delta=f"{dep['valor_medio_mensal'] / media_uf - 1:+.0%} vs. mediana da UF",
    delta_color="off",
)
k3.metric("Meses com gasto", numero(dep["meses_com_gasto"]))
k4.metric("Despesas", numero(dep["n_despesas"]))

# --- Série mensal ----------------------------------------------------------------------------
d = dep_mes[dep_mes["deputado_id"] == dep_id]
por_cat = d.groupby("categoria")["valor_total"].sum().sort_values(ascending=False)
top = top_categorias()
cores = cores_por_categoria(top)
d = d.assign(cat=agrupar_outras(d["categoria"], top))
serie = d.groupby(["competencia", "cat"], as_index=False)["valor_total"].sum()

fig = go.Figure()
for cat in [*top, "Outras"]:
    s = serie[serie["cat"] == cat]
    if s.empty:
        continue
    nome = titulo_categoria(cat) if cat != "Outras" else "Outras"
    fig.add_bar(
        x=s["competencia"],
        y=s["valor_total"],
        name=nome,
        marker=dict(color=cores[cat], line=dict(color="white", width=1)),
        hovertemplate=f"<b>{nome}</b><br>%{{x|%b %Y}}<br>R$ %{{y:,.0f}}<extra></extra>",
    )
fig.update_layout(
    barmode="stack",
    title="Gasto mensal por categoria",
    height=380,
    yaxis_tickprefix="R$ ",
    yaxis_tickformat="~s",
    hovermode="x",
    separators=",.",
)
st.plotly_chart(fig, width="stretch")

# --- Fornecedores ----------------------------------------------------------------------------
st.subheader("Maiores fornecedores")
forn = dep_forn[dep_forn["deputado_id"] == dep_id].sort_values("valor_total", ascending=False)
forn = forn.assign(
    participacao=forn["valor_total"] / forn["valor_total"].sum(),
    categoria=forn["categoria"].map(titulo_categoria),
)
st.dataframe(
    forn.head(15)[["fornecedor_nome", "categoria", "n_despesas", "valor_total", "participacao"]],
    hide_index=True,
    width="stretch",
    column_config={
        "fornecedor_nome": "Fornecedor",
        "categoria": "Categoria",
        "n_despesas": st.column_config.NumberColumn("Notas", format="localized"),
        "valor_total": st.column_config.NumberColumn("Total (R$)", format="localized"),
        "participacao": st.column_config.ProgressColumn(
            "Parte do gasto", format="percent", min_value=0, max_value=1
        ),
    },
)

# --- Despesas atípicas -----------------------------------------------------------------------
atip = anomalias[anomalias["deputado_id"] == dep_id]
st.subheader(f"Despesas atípicas ({len(atip)})")
if atip.empty:
    st.caption("Nenhuma despesa deste deputado entre as 5.000 mais atípicas.")
else:
    st.info(AVISO_ANOMALIA, icon=":material/info:")
    st.dataframe(
        atip[
            [
                "rank",
                "competencia",
                "categoria",
                "fornecedor_nome",
                "valor_liquido",
                "motivos",
                "url_documento",
            ]
        ].assign(categoria=lambda x: x["categoria"].map(titulo_categoria)),
        hide_index=True,
        width="stretch",
        column_config={
            "rank": st.column_config.NumberColumn("Posição", format="localized"),
            "competencia": st.column_config.DateColumn("Mês", format="MM/YYYY"),
            "categoria": "Categoria",
            "fornecedor_nome": "Fornecedor",
            "valor_liquido": st.column_config.NumberColumn("Valor (R$)", format="localized"),
            "motivos": st.column_config.TextColumn("Por que chamou atenção", width="large"),
            "url_documento": st.column_config.LinkColumn("Nota", display_text="abrir"),
        },
    )

rodape()
