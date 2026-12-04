"""Testes dos indicadores do dashboard."""
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from lx02coleta.services.consolidation_service import ConsolidationService
from lx02coleta.services.dashboard_service import DashboardService
from lx02coleta.services.lx02_service import LX02Service

# material, depósito, posição, disponível
ROWS = [
    ("A", "1036", "01-1-A1", 10),  # destino de A
    ("A", "1036", "02-1-A1", 1),   # sai e a posição fica vazia
    ("A", "1036", "03-1-A1", 2),   # sai, mas a posição continua com C
    ("C", "1036", "03-1-A1", 5),
    ("B", "2000", "04-1-A1", 8),
    ("B", "2000", "05-1-A1", 3),
]


class DashboardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        path = Path(self.tmp.name) / "lx02.xlsx"
        pd.DataFrame([{
            "Material": m, "Centro": "1036", "Depósito": d, "Texto breve de material": f"Item {m}",
            "Tipo de depósito": "001", "Posição no depósito": p, "Estoque disponível": q, "UM básica": "PEC",
            "Data da entrada de mercadorias": 45185} for m, d, p, q in ROWS]).to_excel(path, index=False)
        lx02 = LX02Service()
        lx02.load(path)
        self.service = DashboardService(ConsolidationService(lx02))

    def tearDown(self):
        self.tmp.cleanup()

    def test_totals(self):
        d = self.service.build()
        self.assertEqual((d.occupied_bins, d.materials, d.spread_materials, d.spread_bins), (5, 3, 2, 5))
        self.assertAlmostEqual(d.spread_share, 2 / 3)

    def test_only_fully_emptied_positions_count_as_freed(self):
        d = self.service.build()
        self.assertEqual(d.moves, 3)
        self.assertEqual(d.freed_bins, 2)  # 02-1-A1 e 05-1-A1; 03-1-A1 ainda tem C

    def test_breakdowns(self):
        d = self.service.build()
        self.assertEqual(dict(d.distribution)["2 posições"], 1)
        self.assertEqual(dict(d.distribution)["3 posições"], 1)
        self.assertEqual(d.by_depot, [("1036/1036", 2), ("1036/2000", 1)])
        self.assertEqual([s.material for s in d.top], ["A", "B"])
        self.assertEqual([s.material for s in d.quick], ["B", "A"])

    def test_depot_filter(self):
        d = self.service.build(deposito="1036/2000")
        self.assertEqual((d.materials, d.spread_materials, d.moves), (1, 1, 1))


if __name__ == "__main__":
    unittest.main()
