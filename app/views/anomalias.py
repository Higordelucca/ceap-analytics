import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from lib import AVISO_ANOMALIA, AZUL, brl_curto, load, numero, rodape, titulo_categoria

st.title("Despesas atípicas")
st.markdown(
    "As 5.000 despesas que mais fogem do padrão, segundo um modelo **Isolation Forest** "
    "combinado com regras explicáveis. Detalhes na página *Metodologia*."
)
st.warning(AVISO_ANOMALIA, icon=":material/warning:")

anom = load("anomalias")
anom = anom.assign(categoria_curta=anom["categoria"].map(titulo_categoria))

c1, c2, c3 = st.columns([2, 2, 1])
cats = c1.multiselect("Categoria", sorted(anom["categoria_curta"].unique()), placeholder="Todas")
# Rótulo do filtro: regex que acha o motivo no texto gerado por ceap_analytics.anomalies.explain.
MOTIVOS = {
    "Valor muito alto para a categoria": r"percentil 99|acima do típico",
    "Fornecedor de um único deputado": r"único deputado",
    "Fornecedor concentra o gasto": r"Fornecedor concentra",
    "Possível duplicidade": r"Mesmo valor",
    "Emitida em fim de semana": r"fim de semana",
    "Valor redondo": r"Valor redondo",
    "Data inconsistente": r"Data de emissão",
}
motivo = c2.selectbox("Motivo", ["Todos", *MOTIVOS])
min_motivos = c3.number_input("Mínimo de motivos", 0, 5, 2)

f = anom[anom["n_motivos"] >= min_motivos]
if cats:
    f = f[f["categoria_curta"].isin(cats)]
if motivo != "Todos":
    f = f[f["motivos"].str.contains(MOTIVOS[motivo], regex=True)]

k1, k2, k3 = st.columns(3)
k1.metric("Despesas na lista", numero(len(f)))
k2.metric("Valor somado", brl_curto(f["valor_liquido"].sum()))
k3.metric("Deputados envolvidos", numero(f["deputado_id"].nunique()))

# Frequência de cada motivo, sem os números que variam.
contagem = pd.Series(
    {nome: int(f["motivos"].str.contains(rx, regex=True).sum()) for nome, rx in MOTIVOS.items()}
)
contagem = contagem[contagem > 0].sort_values()
if not contagem.empty:
    fig = go.Figure(
        go.Bar(
            x=contagem.values,
            y=contagem.index,
            orientation="h",
            marker_color=AZUL,
            text=contagem.values,
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>%{x} despesas<extra></extra>",
        )
    )
    fig.update_layout(title="Motivos mais frequentes", height=320, xaxis_visible=False)
    st.plotly_chart(fig, width="stretch")

st.dataframe(
    f[
        [
            "rank",
            "nome_parlamentar",
            "partido",
            "uf",
            "competencia",
            "categoria_curta",
            "fornecedor_nome",
            "valor_liquido",
            "motivos",
            "url_documento",
        ]
    ],
    hide_index=True,
    width="stretch",
    height=560,
    column_config={
        "rank": st.column_config.NumberColumn("Posição", format="localized"),
        "nome_parlamentar": "Deputado",
        "partido": "Partido",
        "uf": "UF",
        "competencia": st.column_config.DateColumn("Mês", format="MM/YYYY"),
        "categoria_curta": "Categoria",
        "fornecedor_nome": "Fornecedor",
        "valor_liquido": st.column_config.NumberColumn("Valor (R$)", format="localized"),
        "motivos": st.column_config.TextColumn("Por que chamou atenção", width="large"),
        "url_documento": st.column_config.LinkColumn("Nota", display_text="abrir"),
    },
)

rodape()
