"""Contrato dos dados limpos, validado com pandera antes de gravar o Parquet."""

from __future__ import annotations

import pandera.polars as pa
import polars as pl

UFS = {
    "AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO", "MA", "MG", "MS", "MT", "PA",
    "PB", "PE", "PI", "PR", "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO",
    "NA",  # lideranças partidárias não têm UF
}  # fmt: skip

DespesasSchema = pa.DataFrameSchema(
    {
        "despesa_id": pa.Column(pl.String, unique=True, nullable=False),
        "deputado_id": pa.Column(pl.Int64, nullable=True),
        "deputado_cpf_hash": pa.Column(pl.String, nullable=True),
        "nome_parlamentar": pa.Column(pl.String, nullable=False),
        "uf": pa.Column(pl.String, pa.Check.isin(UFS), nullable=True),
        "partido": pa.Column(pl.String, nullable=True),
        "legislatura": pa.Column(pl.Int64, nullable=True),
        "categoria_id": pa.Column(pl.Int64, nullable=False),
        "categoria": pa.Column(pl.String, nullable=False),
        "especificacao": pa.Column(pl.String, nullable=True),
        "fornecedor_nome": pa.Column(pl.String, nullable=True),
        "fornecedor_documento": pa.Column(pl.String, nullable=True),
        "numero_documento": pa.Column(pl.String, nullable=True),
        "tipo_documento_id": pa.Column(pl.Int64, nullable=True),
        "data_emissao": pa.Column(pl.Date, nullable=True),
        "valor_documento": pa.Column(pl.Float64, nullable=True),
        "valor_glosa": pa.Column(pl.Float64, nullable=True),
        "valor_liquido": pa.Column(pl.Float64, nullable=False),
        "valor_restituicao": pa.Column(pl.Float64, nullable=True),
        "mes": pa.Column(pl.Int64, pa.Check.in_range(1, 12), nullable=False),
        "ano": pa.Column(pl.Int64, pa.Check.in_range(2008, 2100), nullable=False),
        "parcela": pa.Column(pl.Int64, nullable=True),
        "trecho": pa.Column(pl.String, nullable=True),
        "documento_id": pa.Column(pl.Int64, nullable=True),
        "url_documento": pa.Column(pl.String, nullable=True),
    },
    strict=True,
    ordered=False,
)


def validate(df: pl.DataFrame) -> pl.DataFrame:
    """Valida o DataFrame e devolve o mesmo objeto. Levanta erro se o contrato falhar."""
    return DespesasSchema.validate(df, lazy=True)
