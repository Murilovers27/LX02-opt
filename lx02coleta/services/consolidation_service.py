"""Varredura da base para achar materiais espalhados em várias posições e sugerir a junção.

Regras:
- Agrupa por Material + Centro + Depósito + UM (juntar depósitos diferentes seria uma transferência).
- Opcionalmente separa também por classe e nº especial (não mistura LIVRE, OV e PROJETO).
- Várias linhas na mesma posição (ex.: lotes) contam como uma posição só.
- Linhas sem estoque disponível são ignoradas.
- Destino sugerido: a posição com maior saldo (a LX02 não informa a capacidade das posições).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from lx02coleta.models.entities import StockPosition
from lx02coleta.services.lx02_service import LX02Service
from lx02coleta.services.normalize import norm_key
from lx02coleta.services.route_service import route_sort_key

ALL = "Todos"
SORT_MOST_BINS = "Mais posições primeiro"
SORT_LEAST_QTY = "Menor quantidade a mover"
SORT_OPTIONS = (SORT_MOST_BINS, SORT_LEAST_QTY)


@dataclass(frozen=True)
class ScanOptions:
    material: str = ""            # trecho do código; vazio = todos
    deposito: str = ALL           # "centro/depósito"
    tipo_deposito: str = ALL
    classe: str = "Todas"
    min_positions: int = 2
    separate_special: bool = False
    order: str = SORT_MOST_BINS


@dataclass(frozen=True)
class Bin:
    """Uma posição física com o saldo de um material."""

    tipo_deposito: str
    posicao: str
    quants: tuple[StockPosition, ...]

    @property
    def quantity(self) -> float:
        return sum(p.disponivel for p in self.quants)

    @property
    def classes(self) -> str:
        return ", ".join(sorted({p.classe for p in self.quants}))

    @property
    def details(self) -> str:
        """Nº especial e lote de cada saldo da posição."""
        parts = []
        for p in self.quants:
            text = " · ".join(t for t in (p.num_especial, f"Lote {p.lote}" if p.lote else "") if t)
            if text and text not in parts:
                parts.append(text)
        return "; ".join(parts)


@dataclass(frozen=True)
class MaterialSpread:
    """Um material presente em várias posições do mesmo depósito."""

    material: str
    descricao: str
    centro: str
    deposito: str
    um: str
    bins: tuple[Bin, ...]  # o primeiro é o destino sugerido; os demais seguem a rota

    @property
    def target(self) -> Bin:
        return self.bins[0]

    @property
    def sources(self) -> tuple[Bin, ...]:
        return self.bins[1:]

    @property
    def total(self) -> float:
        return sum(b.quantity for b in self.bins)

    @property
    def quantity_to_move(self) -> float:
        return sum(b.quantity for b in self.sources)

    @property
    def classes(self) -> str:
        return ", ".join(sorted({p.classe for b in self.bins for p in b.quants}))

    @property
    def mixed(self) -> bool:
        """Juntar tudo misturaria estoques diferentes (classe ou nº especial)."""
        return len({(p.classe, p.num_especial) for b in self.bins for p in b.quants}) > 1


class ConsolidationService:
    def __init__(self, lx02: LX02Service) -> None:
        self.lx02 = lx02

    def filter_values(self) -> tuple[list[str], list[str]]:
        """(centro/depósito, tipos de depósito) existentes na base."""
        depots = sorted({f"{p.centro}/{p.deposito}" for p in self.lx02.positions})
        types = sorted({p.tipo_deposito for p in self.lx02.positions if p.tipo_deposito})
        return depots, types

    def scan(self, options: ScanOptions | None = None) -> list[MaterialSpread]:
        opt = options or ScanOptions()
        wanted = norm_key(opt.material)
        groups: dict[tuple, list[StockPosition]] = {}
        for material_key, positions in self.lx02.by_material.items():
            if wanted and wanted not in material_key:
                continue
            for p in positions:
                if not self.accepts(p, opt):
                    continue
                key = (material_key, p.centro, p.deposito, p.um)
                if opt.separate_special:
                    key += (p.classe, p.num_especial)
                groups.setdefault(key, []).append(p)

        minimum = max(2, opt.min_positions)
        spreads = [s for s in map(self._spread, groups.values()) if len(s.bins) >= minimum]
        if opt.order == SORT_LEAST_QTY:
            spreads.sort(key=lambda s: (s.quantity_to_move, -len(s.bins), s.material))
        else:
            spreads.sort(key=lambda s: (-len(s.bins), s.quantity_to_move, s.material))
        return spreads

    @staticmethod
    def accepts(p: StockPosition, opt: ScanOptions) -> bool:
        """A linha tem saldo, posição e passa pelos filtros de depósito, tipo e classe."""
        if p.disponivel <= 0 or not p.posicao:
            return False
        if opt.deposito != ALL and f"{p.centro}/{p.deposito}" != opt.deposito:
            return False
        if opt.tipo_deposito != ALL and p.tipo_deposito != opt.tipo_deposito:
            return False
        return opt.classe == "Todas" or p.classe == opt.classe

    @staticmethod
    def _spread(positions: list[StockPosition]) -> MaterialSpread:
        by_bin: dict[tuple[str, str], list[StockPosition]] = {}
        for p in sorted(positions, key=route_sort_key):
            by_bin.setdefault((p.tipo_deposito, p.posicao), []).append(p)
        bins = [Bin(tipo, posicao, tuple(quants)) for (tipo, posicao), quants in by_bin.items()]
        target = max(bins, key=lambda b: b.quantity)  # empate: a primeira na rota
        bins.remove(target)
        first = positions[0]
        return MaterialSpread(material=first.material, descricao=first.descricao, centro=first.centro,
                              deposito=first.deposito, um=first.um, bins=(target, *bins))

    @staticmethod
    def export(spreads: list[MaterialSpread], path: str | Path) -> Path:
        """Grava o mapa em Excel: resumo por material e lista de posições com a ação sugerida."""
        path = Path(path)
        summary = [{
            "Prioridade": n, "Material": s.material, "Descrição": s.descricao, "Centro": s.centro,
            "Depósito": s.deposito, "Posições": len(s.bins), "Quantidade total": s.total, "UM": s.um,
            "Destino sugerido": s.target.posicao, "Posições a esvaziar": len(s.sources),
            "Quantidade a mover": s.quantity_to_move, "Estoques": s.classes,
            "Atenção": "Mistura estoques diferentes" if s.mixed else "",
        } for n, s in enumerate(spreads, start=1)]
        detail = [{
            "Prioridade": n, "Material": s.material, "Descrição": s.descricao, "Centro": s.centro,
            "Depósito": s.deposito, "Tipo de depósito": b.tipo_deposito, "Posição": b.posicao,
            "Quantidade": b.quantity, "UM": s.um, "Estoques": b.classes, "Nº especial / Lote": b.details,
            "Ação": "MANTER (destino)" if b is s.target else "MOVER",
            "Mover para": "" if b is s.target else s.target.posicao,
        } for n, s in enumerate(spreads, start=1) for b in s.bins]
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            for name, rows in (("Materiais", summary), ("Posicoes", detail)):
                pd.DataFrame(rows).to_excel(writer, sheet_name=name, index=False)
                sheet = writer.sheets[name]
                sheet.freeze_panes = "A2"
                sheet.auto_filter.ref = sheet.dimensions
                for column in sheet.columns:
                    width = max(len(str(cell.value or "")) for cell in column)
                    sheet.column_dimensions[column[0].column_letter].width = min(60, width + 3)
        return path
