"""Página 4: materiais espalhados em várias posições e o que mover para juntá-los."""
from datetime import date

from PySide6.QtCore import QTimer
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QGridLayout, QHBoxLayout, QLineEdit, QSpinBox,
                               QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from lx02coleta.config import CLASS_FILTER_OPTIONS
from lx02coleta.config import THEME as T
from lx02coleta.services.consolidation_service import ALL, SORT_OPTIONS, ScanOptions
from lx02coleta.views.theme import button, card, fmt, label, num

COLUMNS = ("Material / Posição", "Situação", "Quantidade", "O que fazer", "Estoques", "Depósito / Tipo",
           "Descrição / Nº especial · Lote")
COLUMN_WIDTHS = (170, 140, 105, 225, 130, 125, 280)


class ConsolidationTab(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)
        root.addWidget(self._build_filters())

        self.headline = label("", "h2", wrap=True)
        root.addWidget(self.headline)
        self.detail = label("", "muted", wrap=True)
        root.addWidget(self.detail)

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(COLUMNS)
        self.tree.setIndentation(18)
        self.tree.setUniformRowHeights(True)  # listas grandes rolam sem engasgar
        for col, width in enumerate(COLUMN_WIDTHS):
            self.tree.setColumnWidth(col, width)
        root.addWidget(self.tree, 1)

    def _build_filters(self) -> QWidget:
        panel = card()
        grid = QGridLayout(panel)
        grid.setContentsMargins(14, 10, 14, 12)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(4)

        self.material = QLineEdit()
        self.material.setPlaceholderText("Todos")
        self.deposit = QComboBox()
        self.storage_type = QComboBox()
        self.classe = QComboBox()
        self.classe.addItems(CLASS_FILTER_OPTIONS)
        self.minimum = QSpinBox()
        self.minimum.setRange(2, 999)
        self.order = QComboBox()
        self.order.addItems(SORT_OPTIONS)
        fields = (("MATERIAL", self.material), ("CENTRO / DEPÓSITO", self.deposit),
                  ("TIPO DE DEPÓSITO", self.storage_type), ("CLASSE", self.classe),
                  ("MÍN. DE POSIÇÕES", self.minimum), ("ORDENAR POR", self.order))
        for col, (title, widget) in enumerate(fields):
            grid.addWidget(label(title, "caption"), 0, col)
            grid.addWidget(widget, 1, col)
            grid.setColumnStretch(col, 1)

        bottom = QHBoxLayout()
        self.separate = QCheckBox("Não misturar estoques (separar por classe e nº especial)")
        bottom.addWidget(self.separate)
        bottom.addStretch(1)
        bottom.addWidget(button("Expandir tudo", lambda: self.tree.expandAll(), kind="ghost"))
        bottom.addWidget(button("Recolher", lambda: self.tree.collapseAll(), kind="ghost"))
        bottom.addWidget(button("Exportar Excel", self._export, icon_name="upload"))
        grid.addLayout(bottom, 2, 0, 1, len(fields))

        self._typing = QTimer(self)  # espera a digitação parar antes de varrer de novo
        self._typing.setSingleShot(True)
        self._typing.setInterval(350)
        self._typing.timeout.connect(self.scan)
        self.material.textChanged.connect(lambda _t: self._typing.start())
        for combo in (self.deposit, self.storage_type, self.classe, self.order):
            combo.currentIndexChanged.connect(lambda _i: self.scan())
        self.minimum.valueChanged.connect(lambda _v: self.scan())
        self.separate.toggled.connect(lambda _c: self.scan())
        return panel

    def reset(self, deposits: list[str], storage_types: list[str]) -> None:
        """Nova base: atualiza as opções dos filtros e refaz a varredura."""
        for combo, values in ((self.deposit, deposits), (self.storage_type, storage_types)):
            combo.blockSignals(True)
            combo.clear()
            combo.addItems([ALL, *values])
            combo.blockSignals(False)
        self.scan()

    def focus_material(self, material: str, deposit: str) -> None:
        """Filtra por um material (vindo do dashboard) e já o mostra expandido."""
        widgets = (self.material, self.deposit, self.storage_type, self.classe, self.minimum, self.separate)
        for w in widgets:
            w.blockSignals(True)
        self.material.setText(material)
        self.deposit.setCurrentText(deposit)
        self.storage_type.setCurrentIndex(0)
        self.classe.setCurrentIndex(0)
        self.minimum.setValue(2)
        self.separate.setChecked(False)
        for w in widgets:
            w.blockSignals(False)
        self._typing.stop()
        self.scan()
        self.tree.expandAll()

    def options(self) -> ScanOptions:
        return ScanOptions(material=self.material.text(), deposito=self.deposit.currentText() or ALL,
                           tipo_deposito=self.storage_type.currentText() or ALL,
                           classe=self.classe.currentText(), min_positions=self.minimum.value(),
                           separate_special=self.separate.isChecked(), order=self.order.currentText())

    def scan(self) -> None:
        if self.controller.lx02.loaded:
            self.controller.scan_positions(self.options())

    def show_spreads(self, spreads) -> None:
        if spreads:
            top = max(spreads, key=lambda s: len(s.bins))
            moves = sum(len(s.sources) for s in spreads)
            self.headline.setText(f"{num(len(spreads))} caso(s) de material espalhado · "
                                  f"{num(moves)} retirada(s) de posição para juntar")
            self.detail.setText(f"Maior caso: material {top.material} está em {len(top.bins)} posições diferentes. "
                                "Destino sugerido = posição com maior saldo; confira se o material cabe nela.")
        else:
            self.headline.setText("Nenhum material espalhado com esses filtros.")
            self.detail.setText("")
        self.tree.setUpdatesEnabled(False)
        self.tree.clear()
        self.tree.addTopLevelItems([self._group(s) for s in spreads])
        self.tree.setUpdatesEnabled(True)

    def _group(self, s) -> QTreeWidgetItem:
        action = f"Juntar em {s.target.posicao} · mover {fmt(s.quantity_to_move)} {s.um}"
        classes = s.classes + (" ⚠ mistura" if s.mixed else "")
        group = QTreeWidgetItem([s.material, f"em {len(s.bins)} posições", f"{fmt(s.total)} {s.um}", action,
                                 classes, f"{s.centro}/{s.deposito}", s.descricao])
        bold = QFont(self.tree.font())
        bold.setBold(True)
        for col in (0, 1):
            group.setFont(col, bold)
        group.setForeground(1, QBrush(QColor(T["primary"])))
        for col in range(len(COLUMNS)):
            group.setBackground(col, QBrush(QColor(T["blue_soft"])))
            group.setToolTip(col, group.text(col))
        if s.mixed:
            group.setToolTip(4, "Há classes ou números especiais diferentes: confira antes de juntar.")
        for b in s.bins:
            keep = b is s.target
            child = QTreeWidgetItem(group, [b.posicao, "destino" if keep else "mover",
                                            f"{fmt(b.quantity)} {s.um}",
                                            "Manter aqui (maior saldo)" if keep else f"Mover → {s.target.posicao}",
                                            b.classes, f"Tp {b.tipo_deposito}", b.details or "—"])
            child.setForeground(1, QBrush(QColor("#1E7B3A" if keep else T["primary"])))
            for col in range(len(COLUMNS)):
                child.setToolTip(col, child.text(col))
        return group

    def _export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Salvar mapa de consolidação", f"Consolidacao_{date.today():%Y-%m-%d}.xlsx", "Excel (*.xlsx)")
        if path:
            self.controller.export_consolidation(path)
