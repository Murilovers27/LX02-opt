"""Página 1: carregamento da planilha LX02 com resumo em indicadores."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QVBoxLayout, QWidget

from lx02coleta.config import THEME as T
from lx02coleta.views.theme import button, card, clear_layout, label, num


class LoadTab(QWidget):
    def __init__(self, controller, on_continue):
        super().__init__()
        self.controller = controller
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(16)

        hero = card()
        inner = QHBoxLayout(hero)
        inner.setContentsMargins(24, 22, 24, 22)
        inner.setSpacing(18)
        text = QVBoxLayout()
        text.addWidget(label("Carregue a planilha LX02 atualizada", "h2"))
        text.addWidget(label("Exporte a transação LX02 do SAP em .xlsx ou .csv. "
                             "A base fica só na memória do app.", "muted", wrap=True))
        self.file_lbl = label("Nenhum arquivo selecionado", "muted", wrap=True)
        text.addWidget(self.file_lbl)
        inner.addLayout(text, 1)
        inner.addWidget(button("Selecionar arquivo", self._browse, icon_name="upload"),
                        0, Qt.AlignmentFlag.AlignVCenter)
        root.addWidget(hero)

        self.stats = QHBoxLayout()
        self.stats.setSpacing(12)
        root.addLayout(self.stats)

        footer = QHBoxLayout()
        self.centers = label("", "muted", wrap=True)
        footer.addWidget(self.centers, 1)
        self.continue_btn = button("Ir para a busca", on_continue, kind="blue", icon_name="arrow")
        self.continue_btn.setVisible(False)
        footer.addWidget(self.continue_btn)
        root.addLayout(footer)
        root.addStretch(1)

    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Selecionar planilha LX02", "",
            "Planilhas (*.xlsx *.xls *.xlsm *.csv *.txt);;Todos (*.*)")
        if path:
            self.controller.load_file(path)

    def show_summary(self, s: dict):
        self.file_lbl.setObjectName("ok")
        self.file_lbl.setText(f"✔ {s['arquivo']}")
        self.file_lbl.style().polish(self.file_lbl)  # reaplica o estilo após trocar o nome
        clear_layout(self.stats)
        cls = s["por_classe"]
        tiles = [("Posições na base", s["linhas"], T["blue"]),
                 ("Materiais distintos", s["materiais"], T["blue"]),
                 ("Estoque LIVRE", cls.get("LIVRE", 0), T["class_colors"]["LIVRE"][1]),
                 ("Estoque de OV", cls.get("OV", 0), T["class_colors"]["OV"][1]),
                 ("Estoque de PROJETO", cls.get("PROJETO", 0), T["primary"])]
        for title, value, color in tiles:
            self.stats.addWidget(self._tile(title, num(value), color), 1)
        self.centers.setText(f"Centros: {s['centros']}")
        self.continue_btn.setVisible(True)

    @staticmethod
    def _tile(title: str, value: str, color: str) -> QWidget:
        tile = card()
        box = QVBoxLayout(tile)
        box.setContentsMargins(14, 12, 14, 12)
        number = label(value)
        number.setStyleSheet(f"color: {color}; font-size: 24px; font-weight: 700;")
        box.addWidget(number)
        box.addWidget(label(title, "muted", wrap=True))
        return tile
