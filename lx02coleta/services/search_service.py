"""Busca de múltiplos itens na base LX02.

Regras:
- Material é a chave obrigatória.
- Centro, Depósito e Nº especial são filtros opcionais (vazio = qualquer valor).
- Comparação ignora maiúsculas, espaços e zeros à esquerda.
- Classe: LIVRE (sem estoque especial), OV (E), PROJETO (Q) ou Todas.
- Um material pode retornar várias posições: todas são devolvidas, ordenadas pela rota.
"""
from __future__ import annotations

from lx02coleta.config import MAX_SEARCH_ROWS
from lx02coleta.models.entities import SearchCriteria, SearchResult, StockPosition
from lx02coleta.services.lx02_service import LX02Service
from lx02coleta.services.normalize import norm_key


class SearchService:
    def __init__(self, lx02: LX02Service) -> None:
        self.lx02 = lx02

    def search(self, criteria_list: list[SearchCriteria]) -> list[SearchResult]:
        if not self.lx02.loaded:
            raise RuntimeError("Carregue uma planilha LX02 antes de buscar.")
        results = []
        # o índice é a linha da grade (1..20), mesmo se houver linhas vazias no meio
        for i, crit in enumerate(criteria_list[:MAX_SEARCH_ROWS], start=1):
            if crit.is_empty():
                continue
            candidates = self.lx02.by_material.get(norm_key(crit.material), [])
            positions = [p for p in candidates if self._match(p, crit)]  # já ordenadas pela rota
            results.append(SearchResult(index=i, criteria=crit, positions=positions))
        return results

    def _match(self, p: StockPosition, c: SearchCriteria) -> bool:
        centro, deposito, num = self.lx02.keys_of(p.row_id)
        for key, value in ((centro, c.centro), (deposito, c.deposito), (num, c.num_especial)):
            if value.strip() and key != norm_key(value):
                return False
        return not (c.classe and c.classe != "Todas" and p.classe != c.classe)
