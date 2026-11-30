"""Ordenação da rota de coleta.

Posições SAP como '04-1-J1' são quebradas em partes e comparadas de forma "natural"
(números como números), agrupando por Centro > Depósito > Tipo de depósito.
Para a rota em "zigue-zague" (serpentina) ou um layout físico específico,
basta trocar a função `route_sort_key`.
"""
from __future__ import annotations

import re

from lx02coleta.models.entities import StockPosition


def _natural(text: str) -> tuple:
    parts = re.findall(r"\d+|[A-Za-z]+", text or "")
    return tuple((0, int(p), "") if p.isdigit() else (1, 0, p.upper()) for p in parts)


def route_sort_key(p: StockPosition) -> tuple:
    return (p.centro, p.deposito, p.tipo_deposito, _natural(p.posicao), p.material)
