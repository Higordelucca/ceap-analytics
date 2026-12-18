"""Chave legível de município: UF e nome normalizado, ex. ``SC-CRICIUMA``.

O nome fica sem acento, sem espaço e sem pontuação, para a chave não depender da grafia.
"""

from __future__ import annotations

import re
import unicodedata

# Mesma regra da função ``chave_municipio`` abaixo, para usar dentro do DuckDB.
SQL_CHAVE = "{uf} || '-' || regexp_replace(upper(strip_accents({nome})), '[^A-Z0-9]', '', 'g')"


def chave_municipio(uf: str, nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return f"{uf.upper()}-{re.sub(r'[^A-Z0-9]', '', sem_acento.upper())}"
