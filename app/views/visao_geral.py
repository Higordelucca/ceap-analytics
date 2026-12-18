import plotly.graph_objects as go
import streamlit as st
from lib import (
    AZUL,
    agrupar_outras,
    brl,
    brl_curto,
    cores_por_categoria,
    load,
    numero,
    periodo,
    rodape,
    titulo_categoria,
    top_categorias,
)

st.title("Cota Parlamentar em dados")
st.markdown(
    "Quanto, com quê e com quem os deputados federais gastam a "
    "**Cota para o Exercício da Atividade Parlamentar (CEAP)**, "
    "de {} a {}.".format(*periodo())
)

mensal = load("gastos_mensais")
dep_mes = load("deputado_categoria_mensal")
deputados = load("deputados")

# Filtros numa linha, acima dos gráficos.
anos = sorted(mensal["ano"].unique())
c1, c2, c3 = st.columns([2, 1, 1])
ano_ini, ano_fim = c1.select_slider("Período", options=anos, value=(anos[0], anos[-1]))
ufs = c2.multiselect("UF", sorted(mensal["uf"].dropna().unique()), placeholder="Todas")
partidos = c3.multiselect(
    "Partido (na data da despesa)", sorted(mensal["partido"].dropna().unique()), placeholder="Todos"
)

f = mensal[mensal["ano"].between(ano_ini, ano_fim)]
if ufs:
    f = f[f["uf"].isin(ufs)]
if partidos:
    f = f[f["partido"].isin(partidos)]

if f.empty:
    st.info("Nenhuma despesa com esses filtros.")
    st.stop()

# Gasto por deputado-mês, para médias justas (deputados ficam períodos diferentes no cargo).
d = dep_mes[dep_mes["competencia"].dt.year.between(ano_ini, ano_fim)].merge(
    deputados[["deputado_id", "uf", "partido"]], on="deputado_id"
)
if ufs:
    d = d[d["uf"].isin(ufs)]
if partidos:
    d = d[d["partido"].isin(partidos)]
por_dep_mes = d.groupby(["deputado_id", "competencia"], as_index=False)["valor_total"].sum()

total = f["valor_total"].sum()
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total reembolsado", brl_curto(total))
k2.metric("Despesas", numero(f["n_despesas"].sum()))
k3.metric("Deputados", numero(por_dep_mes["deputado_id"].nunique()))
k4.metric("Média por deputado por mês", brl(por_dep_mes["valor_total"].mean()))

# --- Série mensal empilhada por categoria ----------------------------------------------------
por_cat = f.groupby("categoria")["valor_total"].sum().sort_values(ascending=False)
top = top_categorias()
cores = cores_por_categoria(top)
f = f.assign(cat=agrupar_outras(f["categoria"], top))
serie = f.groupby(["competencia", "cat"], as_index=False)["valor_total"].sum()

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
    height=420,
    yaxis_tickprefix="R$ ",
    yaxis_tickformat="~s",
    hovermode="x",
    separators=",.",
)
st.plotly_chart(fig, width="stretch")

participacao = por_cat.iloc[0] / total
st.markdown(
    f"**{titulo_categoria(por_cat.index[0])}** é a maior categoria: "
    f"{participacao:.0%} de tudo o que foi reembolsado no período. "
    "Em anos de eleição (2022 e 2026), a divulgação some entre junho e setembro. "
    "Janeiro (recesso) é o mês mais baixo, e 2020 foi o ano completo mais barato, com "
    "sessões remotas na pandemia. Os meses mais recentes ainda vão subir: as notas entram "
    "no sistema da Câmara com algumas semanas de atraso."
)

# --- Categorias e UFs ------------------------------------------------------------------------
c1, c2 = st.columns(2)

cat_df = por_cat.rename(index=titulo_categoria).iloc[:12][::-1]
fig = go.Figure(
    go.Bar(
        x=cat_df.values,
        y=cat_df.index,
        orientation="h",
        marker_color=AZUL,
        text=[brl_curto(v) for v in cat_df.values],
        textposition="outside",
        cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>R$ %{x:,.0f}<extra></extra>",
    )
)
fig.update_layout(title="Total por categoria", height=460, xaxis_visible=False, separators=",.")
c1.plotly_chart(fig, width="stretch")

uf_media = (
    por_dep_mes.merge(deputados[["deputado_id", "uf"]], on="deputado_id")
    .groupby("uf")["valor_total"]
    .mean()
    .sort_values()
)
media_geral = por_dep_mes["valor_total"].mean()
fig = go.Figure(
    go.Bar(
        x=uf_media.values,
        y=uf_media.index,
        orientation="h",
        marker_color=AZUL,
        hovertemplate="<b>%{y}</b><br>R$ %{x:,.0f} por deputado por mês<extra></extra>",
    )
)
fig.add_vline(
    x=media_geral,
    line=dict(color="#666666", width=1, dash="dot"),
    annotation_text=f"média {brl_curto(media_geral)}",
    annotation_position="top",
)
fig.update_layout(
    title="Média mensal por deputado, por UF",
    height=max(460, 18 * len(uf_media)),
    xaxis_tickprefix="R$ ",
    xaxis_tickformat="~s",
    separators=",.",
)
c2.plotly_chart(fig, width="stretch")
c2.caption(
    "A cota tem teto diferente por estado: quem vem de longe de Brasília recebe mais para "
    "passagens. Por isso estados como AC, AP e RR aparecem no topo."
)

rodape()
