"""Download e limpeza dos arquivos anuais da CEAP.

Cada ano é publicado pela Câmara como um CSV compactado (separador ``;``, UTF-8 com BOM).
Este módulo baixa o ZIP, converte os tipos, remove dados pessoais e grava Parquet
particionado por ano em ``data/raw/despesas/ano=YYYY/``.
"""

from __future__ import annotations

import hashlib
import io
import logging
import zipfile
from datetime import date
from pathlib import Path

import polars as pl
import requests

from ceap_analytics import config
from ceap_analytics.schema import validate

log = logging.getLogger(__name__)

# Colunas da fonte que entram no projeto, com o nome novo.
# Ficam de fora de propósito: ``nuCarteiraParlamentar`` e ``txtPassageiro`` (nome de
# terceiros que viajaram com a cota). O ``cpf`` do parlamentar só entra como hash, usado
# para ligar o deputado ao resultado da eleição no TSE.
COLUMNS = {
    "ideCadastro": "deputado_id",
    "cpf": "deputado_cpf",
    "txNomeParlamentar": "nome_parlamentar",
    "sgUF": "uf",
    "sgPartido": "partido",
    "nuLegislatura": "legislatura",
    "numSubCota": "categoria_id",
    "txtDescricao": "categoria",
    "txtDescricaoEspecificacao": "especificacao",
    "txtFornecedor": "fornecedor_nome",
    "txtCNPJCPF": "fornecedor_documento_bruto",
    "txtNumero": "numero_documento",
    "indTipoDocumento": "tipo_documento_id",
    "datEmissao": "data_emissao",
    "vlrDocumento": "valor_documento",
    "vlrGlosa": "valor_glosa",
    "vlrLiquido": "valor_liquido",
    "vlrRestituicao": "valor_restituicao",
    "numMes": "mes",
    "numAno": "ano",
    "numParcela": "parcela",
    "txtTrecho": "trecho",
    "ideDocumento": "documento_id",
    "urlDocumento": "url_documento",
}


def download(year: int, dest_dir: Path = config.ZIP_DIR, force: bool = False) -> Path:
    """Baixa o ZIP de um ano. Não baixa de novo se o arquivo já existe."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    path = dest_dir / f"Ano-{year}.csv.zip"
    if path.exists() and not force:
        log.info("%s já existe, download ignorado", path.name)
        return path

    url = config.SOURCE_URL.format(year=year)
    log.info("Baixando %s", url)
    tmp = path.with_suffix(".part")
    with requests.get(url, stream=True, timeout=120) as resp:
        resp.raise_for_status()
        with tmp.open("wb") as fh:
            for chunk in resp.iter_content(chunk_size=1 << 20):
                fh.write(chunk)
    if not zipfile.is_zipfile(tmp):
        tmp.unlink()
        raise ValueError(f"Arquivo baixado de {url} não é um ZIP válido")
    tmp.replace(path)
    return path


def read_zip(path: Path) -> pl.DataFrame:
    """Lê o CSV de dentro do ZIP com todas as colunas como texto."""
    with zipfile.ZipFile(path) as zf:
        csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if len(csv_names) != 1:
            raise ValueError(f"Esperava um CSV em {path.name}, achei {csv_names}")
        raw = zf.read(csv_names[0])
    df = pl.read_csv(
        io.BytesIO(raw),
        separator=";",
        infer_schema=False,
        quote_char='"',
        encoding="utf8-lossy",
    )
    # Remove o BOM que fica grudado no nome da primeira coluna.
    return df.rename({c: c.lstrip("\ufeff") for c in df.columns})


def hash_cpf(cpf: str | None) -> str | None:
    """Hash estável de um CPF. O mesmo CPF gera o mesmo hash na Câmara e no TSE."""
    if cpf is None:
        return None
    digits = "".join(ch for ch in cpf if ch.isdigit())
    if len(digits) != 11:
        return None
    return hashlib.sha256(digits.encode()).hexdigest()[:16]


def mask_document(doc: str | None) -> str | None:
    """Normaliza CNPJ e pseudonimiza CPF de fornecedor pessoa física.

    CNPJ é público e fica como 14 dígitos. CPF (11 dígitos) vira um hash curto e estável,
    que permite agrupar gastos do mesmo fornecedor sem expor o número.
    """
    if doc is None:
        return None
    digits = "".join(ch for ch in doc if ch.isdigit())
    if not digits or set(digits) == {"0"}:
        return None
    if len(digits) == 11:
        return "PF-" + hashlib.sha256(digits.encode()).hexdigest()[:12]
    return digits


def _to_float(col: str) -> pl.Expr:
    return pl.col(col).str.strip_chars().str.replace(",", ".").cast(pl.Float64, strict=False)


def _to_int(col: str) -> pl.Expr:
    return pl.col(col).str.strip_chars().cast(pl.Int64, strict=False)


def clean(df: pl.DataFrame, year: int) -> pl.DataFrame:
    """Seleciona, renomeia e tipa as colunas de um ano."""
    missing = set(COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"Colunas ausentes no arquivo de {year}: {sorted(missing)}")

    df = df.select([pl.col(src).alias(dst) for src, dst in COLUMNS.items()])
    # Texto vazio vira nulo.
    df = df.with_columns(
        [
            pl.when(pl.col(c).str.strip_chars() == "").then(None).otherwise(pl.col(c)).alias(c)
            for c in df.columns
        ]
    )
    df = df.with_columns(
        _to_int("deputado_id"),
        _to_int("legislatura"),
        _to_int("categoria_id"),
        _to_int("tipo_documento_id"),
        _to_int("mes"),
        _to_int("ano"),
        _to_int("parcela"),
        _to_int("documento_id"),
        _to_float("valor_documento"),
        _to_float("valor_glosa"),
        _to_float("valor_liquido"),
        _to_float("valor_restituicao"),
        pl.col("data_emissao").str.slice(0, 10).str.to_date("%Y-%m-%d", strict=False),
        pl.col("nome_parlamentar").str.strip_chars(),
        pl.col("fornecedor_nome").str.strip_chars().str.to_uppercase(),
        pl.col("categoria").str.strip_chars().str.strip_chars_end("."),
        pl.col("fornecedor_documento_bruto")
        .map_elements(mask_document, return_dtype=pl.String)
        .alias("fornecedor_documento"),
        pl.col("deputado_cpf")
        .map_elements(hash_cpf, return_dtype=pl.String)
        .alias("deputado_cpf_hash"),
    ).drop("fornecedor_documento_bruto", "deputado_cpf")

    # Chave estável: ano + posição da linha no arquivo oficial.
    # ``ideDocumento`` não serve, porque se repete e vale 0 em milhares de linhas.
    df = df.with_row_index("linha").with_columns(
        (pl.lit(f"{year}-") + pl.col("linha").cast(pl.String).str.zfill(7)).alias("despesa_id")
    )
    df = df.drop("linha")
    return df.select(["despesa_id", *[c for c in df.columns if c != "despesa_id"]])


def write_parquet(df: pl.DataFrame, year: int, raw_dir: Path = config.RAW_DIR) -> Path:
    out_dir = raw_dir / f"ano={year}"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "despesas.parquet"
    df.write_parquet(out, compression="zstd")
    return out


def ingest_year(year: int, force_download: bool = False) -> Path:
    # O arquivo do ano corrente muda toda semana, então é sempre baixado de novo.
    force = force_download or year == date.today().year
    zip_path = download(year, force=force)
    df = clean(read_zip(zip_path), year)
    validate(df)
    out = write_parquet(df, year)
    log.info("%d: %s linhas gravadas em %s", year, f"{df.height:,}", out)
    return out


def ingest(years: list[int], force_download: bool = False) -> list[Path]:
    paths = []
    ano_corrente = date.today().year
    for year in years:
        try:
            paths.append(ingest_year(year, force_download=force_download))
        except requests.HTTPError as exc:
            # No começo de janeiro o arquivo do ano novo ainda não existe.
            if (
                year == ano_corrente
                and exc.response is not None
                and exc.response.status_code == 404
            ):
                log.warning("Arquivo de %d ainda não publicado, ano ignorado", year)
                continue
            raise
    return paths
