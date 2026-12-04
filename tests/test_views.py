"""Fluxo das telas PySide6 (sem abrir janela): carregar, buscar, montar ticket e exportar."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402

from lx02coleta.controllers.app_controller import AppController  # noqa: E402
from lx02coleta.main import create_app  # noqa: E402
from lx02coleta.services.protocol_service import ProtocolService  # noqa: E402
from lx02coleta.views.main_window import MainWindow  # noqa: E402
from tests.test_services import make_file  # noqa: E402


class ViewsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name)
        self.controller = AppController()
        self.controller.tickets.protocols = ProtocolService(self.folder / "protocolo.json")
        self.window = MainWindow(self.controller)
        self.errors = []
        self.window.error = self.errors.append
        self.search = self.window.search_tab
        self.ticket = self.window.ticket_tab

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()
        self.tmp.cleanup()

    def load_and_search(self):
        self.controller.load_file(str(make_file(self.folder)))
        self.window.show_page("busca")
        self.search.paste_block("1000\t1036\n9999", 0, 0)
        self.search._search()

    def add_all(self):
        self.load_and_search()
        self.search.select_all()
        self.search._add_selected()

    def test_search_page_requires_loaded_base(self):
        self.window.show_page("busca")
        self.assertEqual(self.window.current, "base")
        self.assertTrue(self.window.nav["base"].isChecked())
        self.assertEqual(len(self.errors), 1)

    def test_paste_fills_grid_and_search_groups_results(self):
        self.load_and_search()
        self.assertEqual(self.search.rows[0][1].text(), "1036")
        self.assertEqual(self.search.tree.topLevelItemCount(), 2)
        self.assertEqual(self.search.tree.topLevelItem(0).childCount(), 3)
        self.assertEqual(self.search.tree.topLevelItem(1).childCount(), 0)

    def test_group_checkbox_selects_all_positions(self):
        self.load_and_search()
        self.search.tree.topLevelItem(0).setCheckState(0, Qt.CheckState.Checked)
        self.assertEqual(len(self.search.selected_ids()), 3)
        self.assertEqual(self.search.add_btn.text(), "Adicionar ao ticket (3)")

    def test_added_positions_are_locked_until_removed(self):
        self.add_all()
        self.assertEqual(self.ticket.table.rowCount(), 3)
        self.assertEqual(self.search.selected_ids(), [])
        self.assertFalse(self.search.add_btn.isEnabled())
        self.controller.remove_items([self.controller.tickets.ticket.items[0].position.row_id])
        self.search.select_all()
        self.assertEqual(len(self.search.selected_ids()), 1)

    def test_editing_quantity_updates_ticket(self):
        self.add_all()
        field = self.ticket.table.cellWidget(0, 7).layout().itemAt(0).widget()
        field.setText("1")
        field.setModified(True)
        field.editingFinished.emit()
        self.app.processEvents()
        self.assertEqual(self.controller.tickets.route_items()[0].quantidade, 1)
        self.assertEqual(self.errors, [])

    def test_loading_base_scans_spread_materials(self):
        self.controller.load_file(str(make_file(self.folder)))
        self.window.show_page("consolidar")
        tab = self.window.consolidation_tab
        self.assertEqual(self.window.current, "consolidar")
        self.assertEqual(tab.tree.topLevelItemCount(), 1)
        self.assertEqual(tab.tree.topLevelItem(0).text(1), "em 3 posições")
        tab.separate.setChecked(True)
        self.assertEqual(tab.tree.topLevelItemCount(), 0)

    def test_dashboard_fills_and_opens_material(self):
        self.controller.load_file(str(make_file(self.folder)))
        self.window.show_page("dashboard")
        dashboard = self.window.dashboard_tab
        self.assertEqual(len(dashboard.top.rows), 1)
        dashboard.on_open_material(dashboard.top.rows[0][3])
        self.assertEqual(self.window.current, "consolidar")
        self.assertEqual(self.window.consolidation_tab.material.text(), "1000")
        self.assertEqual(self.window.consolidation_tab.tree.topLevelItemCount(), 1)

    def test_export_generates_pdf(self):
        self.add_all()
        self.ticket.dest.setText("Projeto X")
        self.ticket.execu.setText("Executor")
        out = self.folder / "ticket.pdf"
        with mock.patch("os.startfile", create=True):
            self.controller.export_pdf(self.ticket.header_data(), str(out))
        self.assertTrue(out.exists())
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
