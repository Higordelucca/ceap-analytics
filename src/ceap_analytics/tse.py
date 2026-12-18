"""Votos para deputado federal por município (TSE), eleições de 2018 e 2022.

A ligação com a Câmara é feita pelo hash do CPF: o TSE publica o CPF dos candidatos e a
Câmara publica o CPF dos deputados. Só o hash é gravado.

Saídas em ``ref/``:
- ``tse_votos_municipio.parquet``: votos de cada deputado que usou a cota, por município;
- ``tse_votos_total_municipio.parquet``: total de votos nominais para deputado federal em
  cada município, para calcular a participação de cada deputado.
"""

from __future__ import annotations

import logging
import tempfile
import zipfile
from pathlib import Path

import duckdb
import polars as pl
import requests

from ceap_analytics import config
from ceap_analytics.geo import SQL_CHAVE
from ceap_analytics.ingest import hash_cpf

log = logging.getLogger(__name__)


def _zip(pasta: str, ano: int) -> Path:
    """Caminho do ZIP do TSE. Baixa se ainda não existe (os de votação têm ~500 MB)."""
    path = config.EXT_DIR / "tse" / f"{pasta}_{ano}.zip"
    if path.exists() and zipfile.is_zipfile(path):
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    url = config.TSE_URL.format(pasta=pasta, ano=ano)
    log.info("Baixando %s", url)
    tmp = path.with_suffix(".part")
    with requests.get(url, stream=True, timeout=300) as resp:
        resp.raise_for_status()
        with tmp.open("wb") as fh:
            for chunk in resp.iter_content(chunk_size=1 << 22):
                fh.write(chunk)
    if not zipfile.is_zipfile(tmp):
        tmp.unlink()
        raise ValueError(f"Arquivo baixado de {url} não é um ZIP válido")
    tmp.replace(path)
    return path


def _membros_por_uf(zf: zipfile.ZipFile) -> list[str]:
    """CSVs por UF. O arquivo _BRASIL repete os mesmos dados e fica de fora."""
    return [n for n in zf.namelist() if n.endswith(".csv") and "_BRASIL" not in n.upper()]


def candidatos(ano: int, cpfs_cota: set[str]) -> pl.DataFrame:
    """Candidatos a deputado federal que aparecem na cota, com o hash do CPF."""
    frames = []
    with zipfile.ZipFile(_zip("consulta_cand", ano)) as zf:
        for membro in _membros_por_uf(zf):
            df = pl.read_csv(
                zf.read(membro),
                separator=";",
                encoding="latin1",
                infer_schema=False,
                columns=["CD_CARGO", "SQ_CANDIDATO", "NR_CPF_CANDIDATO", "NM_URNA_CANDIDATO",
                         "SG_PARTIDO", "DS_SIT_TOT_TURNO"],
            )  # fmt: skip
            frames.append(df.filter(pl.col("CD_CARGO") == str(config.CARGO_DEPUTADO_FEDERAL)))
    df = pl.concat(frames).with_columns(
        pl.col("NR_CPF_CANDIDATO")
        .map_elements(hash_cpf, return_dtype=pl.String)
        .alias("deputado_cpf_hash")
    )
    return (
        df.filter(pl.col("deputado_cpf_hash").is_in(list(cpfs_cota)))
        .unique("SQ_CANDIDATO")
        .select(
            pl.col("SQ_CANDIDATO").alias("sq_candidato"),
            "deputado_cpf_hash",
            pl.col("NM_URNA_CANDIDATO").alias("nome_urna"),
            pl.col("SG_PARTIDO").alias("partido_eleicao"),
            pl.col("DS_SIT_TOT_TURNO").alias("situacao_eleicao"),
        )
    )


def votos_por_municipio(ano: int) -> pl.DataFrame:
    """Soma os votos nominais por candidato e município (somando as zonas)."""
    frames = []
    duckdb.execute("set enable_progress_bar = false")
    with zipfile.ZipFile(_zip("votacao_candidato_munzona", ano)) as zf:
        for membro in _membros_por_uf(zf):
            with tempfile.TemporaryDirectory() as tmp:
                path = zf.extract(membro, tmp)
                chave = SQL_CHAVE.format(uf="SG_UF", nome="NM_MUNICIPIO")
                df = duckdb.sql(
                    f"""
                    select
                        SG_UF                          as uf,
                        NM_MUNICIPIO                   as municipio_nome,
                        {chave}                        as municipio_chave,
                        SQ_CANDIDATO                   as sq_candidato,
                        sum(QT_VOTOS_NOMINAIS_VALIDOS::bigint)::bigint as votos
                    from read_csv('{path}', delim = ';', header = true,
                                  encoding = 'latin-1', all_varchar = true)
                    where CD_CARGO = '{config.CARGO_DEPUTADO_FEDERAL}'
                    group by all
                    """
                ).pl()
            frames.append(df)
            log.info("%s %s: %s linhas", ano, membro, f"{df.height:,}")
    return pl.concat(frames).with_columns(pl.lit(ano).alias("ano_eleicao"))


def cpfs_da_cota() -> set[str]:
    glob = str(config.RAW_DIR / "*" / "*.parquet")
    rows = duckdb.sql(
        f"""
        select distinct deputado_cpf_hash
        from read_parquet('{glob}', hive_partitioning = false)
        where deputado_cpf_hash is not null
        """
    ).fetchall()
    return {r[0] for r in rows}


# Municípios que mudaram de nome entre 2018 e 2022: chave antiga para (chave, nome) atuais.
RENOMEADOS = {
    "TO-FORTALEZADOTABOCAO": ("TO-TABOCAO", "TABOCÃO"),
    "RN-ARES": ("RN-AREZ", "AREZ"),
    "BA-QUINJINGUE": ("BA-QUIJINGUE", "QUIJINGUE"),
}


def unificar_renomeados(votos: pl.DataFrame) -> pl.DataFrame:
    chaves = {antiga: nova for antiga, (nova, _) in RENOMEADOS.items()}
    nomes = {antiga: nome for antiga, (_, nome) in RENOMEADOS.items()}
    return votos.with_columns(
        pl.col("municipio_chave")
        .replace_strict(nomes, default=pl.col("municipio_nome"))
        .alias("municipio_nome"),
        pl.col("municipio_chave").replace(chaves),
    )


def run() -> None:
    cpfs = cpfs_da_cota()
    votos_deps, totais = [], []
    for ano in config.ANOS_ELEICAO:
        cands = candidatos(ano, cpfs)
        votos = unificar_renomeados(votos_por_municipio(ano))
        totais.append(
            votos.group_by("ano_eleicao", "uf", "municipio_chave", "municipio_nome").agg(
                pl.col("votos").sum().alias("votos_total")
            )
        )
        votos_deps.append(votos.join(cands, on="sq_candidato").drop("sq_candidato"))
        log.info("%s: %d candidatos ligados a deputados da cota", ano, cands.height)

    config.REF_DIR.mkdir(exist_ok=True)
    pl.concat(votos_deps).sort("ano_eleicao", "municipio_chave", "deputado_cpf_hash").write_parquet(
        config.REF_DIR / "tse_votos_municipio.parquet", compression="zstd"
    )
    pl.concat(totais).sort("ano_eleicao", "municipio_chave").write_parquet(
        config.REF_DIR / "tse_votos_total_municipio.parquet", compression="zstd"
    )
