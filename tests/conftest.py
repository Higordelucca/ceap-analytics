import polars as pl
import pytest

from ceap_analytics.ingest import COLUMNS


def linha(**overrides: str) -> dict[str, str]:
    """Uma linha no formato do CSV oficial (tudo texto), com valores padrão válidos."""
    base = {src: "" for src in COLUMNS}
    base |= {
        "cpf": "12345678900",
        "txtPassageiro": "FULANO DE TAL",
        "nuCarteiraParlamentar": "1",
        "ideCadastro": "204554",
        "txNomeParlamentar": "Deputada Exemplo",
        "sgUF": "SP",
        "sgPartido": "ABC",
        "nuLegislatura": "2023",
        "numSubCota": "3",
        "txtDescricao": "COMBUSTÍVEIS E LUBRIFICANTES.",
        "txtFornecedor": " posto central ",
        "txtCNPJCPF": "12.345.678/0001-90",
        "indTipoDocumento": "4",
        "datEmissao": "2024-02-07T00:00:00",
        "vlrDocumento": "200.5",
        "vlrGlosa": "0",
        "vlrLiquido": "200.5",
        "numMes": "2",
        "numAno": "2024",
        "ideDocumento": "7696122",
    }
    base.update(overrides)
    return base


@pytest.fixture
def csv_bruto() -> pl.DataFrame:
    return pl.DataFrame(
        [
            linha(),
            linha(txtCNPJCPF="123.456.789-09", vlrLiquido="80", datEmissao=""),
            linha(ideCadastro="", txNomeParlamentar="LIDERANÇA DO X", sgUF="NA"),
        ]
    )
