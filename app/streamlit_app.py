"""Ponto de entrada do app: ``uv run streamlit run app/streamlit_app.py``."""

import streamlit as st

st.set_page_config(
    page_title="Cota Parlamentar em dados",
    page_icon=":material/account_balance:",
    layout="wide",
)

st.markdown(
    """
    <style>
      .block-container { padding-top: 2rem; max-width: 1280px; }
      [data-testid="stMetricValue"] { font-size: 1.7rem; }
      [data-testid="stMetric"] {
        background: #f5f6f8; border-radius: 10px; padding: 14px 16px;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

paginas = [
    st.Page("views/visao_geral.py", title="Visão geral", icon=":material/insights:", default=True),
    st.Page("views/deputados.py", title="Deputados", icon=":material/person:"),
    st.Page("views/fornecedores.py", title="Fornecedores", icon=":material/storefront:"),
    st.Page("views/municipio.py", title="Município", icon=":material/location_city:"),
    st.Page("views/anomalias.py", title="Despesas atípicas", icon=":material/troubleshoot:"),
    st.Page("views/sobre.py", title="Metodologia", icon=":material/menu_book:"),
]

st.navigation(paginas).run()
