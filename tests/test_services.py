"""Testes dos services com dados sintéticos (rodar: python -m unittest discover tests)."""
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from lx02coleta.models.entities import SearchCriteria, TicketHeader
from lx02coleta.services.lx02_service import LX02Service
from lx02coleta.services.normalize import norm_key
from lx02coleta.services.pdf_service import PdfService
from lx02coleta.services.protocol_service import ProtocolService
from lx02coleta.services.search_service import SearchService
from lx02coleta.services.ticket_service import TicketError, TicketService

ROWS = [
    # material, centro, dep, esp, num_esp, posição, disp
    ("1000", "1036", "1036", "", "", "04-1-A1", 4),
    ("1000", "1036", "1036", "E", "0000123456000010", "01-4-G4", 2),
    ("1000", "1036", "1036", "Q", "P-00001.01", "10-2-B1", 3),
    ("1000", "2000", "2000", "", "", "02-1-A1", 9),
    ("2000", "1036", "1036", "", "", "01-1-A1", 1),
]


def make_file(folder: Path) -> Path:
    df = pd.DataFrame([{
        "Material": m, "Centro": c, "Depósito": d, "Tipo de estoque": "", "Lote": "",
        "Estoque especial": e, "Nº estoque especial": n, "Texto breve de material": f"Item {m}",
        "Tipo de depósito": "001", "Posição no depósito": p, "Estoque disponível": q,
        "UM básica": "PEC", "Data da entrada de mercadorias": 45185} for m, c, d, e, n, p, q in ROWS])
    path = folder / "lx02.xlsx"
    df.to_excel(path, index=False)
    return path


class ServicesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.lx02 = LX02Service()
        self.lx02.load(make_file(Path(self.tmp.name)))
        self.search = SearchService(self.lx02)

    def tearDown(self):
        self.tmp.cleanup()

    def test_norm_key(self):
        self.assertEqual(norm_key("0000123456000010"), "123456000010")
        self.assertEqual(norm_key(" 8353.0 "), "8353")

    def test_material_returns_all_positions_route_sorted(self):
        [r] = self.search.search([SearchCriteria(material="1000", centro="1036")])
        self.assertEqual([p.posicao for p in r.positions], ["01-4-G4", "04-1-A1", "10-2-B1"])

    def test_class_and_special_number_filters(self):
        free, ov, proj = self.search.search([
            SearchCriteria(material="1000", classe="LIVRE"),
            SearchCriteria(material="1000", num_especial="123456000010"),
            SearchCriteria(material="1000", classe="PROJETO")])
        self.assertEqual(len(free.positions), 2)
        self.assertEqual(ov.positions[0].classe, "OV")
        self.assertEqual(proj.positions[0].num_especial, "P-00001.01")

    def test_not_found_and_excel_serial_date(self):
        found, missing = self.search.search([SearchCriteria(material="2000"), SearchCriteria(material="999")])
        self.assertFalse(missing.found)
        self.assertEqual(str(found.positions[0].data_entrada), "2023-09-16")

    def test_ticket_quantity_rules_and_pdf(self):
        [r] = self.search.search([SearchCriteria(material="1000")])
        t = TicketService()
        for p in r.positions:
            t.add(p)
        t.add(r.positions[0])  # não duplica
        self.assertEqual(len(t.ticket.items), 4)
        with self.assertRaises(TicketError):
            t.set_quantity(r.positions[0].row_id, 999)
        t.set_quantity(r.positions[0].row_id, 1)
        with self.assertRaises(TicketError):
            t.validate_for_export()  # cabeçalho vazio
        t.set_header(TicketHeader(destinatario="Projeto X", executor="Fulano"))
        t.validate_for_export()
        out = PdfService().export(t.ticket, t.route_items(), Path(self.tmp.name) / "t.pdf")
        self.assertGreater(out.stat().st_size, 1000)

    def test_protocol_sequence_starts_at_0001(self):
        ps = ProtocolService(Path(self.tmp.name) / "protocolo.json")
        self.assertEqual(ps.peek(), "0001")
        self.assertEqual(ps.next(), "0001")
        self.assertEqual(ps.next(), "0002")
        self.assertEqual(ProtocolService(ps.path).peek(), "0003")  # persiste entre execuções


if __name__ == "__main__":
    unittest.main()
