"""Página do dashboard: visão geral da LX02 com foco nos materiais espalhados."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPainterPath
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QGridLayout, QHBoxLayout, QHeaderView, QScrollArea,
                               QTableWidget, QTableWidgetItem, QToolTip, QVBoxLayout, QWidget)

from lx02coleta.config import THEME as T
from lx02coleta.services.consolidation_service import ALL
from lx02coleta.views.theme import card, clear_layout, fmt, label, num, short

ROW_HEIGHT = 28
BAR_HEIGHT = 14


class BarChart(QWidget):
    """Barras horizontais de uma só cor (magnitude), com valor ao lado, dica ao passar o mouse e clique."""

    def __init__(self, on_click=None):
        super().__init__()
        self.rows: list[tuple[str, int, str, object]] = []  # rótulo, valor, dica, dado do clique
        self.on_click = on_click
        self.hover = -1
        self.setMouseTracking(True)

    def set_rows(self, rows) -> None:
        self.rows = list(rows)
        self.hover = -1
        self.setFixedHeight(max(1, len(self.rows)) * ROW_HEIGHT)
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.rows:
            painter.setPen(QColor(T["muted"]))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignVCenter, "Sem dados para mostrar")
            return
        metrics = QFontMetrics(self.font())
        label_w = min(int(self.width() * 0.45), max(metrics.horizontalAdvance(r[0]) for r in self.rows) + 14)
        value_w = max(metrics.horizontalAdvance(num(r[1])) for r in self.rows) + 14
        track = max(10, self.width() - label_w - value_w)
        biggest = max(r[1] for r in self.rows) or 1
        for i, (name, value, _tip, _data) in enumerate(self.rows):
            top = i * ROW_HEIGHT
            if i == self.hover:
                painter.fillRect(0, top, self.width(), ROW_HEIGHT, QColor(T["blue_soft"]))
            painter.setPen(QColor(T["text"]))
            painter.drawText(QRectF(0, top, label_w - 8, ROW_HEIGHT), Qt.AlignmentFlag.AlignVCenter,
                             metrics.elidedText(name, Qt.TextElideMode.ElideRight, label_w - 8))
            width = max(4.0, track * value / biggest) if value else 0.0
            if width:
                bar = QRectF(label_w, top + (ROW_HEIGHT - BAR_HEIGHT) / 2, width, BAR_HEIGHT)
                path = QPainterPath()
                path.setFillRule(Qt.FillRule.WindingFill)
                path.addRoundedRect(bar, 4, 4)
                path.addRect(QRectF(bar.left(), bar.top(), min(4.0, width), bar.height()))  # base reta
                painter.fillPath(path.simplified(), QColor(T["blue_dark"] if i == self.hover else T["blue"]))
            painter.setPen(QColor(T["text"]))
            painter.drawText(QRectF(label_w + width + 6, top, value_w, ROW_HEIGHT),
                             Qt.AlignmentFlag.AlignVCenter, num(value))

    def _row_at(self, y: float) -> int:
        row = int(y // ROW_HEIGHT)
        return row if 0 <= row < len(self.rows) else -1

    def mouseMoveEvent(self, event):
        row = self._row_at(event.position().y())
        if row != self.hover:
            self.hover = row
            clickable = row >= 0 and self.on_click and self.rows[row][3] is not None
            self.setCursor(Qt.CursorShape.PointingHandCursor if clickable else Qt.CursorShape.ArrowCursor)
            self.update()
        if row >= 0:
            QToolTip.showText(event.globalPosition().toPoint(), self.rows[row][2], self)

    def leaveEvent(self, _event):
        self.hover = -1
        self.update()

    def mouseReleaseEvent(self, event):
        row = self._row_at(event.position().y())
        if self.on_click and row >= 0 and self.rows[row][3] is not None:
            self.on_click(self.rows[row][3])


def _panel(title: str, subtitle: str, body: QWidget) -> QWidget:
    frame = card()
    box = QVBoxLayout(frame)
    box.setContentsMargins(16, 14, 16, 14)
    box.addWidget(label(title, "h2", wrap=True))
    box.addWidget(label(subtitle, "muted", wrap=True))
    box.addSpacing(6)
    box.addWidget(body)
    box.addStretch(1)
    return frame


class DashboardTab(QWidget):
    def __init__(self, controller, on_open_material):
        super().__init__()
        self.controller = controller
        self.on_open_material = on_open_material  # recebe um MaterialSpread
        self._quick_spreads = []
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)

        filters = QHBoxLayout()  # uma linha de filtros vale para todos os indicadores
        self.deposit = QComboBox()
        self.storage_type = QComboBox()
        for title, combo in (("CENTRO / DEPÓSITO", self.deposit), ("TIPO DE DEPÓSITO", self.storage_type)):
            filters.addWidget(label(title, "caption"))
            combo.setMinimumWidth(150)
            combo.currentIndexChanged.connect(lambda _i: self.refresh())
            filters.addWidget(combo)
            filters.addSpacing(14)
        filters.addStretch(1)
        root.addLayout(filters)

        body = QWidget()
        body.setObjectName("page")
        content = QVBoxLayout(body)
        content.setContentsMargins(0, 0, 6, 0)
        content.setSpacing(12)
        self.tiles = QHBoxLayout()
        self.tiles.setSpacing(12)
        content.addLayout(self.tiles)

        self.top = BarChart(lambda spread: self.on_open_material(spread))
        self.distribution = BarChart()
        self.by_depot = BarChart()
        self.by_type = BarChart()
        self.quick = self._build_quick()
        panels = (
            ("Materiais mais espalhados", "Número de posições · clique para ver o que mover", self.top),
            ("Ganhos rápidos", "Menos retiradas e menor quantidade, sem misturar estoques · clique para abrir",
             self.quick),
            ("Quão espalhados estão", "Quantidade de casos em cada faixa de posições", self.distribution),
            ("Retiradas por depósito", "Quantas retiradas de posição para juntar tudo", self.by_depot),
            ("Retiradas por tipo de depósito", "Em que áreas o trabalho está concentrado", self.by_type),
        )
        grid = QGridLayout()
        grid.setSpacing(12)
        for i, (title, subtitle, widget) in enumerate(panels):
            grid.addWidget(_panel(title, subtitle, widget), i // 2, i % 2)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        content.addLayout(grid)
        content.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(body)
        root.addWidget(scroll, 1)

    def _build_quick(self) -> QTableWidget:
        table = QTableWidget(0, 4)
        table.setHorizontalHeaderLabels(("Material", "Retiradas", "Quantidade", "Juntar em"))
        table.verticalHeader().setVisible(False)
        table.setShowGrid(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setCursor(Qt.CursorShape.PointingHandCursor)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        table.cellClicked.connect(lambda row, _c: self.on_open_material(self._quick_spreads[row]))
        return table

    # ---------- dados ----------
    def reset(self, deposits: list[str], storage_types: list[str]) -> None:
        for combo, values in ((self.deposit, deposits), (self.storage_type, storage_types)):
            combo.blockSignals(True)
            combo.clear()
            combo.addItems([ALL, *values])
            combo.blockSignals(False)
        self.refresh()

    def refresh(self) -> None:
        if self.controller.lx02.loaded:
            self.controller.load_dashboard(self.deposit.currentText() or ALL,
                                           self.storage_type.currentText() or ALL)

    def show_dashboard(self, d) -> None:
        clear_layout(self.tiles)
        tiles = (("MATERIAIS ESPALHADOS", d.spread_materials,
                  f"{d.spread_share:.0%} dos {num(d.materials)} materiais"),
                 ("POSIÇÕES ENVOLVIDAS", d.spread_bins, f"de {num(d.occupied_bins)} posições com saldo"),
                 ("RETIRADAS PARA JUNTAR", d.moves, "material saindo de uma posição"),
                 ("POSIÇÕES QUE FICAM VAZIAS", d.freed_bins, "sem outro material com saldo"))
        for title, value, note in tiles:
            self.tiles.addWidget(self._tile(title, num(value), note), 1)

        self.top.set_rows((s.material, len(s.bins),
                           f"{s.material} · {short(s.descricao, 50)}\n{len(s.bins)} posições em "
                           f"{s.centro}/{s.deposito}\nJuntar em {s.target.posicao}: mover "
                           f"{fmt(s.quantity_to_move)} {s.um}", s) for s in d.top)
        self.distribution.set_rows((name, count, f"{num(count)} caso(s) com {name}", None)
                                   for name, count in d.distribution)
        for chart, rows in ((self.by_depot, d.by_depot), (self.by_type, d.by_type)):
            chart.set_rows((name, count, f"{name}: {num(count)} retirada(s)", None) for name, count in rows)
        self._fill_quick(d.quick)

    def _fill_quick(self, spreads) -> None:
        self._quick_spreads = list(spreads)
        self.quick.setRowCount(len(spreads))
        for row, s in enumerate(spreads):
            values = (s.material, str(len(s.sources)), f"{fmt(s.quantity_to_move)} {s.um}", s.target.posicao)
            for col, value in enumerate(values):
                cell = QTableWidgetItem(value)
                cell.setToolTip(f"{s.descricao}\nDe: {', '.join(b.posicao for b in s.sources)}")
                self.quick.setItem(row, col, cell)
        self.quick.setFixedHeight(42 + max(1, len(spreads)) * self.quick.verticalHeader().defaultSectionSize())

    @staticmethod
    def _tile(title: str, value: str, note: str) -> QWidget:
        tile = card()
        box = QVBoxLayout(tile)
        box.setContentsMargins(14, 12, 14, 12)
        box.addWidget(label(title, "caption", wrap=True))
        number = label(value)
        number.setStyleSheet("font-size: 28px; font-weight: 700;")
        box.addWidget(number)
        box.addWidget(label(note, "muted", wrap=True))
        box.addStretch(1)
        return tile
