import polars as pl
import pytest

from ceap_analytics.cli import _parse_years
from ceap_analytics.ingest import clean, hash_cpf, mask_document
from ceap_analytics.schema import validate


def test_mask_document_mantem_cnpj_e_pseudonimiza_cpf():
    assert mask_document("12.345.678/0001-90") == "12345678000190"
    pf = mask_document("123.456.789-09")
    assert pf.startswith("PF-")
    assert "12345678909" not in pf
    assert mask_document("12345678909") == pf  # estável para o mesmo CPF


@pytest.mark.parametrize("vazio", [None, "", "000000", "  "])
def test_mask_document_vazio_vira_nulo(vazio):
    assert mask_document(vazio) is None


def test_clean_tipa_colunas_e_remove_dados_pessoais(csv_bruto):
    df = clean(csv_bruto, 2024)

    assert "cpf" not in df.columns
    assert "deputado_cpf" not in df.columns
    assert df["deputado_cpf_hash"][0] == hash_cpf("123.456.789-00")
    assert "12345678900" not in df["deputado_cpf_hash"][0]
    assert "txtPassageiro" not in df.columns
    assert df.schema["valor_liquido"] == pl.Float64
    assert df.schema["data_emissao"] == pl.Date
    assert df["despesa_id"].to_list() == ["2024-0000000", "2024-0000001", "2024-0000002"]
    assert df["fornecedor_nome"][0] == "POSTO CENTRAL"
    assert df["categoria"][0] == "COMBUSTÍVEIS E LUBRIFICANTES"
    assert df["fornecedor_documento"][1].startswith("PF-")
    assert df["data_emissao"][1] is None
    assert df["deputado_id"][2] is None
    validate(df)


def test_clean_falha_se_coluna_some(csv_bruto):
    with pytest.raises(ValueError, match="Colunas ausentes"):
        clean(csv_bruto.drop("vlrLiquido"), 2024)


def test_validate_rejeita_uf_invalida(csv_bruto):
    df = clean(csv_bruto, 2024).with_columns(pl.lit("XX").alias("uf"))
    with pytest.raises(Exception, match="isin"):
        validate(df)


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [("2024", [2024]), ("2019-2021", [2019, 2020, 2021]), ("2023,2021-2022", [2021, 2022, 2023])],
)
def test_parse_years(entrada, esperado):
    assert _parse_years(entrada) == esperado
