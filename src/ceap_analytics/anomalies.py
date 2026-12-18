"""Detecção de despesas atípicas.

Combina duas abordagens:

1. **Isolation Forest** sobre atributos relativos à categoria da despesa, que dá um score
   contínuo de quanto a despesa foge do padrão.
2. **Regras explicáveis**, que dizem em português por que a despesa chamou atenção.

Importante: atípico não significa irregular. O resultado serve para priorizar leitura
das notas fiscais, nunca como acusação.
"""

from __future__ import annotations

import logging
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from ceap_analytics import config

log = logging.getLogger(__name__)

FEATURES = [
    "log_valor",
    "z_categoria",
    "razao_p99_categoria",
    "fornecedor_exclusivo",
    "participacao_fornecedor_no_deputado",
    "emitida_fim_de_semana",
    "valor_redondo",
    "n_repeticoes",
    "data_inconsistente",
]

# Limites das regras explicáveis.
LIMITE_RAZAO_P99 = 1.0
LIMITE_Z = 4.0
LIMITE_PARTICIPACAO = 0.5
VALOR_MINIMO_REDONDO = 1_000.0

# Categorias em que gasto no fim de semana é esperado (viagem, combustível, alimentação).
CATEGORIAS_FIM_DE_SEMANA_NORMAL = (
    "COMBUSTÍVEIS",
    "PASSAGEM",
    "TÁXI",
    "HOSPEDAGEM",
    "ALIMENTAÇÃO",
    "LOCAÇÃO",
)


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Calcula os atributos do modelo. Espera despesas com valor_liquido > 0.

    Colunas necessárias: despesa_id, deputado_id, categoria, fornecedor_documento,
    competencia, valor_liquido, emitida_fim_de_semana, data_inconsistente.
    """
    out = df.copy()
    out["log_valor"] = np.log1p(out["valor_liquido"])

    grp = out.groupby("categoria")["log_valor"]
    mediana = grp.transform("median")
    mad = grp.transform(lambda s: (s - s.median()).abs().median())
    # 1.4826 * MAD aproxima o desvio padrão numa distribuição normal.
    out["z_categoria"] = (out["log_valor"] - mediana) / (1.4826 * mad.replace(0, np.nan))
    out["z_categoria"] = out["z_categoria"].fillna(0.0)

    p99 = out.groupby("categoria")["valor_liquido"].transform(lambda s: s.quantile(0.99))
    out["razao_p99_categoria"] = out["valor_liquido"] / p99.replace(0, np.nan)
    out["razao_p99_categoria"] = out["razao_p99_categoria"].fillna(0.0)

    forn = out["fornecedor_documento"].fillna("__sem_documento__")
    n_dep = out.groupby(forn)["deputado_id"].transform("nunique")
    out["fornecedor_exclusivo"] = ((n_dep == 1) & out["fornecedor_documento"].notna()).astype(int)

    total_dep = out.groupby("deputado_id")["valor_liquido"].transform("sum")
    total_dep_forn = out.groupby(["deputado_id", forn])["valor_liquido"].transform("sum")
    out["participacao_fornecedor_no_deputado"] = total_dep_forn / total_dep

    fds_normal = out["categoria"].str.contains("|".join(CATEGORIAS_FIM_DE_SEMANA_NORMAL))
    out["emitida_fim_de_semana"] = (out["emitida_fim_de_semana"].astype(bool) & ~fds_normal).astype(
        int
    )

    out["valor_redondo"] = (
        (out["valor_liquido"] >= VALOR_MINIMO_REDONDO) & (out["valor_liquido"] % 100 == 0)
    ).astype(int)

    chave = [out["deputado_id"], forn, out["competencia"], out["valor_liquido"].round(2)]
    out["n_repeticoes"] = out.groupby(chave)["despesa_id"].transform("count") - 1

    out["data_inconsistente"] = out["data_inconsistente"].astype(int)
    return out


def explain(row: pd.Series) -> list[str]:
    """Lista em português os motivos que tornam uma despesa atípica."""
    motivos: list[str] = []
    if row["razao_p99_categoria"] > LIMITE_RAZAO_P99:
        motivos.append(f"Valor {row['razao_p99_categoria']:.1f}x o percentil 99 da categoria")
    elif row["z_categoria"] > LIMITE_Z:
        motivos.append("Valor muito acima do típico da categoria")
    if row["fornecedor_exclusivo"]:
        motivos.append("Fornecedor recebeu cota de um único deputado")
    if row["participacao_fornecedor_no_deputado"] > LIMITE_PARTICIPACAO:
        motivos.append(
            f"Fornecedor concentra {row['participacao_fornecedor_no_deputado']:.0%} "
            "dos gastos do deputado"
        )
    if row["n_repeticoes"] > 0:
        motivos.append("Mesmo valor, fornecedor e mês em outra nota")
    if row["emitida_fim_de_semana"]:
        motivos.append("Emitida em fim de semana")
    if row["valor_redondo"]:
        motivos.append("Valor redondo")
    if row["data_inconsistente"]:
        motivos.append("Data de emissão ausente ou distante da competência")
    return motivos


def score(features: pd.DataFrame, random_state: int = 42) -> np.ndarray:
    """Score de 0 a 100: percentil da despesa no ranking de anomalia do Isolation Forest."""
    model = IsolationForest(
        n_estimators=300,
        max_samples=min(4096, len(features)),
        contamination="auto",
        random_state=random_state,
        n_jobs=-1,
    )
    X = features[FEATURES].to_numpy(dtype=float)
    model.fit(X)
    raw = -model.score_samples(X)  # maior = mais anômalo
    return pd.Series(raw).rank(pct=True).to_numpy() * 100


def detect(df: pd.DataFrame, random_state: int = 42) -> pd.DataFrame:
    """Pipeline completo: atributos, score e motivos, ordenado do mais atípico."""
    feats = build_features(df)
    feats["score"] = score(feats, random_state=random_state)
    feats["motivos"] = feats.apply(lambda r: "; ".join(explain(r)), axis=1)
    feats["n_motivos"] = feats["motivos"].map(lambda m: len(m.split("; ")) if m else 0)
    feats = feats.sort_values(["score", "valor_liquido"], ascending=False).reset_index(drop=True)
    feats["rank"] = np.arange(1, len(feats) + 1)
    return feats[["despesa_id", "rank", "score", "n_motivos", "motivos", *FEATURES]]


QUERY = """
    select
        despesa_id, deputado_id, categoria, fornecedor_documento, competencia,
        valor_liquido, emitida_fim_de_semana, data_inconsistente
    from marts.fct_despesas
    where valor_liquido > 0
"""


def run(db_path: Path = config.DUCKDB_PATH) -> None:
    con = duckdb.connect(str(db_path))
    try:
        df = con.execute(QUERY).df()
        log.info("Calculando anomalias para %s despesas", f"{len(df):,}")
        result = detect(df)
        con.execute("create schema if not exists ml")
        con.register("resultado", result)
        con.execute("create or replace table ml.anomalias as select * from resultado")
        log.info("ml.anomalias gravada (%s linhas)", f"{len(result):,}")
    finally:
        con.close()
