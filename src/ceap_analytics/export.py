"""Exporta tabelas pequenas para o app Streamlit.

O banco completo fica fora do Git. O app lê só estes Parquets agregados, que cabem
no repositório e na memória do Streamlit Community Cloud.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from ceap_analytics import config

log = logging.getLogger(__name__)

TOP_ANOMALIAS = 5_000

# Toda consulta tem ``order by`` para os arquivos saírem iguais quando os dados não mudam.
# Assim a atualização semanal só faz commit quando há dado novo.
EXPORTS: dict[str, str] = {
    "deputados": "select * from marts.dim_deputados order by deputado_id",
    "fornecedores": """
        select * from marts.dim_fornecedores
        where valor_total > 0
        order by fornecedor_documento
    """,
    "gastos_mensais": """
        select * from marts.agg_gastos_mensais
        order by competencia, uf, partido, categoria
    """,
    "deputado_categoria_mensal": """
        select deputado_id, competencia, categoria,
               count(*) as n_despesas, sum(valor_liquido) as valor_total
        from marts.fct_despesas
        group by all
        order by deputado_id, competencia, categoria
    """,
    "deputado_fornecedor": """
        select deputado_id, fornecedor_documento,
               min(fornecedor_nome) as fornecedor_nome,
               min(categoria) as categoria,
               count(*) as n_despesas, sum(valor_liquido) as valor_total
        from marts.fct_despesas
        where fornecedor_documento is not null
        group by deputado_id, fornecedor_documento
        order by deputado_id, fornecedor_documento
    """,
    "municipios": """
        select * from marts.dim_municipios
        where n_deputados_votados > 0
        order by municipio_chave
    """,
    "votos_municipio": """
        select ano_eleicao, municipio_chave, deputado_id, nome_urna, partido_eleicao,
               situacao_eleicao, votos, votos_total_municipio,
               participacao_no_municipio, participacao_no_candidato
        from marts.fct_votos_municipio
        order by ano_eleicao, municipio_chave, deputado_id
    """,
    "anomalias": f"""
        select a.rank, a.score, a.n_motivos, a.motivos,
               f.despesa_id, f.deputado_id, f.nome_parlamentar, f.uf, f.partido,
               f.categoria, f.fornecedor_documento, f.fornecedor_nome, f.fornecedor_tipo,
               f.data_emissao, f.competencia, f.valor_liquido, f.url_documento
        from ml.anomalias a
        join marts.fct_despesas f using (despesa_id)
        where a.rank <= {TOP_ANOMALIAS}
        order by a.rank
    """,
}


def run(db_path: Path = config.DUCKDB_PATH, out_dir: Path = config.APP_DATA_DIR) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path), read_only=True)
    meta: dict[str, object] = {"gerado_em": datetime.now(UTC).isoformat(timespec="seconds")}
    try:
        for name, sql in EXPORTS.items():
            path = out_dir / f"{name}.parquet"
            con.execute(f"copy ({sql}) to '{path.as_posix()}' (format parquet, compression zstd)")
            n = con.execute(f"select count(*) from '{path.as_posix()}'").fetchone()[0]
            log.info("%s: %s linhas, %.1f MB", path.name, f"{n:,}", path.stat().st_size / 1e6)
        resumo = con.execute(
            """
            select min(competencia), max(competencia), count(*), sum(valor_liquido),
                   count(distinct deputado_id)
            from marts.fct_despesas
            """
        ).fetchone()
        meta |= {
            "competencia_inicio": resumo[0].isoformat(),
            "competencia_fim": resumo[1].isoformat(),
            "n_despesas": resumo[2],
            "valor_total": round(resumo[3], 2),
            "n_deputados": resumo[4],
        }
    finally:
        con.close()
    (out_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))
