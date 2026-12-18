import plotly.graph_objects as go
import streamlit as st
from lib import AZUL, OUTROS, brl, brl_curto, load, numero, periodo, rodape

st.title("Município")
st.markdown(
    "Quem cada cidade ajudou a eleger para a Câmara e quanto esses deputados gastaram da cota. "
    "Votos do TSE nas eleições de 2018 (mandato 2019-2023) e 2022 (mandato 2023-2027)."
)

inicio, fim = periodo()
municipios = load("municipios")
votos = load("votos_municipio")
deputados = load("deputados")
anomalias = load("anomalias")


def nome_bonito(nome: str) -> str:
    minusculas = {"De", "Da", "Do", "Das", "Dos", "E", "D'"}
    palavras = nome.title().split()
    return " ".join(p.lower() if p in minusculas and i else p for i, p in enumerate(palavras))


municipios = municipios.assign(nome=municipios["municipio_nome"].map(nome_bonito))
ufs = sorted(municipios["uf"].unique())

c1, c2, c3 = st.columns([1, 3, 1])
uf = c1.selectbox("UF", ufs, index=ufs.index("SC") if "SC" in ufs else 0)
da_uf = municipios[municipios["uf"] == uf].sort_values("nome")
chaves = list(da_uf["municipio_chave"])
padrao = chaves.index("SC-CRICIUMA") if "SC-CRICIUMA" in chaves else 0
chave = c2.selectbox(
    "Município",
    chaves,
    index=padrao,
    format_func=dict(zip(da_uf["municipio_chave"], da_uf["nome"], strict=True)).get,
)
ano = c3.radio("Eleição", [2022, 2018], horizontal=True)
nome_mun = da_uf.set_index("municipio_chave").loc[chave, "nome"]

v = votos[(votos["municipio_chave"] == chave) & (votos["ano_eleicao"] == ano)]
if v.empty:
    st.info(f"Nenhum deputado que usou a cota recebeu votos em {nome_mun} em {ano}.")
    st.stop()

n_atipicas = anomalias.groupby("deputado_id").size().rename("n_atipicas")
v = (
    v.merge(
        deputados[["deputado_id", "nome_parlamentar", "uf", "valor_total", "valor_medio_mensal"]],
        on="deputado_id",
    )
    .merge(n_atipicas, on="deputado_id", how="left")
    .fillna({"n_atipicas": 0})
    .sort_values("votos", ascending=False)
)

total_mun = v["votos_total_municipio"].iloc[0]
base = v[v["participacao_no_candidato"] >= 0.05]
k1, k2, k3, k4 = st.columns(4)
k1.metric(f"Votos para deputado federal em {ano}", numero(total_mun))
k2.metric(
    "Foram para quem exerceu mandato",
    f"{v['votos'].sum() / total_mun:.0%}",
    help="Inclui suplentes que assumiram a vaga em algum momento.",
)
k3.metric("Deputados com votos aqui", numero(len(v)))
k4.metric(
    "Têm a cidade como base",
    numero(len(base)),
    help="Deputados que tiveram 5% ou mais de todos os seus votos neste município.",
)

# --- Mais votados -----------------------------------------------------------------------------
top = v.head(12)[::-1]
cores = [AZUL if p >= 0.05 else OUTROS for p in top["participacao_no_candidato"]]
fig = go.Figure(
    go.Bar(
        x=top["votos"],
        y=top["nome_urna"].map(nome_bonito) + " (" + top["partido_eleicao"] + ")",
        orientation="h",
        marker_color=cores,
        text=[f"{p:.1%}" for p in top["participacao_no_municipio"]],
        textposition="outside",
        cliponaxis=False,
        customdata=top[["participacao_no_candidato"]],
        hovertemplate=(
            "<b>%{y}</b><br>%{x:,} votos aqui<br>"
            "%{customdata[0]:.1%} de todos os votos do deputado<extra></extra>"
        ),
    )
)
fig.update_layout(
    title=f"Deputados mais votados em {nome_mun} ({ano})",
    height=460,
    xaxis_visible=False,
    separators=",.",
)
st.plotly_chart(fig, width="stretch")
st.caption(
    "Rótulo: parte dos votos da cidade. Em azul, deputados que têm a cidade como base "
    "(5% ou mais de todos os seus votos vieram daqui); em cinza, os demais."
)

if not base.empty:
    gasto_base = base["valor_total"].sum()
    st.markdown(
        f"Os **{len(base)} deputados** com base em {nome_mun} gastaram juntos "
        f"**{brl_curto(gasto_base)}** da cota entre {inicio} e {fim}, em média "
        f"**{brl(base['valor_medio_mensal'].mean())} por mês** cada."
    )

# --- Tabela -----------------------------------------------------------------------------------
st.subheader("Todos os deputados votados aqui")
tabela = v.assign(nome_urna=v["nome_urna"].map(nome_bonito))[
    [
        "nome_urna",
        "partido_eleicao",
        "situacao_eleicao",
        "votos",
        "participacao_no_municipio",
        "participacao_no_candidato",
        "valor_total",
        "valor_medio_mensal",
        "n_atipicas",
    ]
]
st.dataframe(
    tabela,
    hide_index=True,
    width="stretch",
    column_config={
        "nome_urna": "Deputado",
        "partido_eleicao": "Partido na eleição",
        "situacao_eleicao": "Resultado",
        "votos": st.column_config.NumberColumn("Votos aqui", format="localized"),
        "participacao_no_municipio": st.column_config.NumberColumn(
            "% da cidade", format="percent", help="Parte dos votos da cidade para deputado federal."
        ),
        "participacao_no_candidato": st.column_config.NumberColumn(
            "% do deputado", format="percent", help="Parte de todos os votos do deputado."
        ),
        "valor_total": st.column_config.NumberColumn(
            f"Cota {inicio}-{fim} (R$)", format="localized"
        ),
        "valor_medio_mensal": st.column_config.NumberColumn(
            "Média mensal (R$)", format="localized"
        ),
        "n_atipicas": st.column_config.NumberColumn(
            "Despesas atípicas",
            format="localized",
            help="Quantas despesas do deputado estão entre as 5.000 mais atípicas.",
        ),
    },
)
st.caption(
    f"O gasto da cota é de todo o período {inicio}-{fim}, não só do mandato da eleição escolhida. "
    "Atípico não é irregular: veja a página Despesas atípicas."
)

rodape()
