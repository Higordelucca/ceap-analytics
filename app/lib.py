"""Funções compartilhadas pelas páginas do app: dados, formatação e tema dos gráficos."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

DATA_DIR = Path(__file__).parent / "data"

# Paleta categórica em ordem fixa (validada para daltonismo nos pares adjacentes).
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2"]
OUTROS = "#b5b5b5"
AZUL = SERIES[0]
TEXTO = "#191919"
TEXTO_SEC = "#666666"
GRADE = "#ececec"

AVISO_ANOMALIA = (
    "**Atípico não é irregular.** O score indica despesas que fogem do padrão da categoria. "
    "Muitas têm explicação legítima (contrato anual pago de uma vez, gráfica de campanha "
    "informativa, aluguel de escritório). Use a lista para decidir quais notas ler, "
    "nunca como conclusão."
)

pio.templates["ceap"] = go.layout.Template(
    layout=dict(
        font=dict(family="Inter, -apple-system, Segoe UI, sans-serif", size=13, color=TEXTO),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        colorway=SERIES,
        margin=dict(l=8, r=8, t=36, b=8),
        xaxis=dict(showgrid=False, linecolor=GRADE, tickcolor=GRADE, title=None),
        yaxis=dict(gridcolor=GRADE, zeroline=False, title=None),
        hoverlabel=dict(bgcolor="white", bordercolor=GRADE, font=dict(color=TEXTO)),
        legend=dict(orientation="h", yanchor="top", y=-0.1, x=0, title=None, traceorder="normal"),
        barcornerradius=4,
        bargap=0.25,
        title=dict(font=dict(size=15), x=0, xanchor="left"),
    )
)
pio.templates.default = "plotly_white+ceap"


def load(name: str) -> pd.DataFrame:
    path = DATA_DIR / f"{name}.parquet"
    if not path.exists():
        st.error(
            f"Arquivo `{path.name}` não encontrado. Rode `make all` para gerar os dados do app."
        )
        st.stop()
    # A data de modificação entra na chave do cache: quando a atualização semanal troca o
    # arquivo, o app lê a versão nova sem precisar reiniciar.
    return _ler(path, path.stat().st_mtime)


@st.cache_data
def _ler(path: Path, mtime: float) -> pd.DataFrame:  # noqa: ARG001 (só entra na chave do cache)
    df = pd.read_parquet(path)
    valores = [c for c in df.columns if c.startswith("valor")]
    df[valores] = df[valores].round(2)
    for col in ("competencia", "primeira_competencia", "ultima_competencia", "data_emissao"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col])
    return df


def meta() -> dict:
    path = DATA_DIR / "meta.json"
    return json.loads(path.read_text()) if path.exists() else {}


def periodo() -> tuple[int, int]:
    """Primeiro e último ano com despesas nos dados do app."""
    m = meta()
    if not m:
        return 2019, 2019
    return int(m["competencia_inicio"][:4]), int(m["competencia_fim"][:4])


def brl(valor: float, casas: int = 0) -> str:
    """Formata em reais no padrão brasileiro: R$ 1.234.567."""
    s = f"{valor:,.{casas}f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


def brl_curto(valor: float) -> str:
    """R$ 1,5 bi / R$ 12,3 mi / R$ 950 mil."""
    for limite, sufixo in ((1e9, "bi"), (1e6, "mi"), (1e3, "mil")):
        if abs(valor) >= limite:
            return f"R$ {valor / limite:,.1f} {sufixo}".replace(".", ",")
    return brl(valor)


def numero(n: float) -> str:
    return f"{n:,.0f}".replace(",", ".")


def titulo_categoria(cat: str) -> str:
    """Encurta os nomes oficiais, que são longos e em caixa alta."""
    curtos = {
        "MANUTENÇÃO DE ESCRITÓRIO DE APOIO À ATIVIDADE PARLAMENTAR": "Escritório de apoio",
        "DIVULGAÇÃO DA ATIVIDADE PARLAMENTAR": "Divulgação",
        "LOCAÇÃO OU FRETAMENTO DE VEÍCULOS AUTOMOTORES": "Locação de veículos",
        "COMBUSTÍVEIS E LUBRIFICANTES": "Combustível",
        "PASSAGEM AÉREA - SIGEPA": "Passagem aérea (SIGEPA)",
        "PASSAGEM AÉREA - RPA": "Passagem aérea (RPA)",
        "PASSAGEM AÉREA - REEMBOLSO": "Passagem aérea (reembolso)",
        "HOSPEDAGEM ,EXCETO DO PARLAMENTAR NO DISTRITO FEDERAL": "Hospedagem",
        "SERVIÇO DE TÁXI, PEDÁGIO E ESTACIONAMENTO": "Táxi, pedágio e estacionamento",
        "FORNECIMENTO DE ALIMENTAÇÃO DO PARLAMENTAR": "Alimentação",
        "CONSULTORIAS, PESQUISAS E TRABALHOS TÉCNICOS": "Consultorias e pesquisas",
        "SERVIÇO DE SEGURANÇA PRESTADO POR EMPRESA ESPECIALIZADA": "Segurança",
        "LOCAÇÃO OU FRETAMENTO DE AERONAVES": "Fretamento de aeronaves",
        "LOCAÇÃO OU FRETAMENTO DE EMBARCAÇÕES": "Fretamento de embarcações",
        "PASSAGENS TERRESTRES, MARÍTIMAS OU FLUVIAIS": "Passagens terrestres e fluviais",
        "COMPLEMENTAÇÃO DO AUXÍLIO-MORADIA": "Auxílio-moradia",
        "PARTICIPAÇÃO EM CURSO, PALESTRA OU EVENTO SIMILAR": "Cursos e eventos",
        "AQUISIÇÃO DE TOKENS E CERTIFICADOS DIGITAIS": "Certificados digitais",
    }
    return curtos.get(cat, cat.capitalize())


def cores_por_categoria(categorias_ordenadas: list[str], max_series: int = 6) -> dict[str, str]:
    """Cor fixa para as N maiores categorias; o resto vira 'Outras' em cinza."""
    cores = {c: SERIES[i] for i, c in enumerate(categorias_ordenadas[:max_series])}
    cores["Outras"] = OUTROS
    return cores


def top_categorias(n: int = 6) -> list[str]:
    """As N maiores categorias do período todo. Cor fixa por categoria em todas as páginas."""
    m = load("gastos_mensais")
    return list(m.groupby("categoria")["valor_total"].sum().nlargest(n).index)


def agrupar_outras(serie: pd.Series, manter: list[str]) -> pd.Series:
    return serie.where(serie.isin(manter), "Outras")


AUTOR = "Higor Vitali De Lucca"
REPO = "https://github.com/Higordelucca/ceap-analytics"


def rodape() -> None:
    m = meta()
    if m:
        st.caption(
            f"Fonte: Dados Abertos da Câmara dos Deputados (CEAP) e do TSE. "
            f"Competências {m['competencia_inicio'][:7]} a {m['competencia_fim'][:7]}. "
            f"Dados gerados em {m['gerado_em'][:10]}."
        )
    direitos()


def direitos() -> None:
    """Autoria, licença e aviso de independência, no fim de todas as páginas."""
    ano = date.today().year
    anos = "2026" if ano == 2026 else f"2026-{ano}"
    licenca = f"[licença MIT]({REPO}/blob/main/LICENSE)"
    st.divider()
    st.caption(
        f"© {anos} {AUTOR} · Código aberto sob a {licenca} · [Código-fonte]({REPO})  \n"
        "Projeto independente, sem vínculo com a Câmara dos Deputados nem com o TSE. "
        "Os dados são públicos e foram reorganizados sem alterar valores. "
        "Despesa atípica não significa irregularidade."
    )
