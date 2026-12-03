"""Página 3: ticket consolidado, ordenado pela rota, com quantidade editável."""
from datetime import date, datetime

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (QAbstractItemView, QFileDialog, QGridLayout, QHBoxLayout, QHeaderView, QLineEdit,
                               QMessageBox, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from lx02coleta.config import THEME as T
from lx02coleta.models.entities import TicketHeader
from lx02coleta.views.theme import button, card, fmt, label

COLUMNS = ("#", "Posição", "Material", "Descrição", "Classe", "Nº especial / Lote", "Tp · Centro/Dep",
           "Coletar", "Disponível", "")
WIDTHS = {0: 38, 1: 100, 2: 125, 4: 85, 5: 160, 6: 115, 7: 80, 8: 90, 9: 44}
DESCRIPTION, QTY, REMOVE = 3, 7, 9


class TicketTab(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(12)

        head = card()
        box = QVBoxLayout(head)
        box.setContentsMargins(18, 14, 18, 16)
        top = QHBoxLayout()
        top.addWidget(label("Dados do ticket", "h2"))
        self.number = label("", "badge")
        top.addWidget(self.number)
        top.addStretch(1)
        top.addWidget(button("Novo ticket", self._new, kind="ghost", icon_name="new"))
        top.addWidget(button("Gerar PDF", self._export, icon_name="pdf"))
        box.addLayout(top)

        fields = QGridLayout()
        fields.setHorizontalSpacing(14)
        self.dest = self._field(fields, 0, "PARA QUEM (TRANSFERÊNCIA)", "Ex.: OV 689942000020 / Projeto X", 3)
        self.execu = self._field(fields, 1, "EXECUTOR", "Quem vai coletar", 2)
        self.data = self._field(fields, 2, "DATA", "dd/mm/aaaa", 1)
        self.data.setText(date.today().strftime("%d/%m/%Y"))
        box.addLayout(fields)
        root.addWidget(head)

        bar = QHBoxLayout()
        bar.addWidget(label("Rota de coleta", "h2"))
        self.count = label("", "muted", wrap=True)
        bar.addWidget(self.count, 1)
        root.addLayout(bar)

        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(44)
        self.table.setShowGrid(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        header = self.table.horizontalHeader()
        header.setMinimumSectionSize(36)
        for col, width in WIDTHS.items():
            self.table.setColumnWidth(col, width)
        header.setSectionResizeMode(DESCRIPTION, QHeaderView.ResizeMode.Stretch)
        root.addWidget(self.table, 1)

    @staticmethod
    def _field(grid, col, title, placeholder, stretch) -> QLineEdit:
        grid.addWidget(label(title, "caption"), 0, col)
        edit = QLineEdit()
        edit.setPlaceholderText(placeholder)
        grid.addWidget(edit, 1, col)
        grid.setColumnStretch(col, stretch)
        return edit

    def show_ticket(self, numero, items):
        self.number.setText(f"PROTOCOLO Nº {numero}")
        self.count.setText(f"{len(items)} posição(ões) · ordenadas pelo caminho mais curto no depósito"
                           if items else "Selecione posições na Busca e clique em Adicionar ao ticket.")
        scroll = self.table.verticalScrollBar().value()
        self.table.setUpdatesEnabled(False)
        self.table.setRowCount(0)
        self.table.setRowCount(len(items))
        for row, it in enumerate(items):
            self._fill_row(row, it)
        self.table.setUpdatesEnabled(True)
        self.table.verticalScrollBar().setValue(scroll)

    def _fill_row(self, row, it):
        p = it.position
        material = p.material + (f"  (linha {it.linha})" if it.linha else "")
        info = (p.num_especial or "—") + (f" · Lote {p.lote}" if p.lote else "")
        values = {0: str(row + 1), 1: p.posicao, 2: material, DESCRIPTION: p.descricao, 4: p.classe, 5: info,
                  6: f"{p.tipo_deposito} · {p.centro}/{p.deposito}", 8: f"{fmt(p.disponivel)} {p.um}"}
        bold = QFont(self.table.font())
        bold.setBold(True)
        for col, value in values.items():
            cell = QTableWidgetItem(value)
            cell.setToolTip(value)
            if col in (0, 1, 2):
                cell.setFont(bold)
            if col == 0:
                cell.setForeground(QBrush(QColor(T["primary"])))
                cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if col == 4:
                bg, fg = T["class_colors"].get(p.classe, (T["grey"], T["muted"]))
                cell.setBackground(QBrush(QColor(bg)))
                cell.setForeground(QBrush(QColor(fg)))
            self.table.setItem(row, col, cell)

        qty = QLineEdit(fmt(it.quantidade))
        qty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        qty.editingFinished.connect(lambda rid=p.row_id, cur=it.quantidade, w=qty: self._commit(rid, cur, w))
        self.table.setCellWidget(row, QTY, self._wrap(qty))
        remove = button("", lambda rid=p.row_id: self._later(self.controller.remove_items, [rid]),
                        kind="danger", icon_name="close")
        remove.setToolTip("Remover do ticket")
        self.table.setCellWidget(row, REMOVE, self._wrap(remove))

    @staticmethod
    def _wrap(widget) -> QWidget:
        holder = QWidget()
        layout = QHBoxLayout(holder)
        layout.setContentsMargins(4, 5, 4, 5)
        layout.addWidget(widget)
        return holder

    @staticmethod
    def _later(func, *args):
        """Executa depois do evento atual: a ação reconstrói a tabela que contém quem a disparou."""
        QTimer.singleShot(0, lambda: func(*args))

    def _commit(self, row_id, current, widget):
        if not widget.isModified():
            return
        widget.setModified(False)
        try:
            value = float(widget.text().strip().replace(",", "."))
        except ValueError:
            widget.setText(fmt(current))
            return
        if abs(value - current) > 1e-9:
            self._later(self.controller.set_quantity, row_id, value)

    def _new(self):
        box = QMessageBox(QMessageBox.Icon.Question, "Novo ticket",
                          "Descartar o ticket atual e começar outro?", parent=self)
        yes = box.addButton("Sim", QMessageBox.ButtonRole.YesRole)
        box.addButton("Não", QMessageBox.ButtonRole.NoRole)
        box.exec()
        if box.clickedButton() is yes:
            self.controller.new_ticket()

    def header_data(self) -> TicketHeader | None:
        try:
            day = datetime.strptime(self.data.text().strip(), "%d/%m/%Y").date()
        except ValueError:
            return None
        return TicketHeader(destinatario=self.dest.text().strip(), executor=self.execu.text().strip(), data=day)

    def _export(self):
        header = self.header_data()
        if header is None:
            QMessageBox.critical(self, "Data inválida", "Use o formato dd/mm/aaaa.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Salvar ticket", f"Ticket_{self.controller.ticket_number()}.pdf", "PDF (*.pdf)")
        if path:
            self.controller.export_pdf(header, path)
