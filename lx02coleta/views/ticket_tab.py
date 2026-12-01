"""Página 3: ticket consolidado em cards, ordenado pela rota, com quantidade editável."""
from datetime import date, datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk

from lx02coleta.config import THEME as T
from lx02coleta.models.entities import TicketHeader
from lx02coleta.views.theme import (ICONS, Buffered, badge, button, card, class_pill, entry, fmt,
                                    icon_font, label, muted, short)

# Largura mínima das colunas do card: todas as linhas da rota ficam alinhadas.
CARD_COLS = {1: 120, 2: 380, 3: 200, 4: 150, 5: 150}


class TicketTab(ctk.CTkFrame):
    def __init__(self, master, controller):
        super().__init__(master, fg_color="transparent")
        self.controller = controller

        head = card(self)
        head.pack(fill="x")
        top = ctk.CTkFrame(head, fg_color="transparent")
        top.pack(fill="x", padx=18, pady=(14, 6))
        label(top, "Dados do ticket", 16, "bold").pack(side="left")
        self.number = badge(top, "", bg=T["blue_soft"], fg=T["blue"], size=11)
        self.number.pack(side="left", padx=12)
        button(top, "Gerar PDF", self._export, icon="pdf", width=160, height=40).pack(side="right")
        button(top, "Novo ticket", self._new, kind="ghost", icon="new", width=140, height=40).pack(side="right", padx=8)

        fields = ctk.CTkFrame(head, fg_color="transparent")
        fields.pack(fill="x", padx=18, pady=(0, 16))
        self.dest = self._field(fields, 0, "PARA QUEM (TRANSFERÊNCIA)", "Ex.: OV 689942000020 / Projeto X", 340)
        self.execu = self._field(fields, 1, "EXECUTOR", "Quem vai coletar", 240)
        self.data = self._field(fields, 2, "DATA", "dd/mm/aaaa", 130)
        self.data.insert(0, date.today().strftime("%d/%m/%Y"))

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=(16, 6))
        label(bar, "Rota de coleta", 16, "bold").pack(side="left")
        self.count = muted(bar, "", 12)
        self.count.pack(side="left", padx=12)

        self.list = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.list.pack(fill="both", expand=True)
        self.buf = Buffered(self.list, self.list)
        self._render_job = None

    @staticmethod
    def _field(master, col, title, placeholder, width):
        muted(master, title, 10).grid(row=0, column=col, sticky="w", padx=(0, 16))
        e = entry(master, placeholder, width=width, height=36)
        e.grid(row=1, column=col, sticky="w", padx=(0, 16))
        return e

    def show_ticket(self, numero, items):
        self.number.configure(text=f"  PROTOCOLO Nº {numero}  ")
        self.count.configure(text=f"{len(items)} posição(ões) · ordenadas pelo caminho mais curto no depósito"
                             if items else "")
        if self._render_job is not None:
            self.after_cancel(self._render_job)
            self._render_job = None
        # Monta a rota nova escondida e troca de uma vez, mantendo a rolagem (sem piscar).
        target = self.buf.begin()
        if not items:
            box = card(target)
            box.pack(fill="x", pady=40, padx=40)
            ctk.CTkLabel(box, text=ICONS["receipt"], font=icon_font(30), text_color=T["blue"]).pack(pady=(26, 8))
            muted(box, "Nenhum item no ticket ainda.\nSelecione posições na Busca e clique em Adicionar ao ticket.",
                  12, justify="center").pack(pady=(0, 24))
            self.buf.commit()
            return
        self._render_chunk(target, list(enumerate(items, start=1)))

    def _render_chunk(self, target, pending, per_tick=8):
        for seq, it in pending[:per_tick]:
            self._item_card(target, seq, it)
        rest = pending[per_tick:]
        if rest:
            self._render_job = self.after(1, self._render_chunk, target, rest)
        else:
            self._render_job = None
            self.buf.commit(keep_scroll=True)

    def _item_card(self, target, seq, it):
        p = it.position
        c = card(target)
        c.pack(fill="x", pady=4, padx=(0, 6))
        c.grid_columnconfigure(3, weight=1)
        for col, width in CARD_COLS.items():
            c.grid_columnconfigure(col, minsize=width)

        ctk.CTkLabel(c, text=str(seq), width=36, height=36, corner_radius=18, fg_color=T["primary"],
                     text_color="#FFFFFF", font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, rowspan=2, padx=(14, 10), pady=12)

        muted(c, "POSIÇÃO", 9, height=12).grid(row=0, column=1, sticky="sw", padx=6, pady=(10, 0))
        label(c, p.posicao, 17, "bold").grid(row=1, column=1, sticky="nw", padx=6, pady=(0, 10))

        mat = ctk.CTkFrame(c, fg_color="transparent")
        mat.grid(row=0, column=2, rowspan=2, sticky="w", padx=14)
        line = ctk.CTkFrame(mat, fg_color="transparent")
        line.pack(anchor="w")
        label(line, p.material, 14, "bold").pack(side="left")
        if it.linha:
            badge(line, f"LINHA {it.linha}", bg=T["blue_soft"], fg=T["blue"], size=9).pack(side="left", padx=8)
        muted(mat, short(p.descricao, 48), 11).pack(anchor="w")

        cls = ctk.CTkFrame(c, fg_color="transparent")
        cls.grid(row=0, column=3, rowspan=2, sticky="w", padx=8)
        class_pill(cls, p.classe).pack(anchor="w")
        muted(cls, (p.num_especial or "—") + (f" · Lote {p.lote}" if p.lote else ""), 10).pack(anchor="w", pady=(2, 0))

        muted(c, f"Tp {p.tipo_deposito} · {p.centro}/{p.deposito}", 10).grid(row=0, column=4, rowspan=2, sticky="w", padx=10)

        qty = ctk.CTkFrame(c, fg_color="transparent")
        qty.grid(row=0, column=5, rowspan=2, sticky="w", padx=10, pady=8)
        muted(qty, "COLETAR", 9).pack(anchor="w")
        line2 = ctk.CTkFrame(qty, fg_color="transparent")
        line2.pack()
        e = entry(line2, width=64, height=34, justify="center", border_color=T["blue"])
        e.insert(0, fmt(it.quantidade))
        e.pack(side="left")
        label(line2, f" / {fmt(p.disponivel)} {p.um}", 11, color=T["muted"]).pack(side="left")
        commit = lambda ev, rid=p.row_id, cur=it.quantidade, w=e: self._commit(rid, cur, w)
        e.bind("<Return>", commit)
        e.bind("<FocusOut>", commit)

        button(c, "", lambda rid=p.row_id: self.controller.remove_items([rid]), kind="danger_ghost", icon="close",
               width=36, height=36).grid(row=0, column=6, rowspan=2, padx=(4, 12))

    def _commit(self, row_id, current, widget):
        text = widget.get().strip().replace(",", ".")
        try:
            value = float(text)
        except ValueError:
            widget.delete(0, "end")
            widget.insert(0, fmt(current))
            return
        if abs(value - current) > 1e-9:
            self.controller.set_quantity(row_id, value)

    def _new(self):
        if messagebox.askyesno("Novo ticket", "Descartar o ticket atual e começar outro?"):
            self.controller.new_ticket()

    def _export(self):
        try:
            d = datetime.strptime(self.data.get().strip(), "%d/%m/%Y").date()
        except ValueError:
            messagebox.showerror("Data inválida", "Use o formato dd/mm/aaaa.")
            return
        header = TicketHeader(destinatario=self.dest.get().strip(), executor=self.execu.get().strip(), data=d)
        path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf")],
                                            initialfile=f"Ticket_{self.controller.ticket_number()}.pdf")
        if path:
            self.controller.export_pdf(header, path)
