"""Página 2: grade de até 20 linhas + resultados agrupados (um grupo por linha buscada)."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont, QKeySequence
from PySide6.QtWidgets import (QApplication, QComboBox, QGridLayout, QHBoxLayout, QHeaderView, QLineEdit,
                               QScrollArea, QSplitter, QTreeWidget, QTreeWidgetItem, QTreeWidgetItemIterator,
                               QVBoxLayout, QWidget)

from lx02coleta.config import CLASS_FILTER_OPTIONS, MAX_SEARCH_ROWS
from lx02coleta.config import THEME as T
from lx02coleta.models.entities import SearchCriteria
from lx02coleta.views.theme import button, card, fmt, label

# título, largura mínima do campo
FIELDS = (("Material", 90), ("Centro", 44), ("Depósito", 54), ("Nº especial", 88))
FIELD_STRETCH = (4, 2, 2, 4)

COLUMNS = ("Posição", "Classe", "Disponível", "Nº especial / Lote", "Tipo · Centro/Dep", "Entrada")
COLUMN_WIDTHS = (190, 95, 105, 210, 135, 90)

ROW_ID = Qt.ItemDataRole.UserRole


class GridEdit(QLineEdit):
    """Campo da grade: colar várias linhas/colunas do Excel preenche a grade a partir dele."""

    def __init__(self, tab, row: int, col: int):
        super().__init__()
        self.tab, self.row, self.col = tab, row, col

    def keyPressEvent(self, event):
        if event.matches(QKeySequence.StandardKey.Paste):
            text = QApplication.clipboard().text()
            if "\t" in text or len(text.strip().splitlines()) > 1:
                self.tab.paste_block(text, self.row, self.col)
                return
        super().keyPressEvent(event)


class SearchTab(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.rows: list[list] = []
        self.results = []
        self.in_ticket: set[int] = set()

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        splitter = QSplitter(Qt.Orientation.Horizontal)  # o usuário pode arrastar a divisória
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(14)
        splitter.addWidget(self._build_input())
        splitter.addWidget(self._build_results())
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 3)
        splitter.setSizes([480, 720])
        root.addWidget(splitter)

    # ================= grade de entrada =================
    def _build_input(self) -> QWidget:
        panel = card()
        panel.setMinimumWidth(480)
        box = QVBoxLayout(panel)
        box.setContentsMargins(14, 14, 14, 14)
        box.setSpacing(8)
        box.addWidget(label("Itens para buscar", "h2"))
        box.addWidget(label(f"Até {MAX_SEARCH_ROWS} linhas · Material obrigatório · vazio = qualquer valor",
                            "muted", wrap=True))
        tools = QHBoxLayout()
        tools.addWidget(button("Colar do Excel", lambda: self.paste_block(QApplication.clipboard().text(), 0, 0),
                               kind="ghost", icon_name="paste"))
        tools.addWidget(button("Limpar", self.clear_inputs, kind="ghost", icon_name="clear"))
        tools.addStretch(1)
        box.addLayout(tools)

        inner = QWidget()
        inner.setObjectName("grid")
        grid = QGridLayout(inner)
        grid.setContentsMargins(0, 0, 6, 0)
        grid.setHorizontalSpacing(5)
        grid.setVerticalSpacing(5)
        for col, title in enumerate(("#", *(name for name, _ in FIELDS), "Classe")):
            grid.addWidget(label(title, "caption"), 0, col)
        for r in range(MAX_SEARCH_ROWS):
            grid.addWidget(label(f"{r + 1:02d}", "caption"), r + 1, 0)
            widgets = []
            for col, (_, width) in enumerate(FIELDS):
                edit = GridEdit(self, r, col)
                edit.setMinimumWidth(width)
                edit.returnPressed.connect(self._search)
                grid.addWidget(edit, r + 1, col + 1)
                widgets.append(edit)
            combo = QComboBox()
            combo.addItems(CLASS_FILTER_OPTIONS)
            grid.addWidget(combo, r + 1, len(FIELDS) + 1)
            widgets.append(combo)
            self.rows.append(widgets)
        for col, stretch in enumerate(FIELD_STRETCH, start=1):
            grid.setColumnStretch(col, stretch)
        grid.setRowStretch(MAX_SEARCH_ROWS + 1, 1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(inner)
        box.addWidget(scroll, 1)
        box.addWidget(button("Buscar itens", self._search, icon_name="search"))
        return panel

    def paste_block(self, text: str, start_row: int, start_col: int) -> None:
        lines = [ln for ln in text.replace("\r", "").split("\n") if ln.strip()]
        for i, line in enumerate(lines):
            r = start_row + i
            if r >= MAX_SEARCH_ROWS:
                break
            for j, value in enumerate(line.split("\t")):
                c = start_col + j
                if c >= len(FIELDS):
                    break
                self.rows[r][c].setText(value.strip())

    def clear_inputs(self):
        for widgets in self.rows:
            for edit in widgets[:-1]:
                edit.clear()
            widgets[-1].setCurrentIndex(0)

    def criteria(self) -> list[SearchCriteria]:
        return [SearchCriteria(material=w[0].text(), centro=w[1].text(), deposito=w[2].text(),
                               num_especial=w[3].text(), classe=w[4].currentText()) for w in self.rows]

    def _search(self):
        self.controller.search(self.criteria())

    # ================= resultados =================
    def _build_results(self) -> QWidget:
        panel = QWidget()
        panel.setMinimumWidth(420)
        box = QVBoxLayout(panel)
        box.setContentsMargins(0, 0, 0, 0)

        top = QHBoxLayout()
        top.addWidget(label("Resultados", "h2"))
        top.addStretch(1)
        top.addWidget(button("Selecionar tudo", self.select_all, kind="ghost", icon_name="check"))
        self.add_btn = button("Adicionar ao ticket", self._add_selected, kind="blue", icon_name="add")
        self.add_btn.setEnabled(False)
        top.addWidget(self.add_btn)
        box.addLayout(top)
        self.summary = label("Preencha as linhas ao lado e clique em Buscar itens.", "muted", wrap=True)
        box.addWidget(self.summary)

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(COLUMNS)
        self.tree.setRootIsDecorated(True)
        self.tree.setIndentation(18)
        header = self.tree.header()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        for col, width in enumerate(COLUMN_WIDTHS):
            self.tree.setColumnWidth(col, width)
        self.tree.itemChanged.connect(lambda *_: self._update_count())
        self.tree.itemClicked.connect(self._row_clicked)
        self.tree.itemPressed.connect(self._remember_state)
        self._pressed_state = None
        box.addWidget(self.tree, 1)
        return panel

    def show_results(self, results):
        self.results = results
        missing = sum(1 for r in results if not r.found)
        npos = sum(len(r.positions) for r in results)
        self.summary.setText(f"{len(results) - missing} encontrado(s) · {missing} não encontrado(s) · "
                             f"{npos} posição(ões)")
        self._render()

    def _render(self):
        scroll = self.tree.verticalScrollBar().value()
        self.tree.setUpdatesEnabled(False)  # monta tudo e pinta uma vez só
        self.tree.blockSignals(True)
        self.tree.clear()
        for res in self.results:
            self._add_group(res)
        self.tree.blockSignals(False)
        self.tree.setUpdatesEnabled(True)
        self.tree.verticalScrollBar().setValue(scroll)
        self._update_count()

    def _add_group(self, res):
        group = QTreeWidgetItem(self.tree)
        bold = QFont(self.tree.font())
        bold.setBold(True)
        group.setFont(0, bold)
        if res.found:
            first = res.positions[0]
            text = (f"LINHA {res.index}  ·  {first.material}  ·  total {fmt(res.total)} {first.um} "
                    f"em {len(res.positions)} posição(ões)  ·  {first.descricao}")
            background, color = T["blue_soft"], T["blue"]
        else:
            text = f"LINHA {res.index}  ·  {res.criteria.label()}  ·  não encontrado na LX02"
            background, color = "#FDECEA", T["primary"]
        group.setText(0, text)
        group.setToolTip(0, f"{text}\nFiltro: {res.criteria.label()}")
        for col in range(len(COLUMNS)):
            group.setBackground(col, QBrush(QColor(background)))
        group.setForeground(0, QBrush(QColor(color)))
        group.setFirstColumnSpanned(True)

        selectable = False
        for p in res.positions:
            selectable |= self._add_position(group, p, bold)
        if selectable:
            group.setFlags(group.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsAutoTristate)
        group.setExpanded(True)

    def _add_position(self, group, p, bold) -> bool:
        taken = p.row_id in self.in_ticket
        info = p.num_especial or "—"
        if p.lote:
            info += f" · Lote {p.lote}"
        entrada = p.data_entrada.strftime("%d/%m/%Y") if p.data_entrada else "—"
        item = QTreeWidgetItem(group, [p.posicao + ("   (no ticket)" if taken else ""), p.classe,
                                       f"{fmt(p.disponivel)} {p.um}", info,
                                       f"{p.tipo_deposito} · {p.centro}/{p.deposito}", entrada])
        item.setData(0, ROW_ID, p.row_id)
        item.setFont(0, bold)
        item.setFont(2, bold)
        item.setForeground(2, QBrush(QColor(T["blue"])))
        bg, fg = T["class_colors"].get(p.classe, (T["grey"], T["muted"]))
        item.setBackground(1, QBrush(QColor(bg)))
        item.setForeground(1, QBrush(QColor(fg)))
        item.setToolTip(3, info)
        if taken:
            item.setFlags(Qt.ItemFlag.ItemIsSelectable)
            item.setForeground(0, QBrush(QColor(T["muted"])))
            return False
        item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsUserCheckable)
        item.setCheckState(0, Qt.CheckState.Unchecked)
        return True

    # ---------- seleção ----------
    def _remember_state(self, item, _col):
        self._pressed_state = (item, item.data(0, Qt.ItemDataRole.CheckStateRole))

    def _row_clicked(self, item, _col):
        """Clicar em qualquer ponto da linha marca/desmarca a posição."""
        if item.parent() is None or not item.flags() & Qt.ItemFlag.ItemIsUserCheckable:
            return
        pressed = self._pressed_state
        if pressed and pressed[0] is item and pressed[1] != item.data(0, Qt.ItemDataRole.CheckStateRole):
            return  # o clique foi na própria caixa: o Qt já alternou
        checked = item.checkState(0) == Qt.CheckState.Checked
        item.setCheckState(0, Qt.CheckState.Unchecked if checked else Qt.CheckState.Checked)

    def _checkable_positions(self):
        it = QTreeWidgetItemIterator(self.tree)
        while it.value():
            item = it.value()
            if item.parent() is not None and item.flags() & Qt.ItemFlag.ItemIsUserCheckable:
                yield item
            it += 1

    def select_all(self):
        for item in self._checkable_positions():
            item.setCheckState(0, Qt.CheckState.Checked)

    def selected_ids(self) -> list[int]:
        return [i.data(0, ROW_ID) for i in self._checkable_positions()
                if i.checkState(0) == Qt.CheckState.Checked]

    def _update_count(self):
        n = len(self.selected_ids())
        self.add_btn.setText(f"Adicionar ao ticket ({n})" if n else "Adicionar ao ticket")
        self.add_btn.setEnabled(bool(n))

    def _add_selected(self):
        ids = self.selected_ids()
        if ids:
            self.controller.add_to_ticket(ids)

    def set_ticket_ids(self, ids):
        """Reflete o ticket nos resultados, preservando as marcações ainda válidas."""
        new = set(ids)
        if new == self.in_ticket:
            return
        selected = set(self.selected_ids()) - new
        self.in_ticket = new
        if not self.results:
            return
        self._render()
        for item in self._checkable_positions():
            if item.data(0, ROW_ID) in selected:
                item.setCheckState(0, Qt.CheckState.Checked)
