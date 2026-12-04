"""Indicadores gerais da LX02 com foco nos materiais espalhados."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from lx02coleta.services.consolidation_service import ALL, ConsolidationService, MaterialSpread, ScanOptions
from lx02coleta.services.normalize import norm_key

# rótulo, mínimo e máximo de posições de cada faixa
RANGES = (("2 posições", 2, 2), ("3 posições", 3, 3), ("4 posições", 4, 4), ("5 posições", 5, 5),
          ("6 a 9 posições", 6, 9), ("10 ou mais", 10, 10**9))
TOP_LIMIT = 10


@dataclass(frozen=True)
class Dashboard:
    occupied_bins: int       # posições com saldo
    materials: int           # materiais distintos com saldo
    spread_materials: int    # materiais em 2+ posições do mesmo depósito
    spread_bins: int         # posições que guardam algum material espalhado
    moves: int               # retiradas (material saindo de uma posição) para juntar tudo
    freed_bins: int          # posições que ficam totalmente vazias depois de juntar
    distribution: list[tuple[str, int]]
    top: list[MaterialSpread]     # mais espalhados
    quick: list[MaterialSpread]   # menos retiradas e menor quantidade, sem misturar estoques
    by_depot: list[tuple[str, int]]  # retiradas por centro/depósito
    by_type: list[tuple[str, int]]   # retiradas por tipo de depósito

    @property
    def spread_share(self) -> float:
        return self.spread_materials / self.materials if self.materials else 0.0


class DashboardService:
    def __init__(self, consolidation: ConsolidationService) -> None:
        self.consolidation = consolidation

    def build(self, deposito: str = ALL, tipo_deposito: str = ALL) -> Dashboard:
        options = ScanOptions(deposito=deposito, tipo_deposito=tipo_deposito)
        contents: dict[tuple, set] = {}  # posição -> materiais com saldo nela
        materials: set[str] = set()
        for p in self.consolidation.lx02.positions:
            if not self.consolidation.accepts(p, options):
                continue
            key = norm_key(p.material)
            materials.add(key)
            contents.setdefault((p.centro, p.deposito, p.tipo_deposito, p.posicao), set()).add((key, p.um))

        spreads = self.consolidation.scan(options)  # já vem com os mais espalhados primeiro
        involved: set[tuple] = set()
        leaving: dict[tuple, set] = {}
        by_depot: Counter = Counter()
        by_type: Counter = Counter()
        for s in spreads:
            material = (norm_key(s.material), s.um)
            involved.update((s.centro, s.deposito, b.tipo_deposito, b.posicao) for b in s.bins)
            for b in s.sources:
                leaving.setdefault((s.centro, s.deposito, b.tipo_deposito, b.posicao), set()).add(material)
                by_depot[f"{s.centro}/{s.deposito}"] += 1
                by_type[b.tipo_deposito or "—"] += 1

        quick = sorted((s for s in spreads if not s.mixed),
                       key=lambda s: (len(s.sources), s.quantity_to_move, s.material))
        return Dashboard(
            occupied_bins=len(contents),
            materials=len(materials),
            spread_materials=len({norm_key(s.material) for s in spreads}),
            spread_bins=len(involved),
            moves=sum(len(s.sources) for s in spreads),
            freed_bins=sum(1 for bin_key, out in leaving.items() if contents[bin_key] <= out),
            distribution=[(name, sum(1 for s in spreads if low <= len(s.bins) <= high))
                          for name, low, high in RANGES],
            top=spreads[:TOP_LIMIT],
            quick=quick[:TOP_LIMIT],
            by_depot=by_depot.most_common(TOP_LIMIT),
            by_type=by_type.most_common(TOP_LIMIT),
        )
