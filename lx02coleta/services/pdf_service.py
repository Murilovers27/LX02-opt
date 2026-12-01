"""Geração do ticket de coleta em PDF (reportlab)."""
from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from lx02coleta.config import APP_NAME, THEME
from lx02coleta.models.entities import Ticket, TicketItem

RED = colors.HexColor(THEME["primary"])
GREY = colors.HexColor(THEME["grey"])
BLUE = colors.HexColor(THEME["blue"])
CELL = ParagraphStyle("cell", fontName="Helvetica", fontSize=8, leading=9.5)
CELL_B = ParagraphStyle("cellb", parent=CELL, fontName="Helvetica-Bold")
TITLE = ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=15, textColor=colors.white)


def fmt_qty(q: float) -> str:
    return f"{q:g}".replace(".", ",")


class PdfService:
    def export(self, ticket: Ticket, items: list[TicketItem], path: str | Path) -> Path:
        path = Path(path)
        doc = SimpleDocTemplate(str(path), pagesize=landscape(A4), leftMargin=10 * mm,
                                rightMargin=10 * mm, topMargin=10 * mm, bottomMargin=12 * mm,
                                title=f"Ticket de coleta - Protocolo {ticket.numero}")
        story = [self._title(ticket, doc.width), Spacer(1, 4 * mm),
                 self._header(ticket, doc.width), Spacer(1, 5 * mm),
                 self._items(items, doc.width), Spacer(1, 10 * mm),
                 self._signature(ticket.header.executor, doc.width)]
        doc.build(story, onFirstPage=self._footer, onLaterPages=self._footer)
        return path

    @staticmethod
    def _title(ticket: Ticket, width: float) -> Table:
        t = Table([[Paragraph("TICKET DE COLETA / TRANSFERÊNCIA", TITLE),
                    Paragraph(f"<b>PROTOCOLO Nº {ticket.numero}</b>",
                              ParagraphStyle("n", parent=TITLE, fontSize=11, alignment=2))]],
                  colWidths=[width * 0.7, width * 0.3], rowHeights=[12 * mm])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), RED),
                               ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                               ("LEFTPADDING", (0, 0), (-1, -1), 6)]))
        return t

    @staticmethod
    def _header(ticket: Ticket, width: float) -> Table:
        h = ticket.header
        total_lines = len(ticket.items)
        data = [[Paragraph("Para quem (transferência):", CELL_B), Paragraph(h.destinatario, CELL),
                 Paragraph("Executor:", CELL_B), Paragraph(h.executor, CELL),
                 Paragraph("Data:", CELL_B), Paragraph(h.data.strftime("%d/%m/%Y"), CELL),
                 Paragraph("Linhas:", CELL_B), Paragraph(str(total_lines), CELL)]]
        w = width / 100
        t = Table(data, colWidths=[w * 15, w * 25, w * 8, w * 22, w * 6, w * 10, w * 7, w * 7])
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                               ("BACKGROUND", (0, 0), (0, 0), GREY), ("BACKGROUND", (2, 0), (2, 0), GREY),
                               ("BACKGROUND", (4, 0), (4, 0), GREY), ("BACKGROUND", (6, 0), (6, 0), GREY),
                               ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                               ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
        return t

    @staticmethod
    def _items(items: list[TicketItem], width: float) -> Table:
        head = ["Seq", "Linha", "Posição", "Tp.Dep", "Material", "Descrição", "Classe", "Nº especial",
                "Lote", "Centro/Dep", "Qtd", "UM", "OK"]
        rows = [[Paragraph(f"<font color='white'><b>{h}</b></font>", CELL) for h in head]]
        for seq, it in enumerate(items, start=1):
            p = it.position
            rows.append([str(seq), str(it.linha or "-"), Paragraph(f"<b>{p.posicao}</b>", CELL), p.tipo_deposito,
                         Paragraph(f"<b>{p.material}</b>", CELL), Paragraph(p.descricao, CELL),
                         p.classe, Paragraph(p.num_especial or "-", CELL), p.lote or "-",
                         f"{p.centro}/{p.deposito}", Paragraph(f"<b>{fmt_qty(it.quantidade)}</b>", CELL),
                         p.um, ""])
        w = width / 100
        widths = [4, 5, 9, 5, 9, 22, 7, 12, 6, 8, 5, 4, 4]
        t = Table(rows, colWidths=[w * x for x in widths], repeatRows=1)
        style = [("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#9AA5B4")),
                 ("BACKGROUND", (0, 0), (-1, 0), BLUE),
                 ("ALIGN", (1, 1), (1, -1), "CENTER"),
                 ("FONTSIZE", (0, 0), (-1, -1), 8),
                 ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                 ("ALIGN", (0, 1), (0, -1), "CENTER")]
        for r in range(2, len(rows), 2):
            style.append(("BACKGROUND", (0, r), (-2, r), colors.HexColor("#FAFAFA")))
        t.setStyle(TableStyle(style))
        return t

    @staticmethod
    def _signature(executor: str, width: float) -> Table:
        """Somente a assinatura de quem executou a coleta."""
        t = Table([["_" * 55], [executor], ["Executor (coleta) - assinatura"]], colWidths=[width * 0.5])
        t.hAlign = "CENTER"
        t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("FONTSIZE", (0, 0), (-1, -1), 9),
                               ("FONTNAME", (0, 1), (0, 1), "Helvetica-Bold"),
                               ("TEXTCOLOR", (0, 2), (0, 2), colors.grey),
                               ("TOPPADDING", (0, 1), (-1, -1), 1)]))
        return t

    @staticmethod
    def _footer(canvas, doc) -> None:
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.grey)
        canvas.drawString(10 * mm, 6 * mm, f"Gerado por {APP_NAME}")
        canvas.drawRightString(doc.pagesize[0] - 10 * mm, 6 * mm, f"Página {doc.page}")
        canvas.restoreState()
