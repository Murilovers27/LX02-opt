"""Janela principal: barra lateral azul + cabeçalho + páginas (Base, Busca, Ticket)."""
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFrame, QHBoxLayout, QMainWindow, QMessageBox,
                               QPushButton, QStackedWidget, QVBoxLayout, QWidget)

from lx02coleta.config import APP_NAME, APP_VERSION
from lx02coleta.config import THEME as T
from lx02coleta.views.consolidation_tab import ConsolidationTab
from lx02coleta.views.dashboard_tab import DashboardTab
from lx02coleta.views.load_tab import LoadTab
from lx02coleta.views.search_tab import SearchTab
from lx02coleta.views.theme import accent, icon, label, num, short
from lx02coleta.views.ticket_tab import TicketTab

PAGES = {
    "base": ("upload", "Base LX02", "Carregar base", "Selecione a exportação LX02 mais recente do SAP"),
    "dashboard": ("dashboard", "Dashboard", "Visão geral do estoque",
                  "Quanto o estoque está espalhado e por onde começar"),
    "busca": ("search", "Busca de itens", "Buscar itens", "Informe até 20 linhas e escolha as posições de coleta"),
    "ticket": ("receipt", "Ticket", "Ticket de coleta", "Confira a rota, ajuste quantidades e gere o PDF"),
    "consolidar": ("merge", "Consolidação", "Juntar posições",
                   "Materiais espalhados pelo estoque: por onde começar e o que mover"),
}
NEEDS_BASE = ("dashboard", "busca", "consolidar")
SIDEBAR_WIDTH = 210


class MainWindow(QMainWindow):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.setWindowTitle(f"{APP_NAME} {APP_VERSION}")

        root = QWidget()
        root.setObjectName("page")
        row = QHBoxLayout(root)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(self._build_sidebar())

        content = QVBoxLayout()
        content.setContentsMargins(22, 16, 22, 10)
        content.setSpacing(6)
        self.page_title = label("", "h1")
        self.page_sub = label("", "muted")
        content.addWidget(self.page_title)
        content.addWidget(accent(52))
        content.addWidget(self.page_sub)
        content.addSpacing(8)

        self.load_tab = LoadTab(controller, on_continue=lambda: self.show_page("busca"))
        self.search_tab = SearchTab(controller)
        self.ticket_tab = TicketTab(controller)
        self.consolidation_tab = ConsolidationTab(controller)
        self.dashboard_tab = DashboardTab(controller, on_open_material=self.open_consolidation)
        self.pages = {"base": self.load_tab, "dashboard": self.dashboard_tab, "busca": self.search_tab,
                      "ticket": self.ticket_tab, "consolidar": self.consolidation_tab}
        self.stack = QStackedWidget()
        for page in self.pages.values():
            self.stack.addWidget(page)
        content.addWidget(self.stack, 1)

        self.status = label("Carregue a planilha LX02 para começar.", "muted", wrap=True)
        content.addWidget(self.status)
        row.addLayout(content, 1)
        self.setCentralWidget(root)
        self._fit_to_screen()

        self.current = None
        controller.bind_view(self)
        controller.new_ticket()
        self.show_page("base")

    def _fit_to_screen(self):
        """Tamanho inicial e mínimo nunca maiores que a área útil (o Qt já trata o zoom do Windows)."""
        area = QGuiApplication.primaryScreen().availableGeometry()
        self.setMinimumSize(min(900, area.width() - 20), min(540, area.height() - 40))
        self.resize(min(1400, area.width() - 40), min(820, area.height() - 60))

    def _build_sidebar(self) -> QFrame:
        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(SIDEBAR_WIDTH)
        box = QVBoxLayout(side)
        box.setContentsMargins(12, 22, 12, 16)
        box.setSpacing(4)
        box.addWidget(label("LX02", "brand"))
        box.addWidget(accent(46))
        box.addWidget(label("Coleta & Transferência"))
        box.addSpacing(22)

        self.nav: dict[str, QPushButton] = {}
        group = QButtonGroup(self)
        for key, (_, name, *_rest) in PAGES.items():
            b = QPushButton(f"  {name}")
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setIconSize(QSize(17, 17))
            b.clicked.connect(lambda _checked=False, k=key: self.show_page(k))
            group.addButton(b)
            box.addWidget(b)
            self.nav[key] = b
        box.addStretch(1)
        self.base_info = label("Nenhuma base carregada", wrap=True)
        box.addWidget(self.base_info)
        box.addWidget(label(f"v{APP_VERSION}"))
        return side

    def show_page(self, key):
        if key in NEEDS_BASE and not self.controller.lx02.loaded:
            self._mark_nav(self.current)
            self.error("Carregue uma planilha LX02 primeiro.")
            return
        self.current = key
        _, _, title, sub = PAGES[key]
        self.page_title.setText(title)
        self.page_sub.setText(sub)
        self.stack.setCurrentWidget(self.pages[key])  # as páginas já estão montadas: troca imediata
        self._mark_nav(key)

    def _mark_nav(self, active):
        for key, b in self.nav.items():
            b.setChecked(key == active)
            b.setIcon(icon(PAGES[key][0], T["blue"] if key == active else "#FFFFFF"))

    # ----- interface usada pelo controller -----
    def set_busy(self, busy: bool):
        if busy:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            QApplication.processEvents()
        else:
            QApplication.restoreOverrideCursor()

    def error(self, msg: str):
        QMessageBox.critical(self, APP_NAME, msg)

    def info_status(self, msg: str):
        self.status.setText(msg)

    def show_base_summary(self, summary: dict):
        self.load_tab.show_summary(summary)
        self.base_info.setText(f"● Base carregada\n{short(summary['arquivo'], 26)}\n"
                               f"{num(summary['linhas'])} posições")
        self.status.setText(f"Base carregada: {summary['arquivo']} ({summary['linhas']} linhas).")
        filters = self.controller.consolidation_filters()
        self.consolidation_tab.reset(*filters)  # varredura automática
        self.dashboard_tab.reset(*filters)

    def show_dashboard(self, data):
        self.dashboard_tab.show_dashboard(data)

    def open_consolidation(self, spread):
        """Abre a consolidação já mostrando o material escolhido no dashboard."""
        self.consolidation_tab.focus_material(spread.material, f"{spread.centro}/{spread.deposito}")
        self.show_page("consolidar")

    def show_consolidation(self, spreads):
        self.consolidation_tab.show_spreads(spreads)

    def show_search_results(self, results):
        self.search_tab.show_results(results)

    def show_ticket(self, numero, items):
        self.ticket_tab.show_ticket(numero, items)
        self.search_tab.set_ticket_ids(i.position.row_id for i in items)
        self.nav["ticket"].setText("  Ticket" + (f"   ({len(items)})" if items else ""))
