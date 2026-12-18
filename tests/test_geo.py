import duckdb
import pytest

from ceap_analytics.geo import SQL_CHAVE, chave_municipio


@pytest.mark.parametrize(
    ("uf", "nome", "esperado"),
    [
        ("SC", "CRICIÚMA", "SC-CRICIUMA"),
        ("sc", "Criciúma", "SC-CRICIUMA"),
        ("SP", "SANTA BÁRBARA D'OESTE", "SP-SANTABARBARADOESTE"),
        ("RN", "AÇU", "RN-ACU"),
        ("MT", "VILA BELA DA SANTÍSSIMA TRINDADE", "MT-VILABELADASANTISSIMATRINDADE"),
    ],
)
def test_chave_municipio(uf, nome, esperado):
    assert chave_municipio(uf, nome) == esperado


@pytest.mark.parametrize("nome", ["CRICIÚMA", "SANTA BÁRBARA D'OESTE", "AÇU", "SÃO JOÃO DEL-REI"])
def test_sql_chave_igual_ao_python(nome):
    sql = SQL_CHAVE.format(uf="'SC'", nome="$nome")
    (resultado,) = duckdb.execute(f"select {sql}", {"nome": nome}).fetchone()
    assert resultado == chave_municipio("SC", nome)


def test_unificar_renomeados():
    import polars as pl

    from ceap_analytics.tse import unificar_renomeados

    df = pl.DataFrame(
        {
            "municipio_chave": ["RN-ARES", "SC-CRICIUMA"],
            "municipio_nome": ["ARÊS", "CRICIÚMA"],
        }
    )
    out = unificar_renomeados(df)
    assert out["municipio_chave"].to_list() == ["RN-AREZ", "SC-CRICIUMA"]
    assert out["municipio_nome"].to_list() == ["AREZ", "CRICIÚMA"]
