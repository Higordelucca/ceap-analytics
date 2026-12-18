"""Linha de comando: ``uv run ceap <etapa>``."""

from __future__ import annotations

import argparse
import logging


def _parse_years(value: str) -> list[int]:
    """Aceita ``2024``, ``2019-2026`` ou ``2019,2021,2023``."""
    years: list[int] = []
    for part in value.split(","):
        if "-" in part:
            start, end = (int(x) for x in part.split("-"))
            years.extend(range(start, end + 1))
        else:
            years.append(int(part))
    return sorted(set(years))


def main(argv: list[str] | None = None) -> None:
    from ceap_analytics import config

    parser = argparse.ArgumentParser(prog="ceap", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ingest = sub.add_parser("ingest", help="Baixa e limpa os arquivos anuais")
    p_ingest.add_argument(
        "--anos",
        type=_parse_years,
        default=config.DEFAULT_YEARS,
        help="Ex.: 2023,2024 ou 2019-2024. Padrão: de 2019 até o ano atual",
    )
    p_ingest.add_argument("--forcar-download", action="store_true")

    sub.add_parser("tse", help="Votos por município para deputado federal (2018 e 2022)")

    sub.add_parser("anomalias", help="Calcula o score de anomalia das despesas")
    sub.add_parser("export", help="Exporta tabelas leves para o app em app/data/")

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    if args.cmd == "ingest":
        from ceap_analytics.ingest import ingest

        ingest(args.anos, force_download=args.forcar_download)
    elif args.cmd == "tse":
        from ceap_analytics.tse import run

        run()
    elif args.cmd == "anomalias":
        from ceap_analytics.anomalies import run

        run()
    elif args.cmd == "export":
        from ceap_analytics.export import run

        run()


if __name__ == "__main__":
    main()
