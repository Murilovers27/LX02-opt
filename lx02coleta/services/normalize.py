"""Funções puras de normalização usadas para comparar chaves de busca."""
from __future__ import annotations

import re
import unicodedata


def norm_header(text: str) -> str:
    """'Nº estoque especial' -> 'noestoqueespecial' (sem acento, espaço ou pontuação)."""
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", text.lower())


def clean(value) -> str:
    """Texto limpo; NaN/None viram ''. Remove '.0' de números lidos como float."""
    if value is None:
        return ""
    text = str(value).strip()
    if text.lower() in ("nan", "none", "nat"):
        return ""
    if re.fullmatch(r"\d+\.0", text):
        text = text[:-2]
    return text


def norm_key(value) -> str:
    """Chave de comparação: maiúsculas, sem espaços e sem zeros à esquerda.

    Assim '0000689942000020' == '689942000020' e '000000000000008353' == '8353'.
    """
    text = clean(value).upper().replace(" ", "")
    stripped = text.lstrip("0")
    return stripped if stripped or not text else "0"
