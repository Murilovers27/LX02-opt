"""Testes da varredura de materiais espalhados."""
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from lx02coleta.services.consolidation_service import SORT_LEAST_QTY, ConsolidationService, ScanOptions
from lx02coleta.services.lx02_service import LX02Service

# material, depósito, estoque especial, nº especial, lote, posição, disponível
ROWS = [
    ("596175", "1036", "", "", "A", "01-1-A1", 2),
    ("596175", "1036", "", "", "B", "01-1-A1", 3),   # mesma posição, outro lote
    ("596175", "1036", "", "", "", "02-1-A1", 10),
    ("596175", "1036", "E", "123", "", "03-1-A1", 1),
    ("596175", "1036", "", "", "", "04-1-A1", 0),    # sem saldo
    ("596175", "2000", "", "", "", "09-1-A1", 7),    # outro depósito
    ("700", "1036", "", "", "", "05-1-A1", 100),
    ("700", "1036", "", "", "", "06-1-A1", 200),
    ("800", "1036", "", "", "", "07-1-A1", 1),
]


class ConsolidationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name)
        path = self.folder / "lx02.xlsx"
        pd.DataFrame([{
            "Material": m, "Centro": "1036", "Depósito": d, "Estoque especial": e, "Nº estoque especial": n,
            "Lote": lote, "Texto breve de material": f"Item {m}", "Tipo de depósito": "001",
            "Posição no depósito": p, "Estoque disponível": q, "UM básica": "PEC",
            "Data da entrada de mercadorias": 45185} for m, d, e, n, lote, p, q in ROWS]).to_excel(path, index=False)
        lx02 = LX02Service()
        lx02.load(path)
        self.service = ConsolidationService(lx02)

    def tearDown(self):
        self.tmp.cleanup()

    def test_lists_spread_materials_most_positions_first(self):
        spreads = self.service.scan()
        self.assertEqual([(s.material, len(s.bins)) for s in spreads], [("596175", 3), ("700", 2)])

    def test_suggests_largest_balance_as_target(self):
        first = self.service.scan()[0]
        self.assertEqual(first.target.posicao, "02-1-A1")
        self.assertEqual(first.total, 16)
        self.assertEqual(first.quantity_to_move, 6)
        self.assertTrue(first.mixed)

    def test_separating_special_stock_does_not_mix(self):
        first = self.service.scan(ScanOptions(separate_special=True))[0]
        self.assertEqual(len(first.bins), 2)
        self.assertFalse(first.mixed)

    def test_filters_and_order(self):
        self.assertEqual(len(self.service.scan(ScanOptions(min_positions=3))), 1)
        self.assertEqual(self.service.scan(ScanOptions(material="0700"))[0].material, "700")
        self.assertEqual(self.service.scan(ScanOptions(deposito="1036/2000")), [])
        self.assertEqual(self.service.scan(ScanOptions(order=SORT_LEAST_QTY))[0].material, "596175")

    def test_exports_both_sheets(self):
        out = self.service.export(self.service.scan(), self.folder / "mapa.xlsx")
        sheets = pd.read_excel(out, sheet_name=None)
        self.assertEqual(len(sheets["Materiais"]), 2)
        self.assertEqual(len(sheets["Posicoes"]), 5)
        self.assertEqual((sheets["Posicoes"]["Ação"] == "MOVER").sum(), 3)


if __name__ == "__main__":
    unittest.main()
