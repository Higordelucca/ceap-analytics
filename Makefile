.PHONY: install ingest tse transform docs anomalias export all app test lint clean

# Vazio usa o padrão do projeto: de 2019 até o ano atual.
ANOS ?=
DBT = cd dbt && uv run dbt

install:
	uv sync --all-extras

ingest:
	uv run ceap ingest $(if $(ANOS),--anos $(ANOS),)

# Votos por município (TSE). Baixa ~1 GB e grava tabelas pequenas em ref/, que vão para o Git.
# Só precisa rodar de novo depois de uma eleição.
tse:
	uv run ceap tse

transform:
	$(DBT) build --profiles-dir .

# Documentação do dbt (catálogo e linhagem) em http://localhost:8080
docs:
	$(DBT) docs generate --profiles-dir . && cd dbt && uv run dbt docs serve --profiles-dir .

anomalias:
	uv run ceap anomalias

export:
	uv run ceap export

all: ingest transform anomalias export

app:
	uv run streamlit run app/streamlit_app.py

test:
	uv run pytest

lint:
	uv run ruff check .
	uv run ruff format --check .

clean:
	rm -rf data dbt/target dbt/logs
