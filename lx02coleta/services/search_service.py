"""Busca de múltiplos itens na base LX02.

Regras:
- Material é a chave obrigatória.
- Centro, Depósito e Nº especial são filtros opcionais (vazio = qualquer valor).
- Comparação ignora maiúsculas, espaços e zeros à esquerda.
- Classe: LIVRE (sem estoque especial), OV (E), PROJETO (Q) ou Todas.
- Um material pode retornar várias posições: todas são devolvidas, ordenadas pela rota.
"""
from __future__ import annotations

import pandas as pd

from lx02coleta.config import MAX_SEARCH_ROWS
from lx02coleta.models.entities import SearchCriteria, SearchResult
from lx02coleta.services.lx02_service import LX02Service
from lx02coleta.services.normalize import norm_key
from lx02coleta.services.route_service import route_sort_key


class SearchService:
    def __init__(self, lx02: LX02Service) -> None:
        self.lx02 = lx02

    def search(self, criteria_list: list[SearchCriteria]) -> list[SearchResult]:
        df = self.lx02.df
        if df is None:
            raise RuntimeError("Carregue uma planilha LX02 antes de buscar.")
        results = []
        # o índice é a linha da grade (1..20), mesmo se houver linhas vazias no meio
        for i, crit in enumerate(criteria_list[:MAX_SEARCH_ROWS], start=1):
            if crit.is_empty():
                continue
            subset = df[self._mask(df, crit)]
            positions = sorted(LX02Service.to_positions(subset), key=route_sort_key)
            results.append(SearchResult(index=i, criteria=crit, positions=positions))
        return results

    @staticmethod
    def _mask(df: pd.DataFrame, c: SearchCriteria) -> pd.Series:
        mask = df["material_key"] == norm_key(c.material)
        for field, value in (("centro", c.centro), ("deposito", c.deposito),
                             ("num_especial", c.num_especial)):
            if value.strip():
                mask &= df[f"{field}_key"] == norm_key(value)
        if c.classe and c.classe != "Todas":
            mask &= df["classe"] == c.classe
        return mask
