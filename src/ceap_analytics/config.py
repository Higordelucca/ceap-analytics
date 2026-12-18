"""Caminhos e constantes do projeto."""

from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
ZIP_DIR = DATA_DIR / "zip"
RAW_DIR = DATA_DIR / "raw" / "despesas"
DUCKDB_PATH = DATA_DIR / "ceap.duckdb"
APP_DATA_DIR = PROJECT_ROOT / "app" / "data"

# De 2019 até o ano corrente, para a atualização semanal trazer as despesas novas.
ANO_INICIAL = 2019
DEFAULT_YEARS = list(range(ANO_INICIAL, date.today().year + 1))

SOURCE_URL = "https://www.camara.leg.br/cotas/Ano-{year}.csv.zip"

# Rótulos do campo indTipoDocumento, conforme o dicionário de dados da Câmara.
TIPO_DOCUMENTO = {
    0: "Nota fiscal",
    1: "Recibo",
    2: "Despesa no exterior",
    3: "Outro",
    4: "Nota fiscal eletrônica",
}

# Arquivos do TSE usados para ligar deputados aos municípios onde foram votados.
EXT_DIR = DATA_DIR / "ext"
# Tabelas de referência pequenas, versionadas no Git para o pipeline semanal não precisar
# baixar de novo os arquivos grandes do TSE.
REF_DIR = PROJECT_ROOT / "ref"

TSE_URL = "https://cdn.tse.jus.br/estatistica/sead/odsele/{pasta}/{pasta}_{ano}.zip"
ANOS_ELEICAO = [2018, 2022]
CARGO_DEPUTADO_FEDERAL = 6
