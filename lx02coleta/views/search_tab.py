"""Página 2: grade de até 20 linhas + resultados em cards (um card por linha buscada)."""
import tkinter as tk

import customtkinter as ctk

from lx02coleta.config import CLASS_FILTER_OPTIONS, MAX_SEARCH_ROWS
from lx02coleta.config import THEME as T
from lx02coleta.models.entities import SearchCriteria
from lx02coleta.views.theme import (ICONS, Buffered, badge, button, card, class_pill, entry, fmt, font,
                                    icon_font, label, muted, short)

CARDS_PER_TICK = 3  # cards montados por ciclo (fora da tela): a janela não congela em PCs mais fracos

# Largura mínima das colunas da linha de posição: alinha todas as linhas entre os cards.
ROW_COLS = {1: 120, 2: 90, 3: 120, 4: 220, 6: 120, 7: 90}

FIELDS = (("Material", 118), ("Centro", 62), ("Depósito", 66), ("Nº especial", 150))


class SearchTab(ctk.CTkFrame):
    def __init__(self, master, controller):
        super().__init__(master, fg_color="transparent")
        self.controller = controller
        self.rows: list[list] = []
        self.results = []
        self.vars: dict[int, tk.BooleanVar] = {}
        self.in_ticket: set[int] = set()
        self.row_refs: dict[int, tuple] = {}  # row_id -> (frame, checkbox)
        self._render_job = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_input().grid(row=0, column=0, sticky="ns", padx=(0, 16))
        self._build_results().grid(row=0, column=1, sticky="nsew")

    # ================= grade de entrada =================
    def _build_input(self):
        c = card(self)
        head = ctk.CTkFrame(c, fg_color="transparent")
        head.pack(fill="x", padx=16, pady=(14, 4))
        label(head, "Itens para buscar", 16, "bold").pack(anchor="w")
        muted(head, f"Até {MAX_SEARCH_ROWS} linhas · Material obrigatório · vazio = qualquer valor").pack(anchor="w")

        tools = ctk.CTkFrame(c, fg_color="transparent")
        tools.pack(fill="x", padx=16, pady=(4, 8))
        button(tools, "Colar do Excel", lambda: self._paste(None, 0, 0), kind="ghost", icon="paste",
               width=140, height=30).pack(side="left")
        button(tools, "Limpar", self.clear_inputs, kind="ghost", icon="clear", width=96, height=30).pack(side="left", padx=6)

        grid = ctk.CTkScrollableFrame(c, fg_color="transparent", width=590, height=420)
        grid.pack(fill="both", expand=True, padx=8)
        muted(grid, "Linha", 10).grid(row=0, column=0, padx=2)
        for col, (name, _) in enumerate(FIELDS, start=1):
            muted(grid, name, 10).grid(row=0, column=col, sticky="w", padx=3)
        muted(grid, "Classe", 10).grid(row=0, column=len(FIELDS) + 1, sticky="w", padx=3)

        for r in range(MAX_SEARCH_ROWS):
            badge(grid, f"{r + 1:02d}", bg=T["blue_soft"], fg=T["blue"]).grid(row=r + 1, column=0, padx=(2, 4), pady=3)
            widgets = []
            for col, (name, width) in enumerate(FIELDS):
                e = entry(grid, width=width)
                e.grid(row=r + 1, column=col + 1, padx=3, pady=3)
                e.bind("<<Paste>>", lambda ev, rr=r, cc=col: self._paste(ev, rr, cc))
                e.bind("<Return>", lambda ev: self._search())
                widgets.append(e)
            om = ctk.CTkOptionMenu(grid, values=list(CLASS_FILTER_OPTIONS), width=96, height=32,
                                   fg_color=T["row"], button_color=T["blue_soft"],
                                   button_hover_color=T["border"], text_color=T["text"],
                                   font=font(11), dropdown_font=font(11), corner_radius=6)
            om.set("Todas")
            om.grid(row=r + 1, column=len(FIELDS) + 1, padx=3, pady=3)
            widgets.append(om)
            self.rows.append(widgets)

        button(c, "Buscar itens", self._search, icon="search", height=44, font=font(14, "bold")).pack(fill="x", padx=16, pady=14)
        return c

    def _paste(self, event, start_row, start_col):
        try:
            text = self.clipboard_get()
        except tk.TclError:
            return "break"
        lines = [ln for ln in text.replace("\r", "").split("\n") if ln.strip()]
        if event is not None and len(lines) <= 1 and "\t" not in text:
            return None  # colagem simples dentro de um campo
        for i, line in enumerate(lines):
            r = start_row + i
            if r >= MAX_SEARCH_ROWS:
                break
            for j, value in enumerate(line.split("\t")):
                c = start_col + j
                if c >= len(FIELDS):
                    break
                e = self.rows[r][c]
                e.delete(0, "end")
                if value.strip():
                    e.insert(0, value.strip())
        return "break"

    def clear_inputs(self):
        for widgets in self.rows:
            for e in widgets[:-1]:
                e.delete(0, "end")
            widgets[-1].set("Todas")

    def _search(self):
        crit = [SearchCriteria(material=w[0].get(), centro=w[1].get(), deposito=w[2].get(),
                               num_especial=w[3].get(), classe=w[4].get()) for w in self.rows]
        self.controller.search(crit)

    # ================= resultados =================
    def _build_results(self):
        f = ctk.CTkFrame(self, fg_color="transparent")
        top = ctk.CTkFrame(f, fg_color="transparent")
        top.pack(fill="x", pady=(0, 8))
        label(top, "Resultados", 16, "bold").pack(side="left")
        self.summary = muted(top, "", 12)
        self.summary.pack(side="left", padx=12)
        self.add_btn = button(top, "Adicionar ao ticket", self._add_selected, kind="blue", icon="add", width=220,
                              state="disabled")
        self.add_btn.pack(side="right")
        button(top, "Selecionar tudo", self._select_all, kind="ghost", icon="check", width=150).pack(side="right", padx=8)

        self.list = ctk.CTkScrollableFrame(f, fg_color="transparent")
        self.list.pack(fill="both", expand=True)
        self.buf = Buffered(self.list, self.list)
        self._empty("Preencha as linhas ao lado e clique em Buscar itens.\n"
                    "Cada linha da busca vira um card com todas as posições do material.")
        return f

    def _empty(self, text):
        box = card(self.buf.begin())
        box.pack(fill="x", pady=40, padx=40)
        ctk.CTkLabel(box, text=ICONS["search"], font=icon_font(30), text_color=T["blue"]).pack(pady=(26, 8))
        muted(box, text, 12, justify="center").pack(pady=(0, 24))
        self.buf.commit()

    def show_results(self, results):
        self.results = results
        self._render()

    def set_ticket_ids(self, ids):
        """Atualiza só as linhas que mudaram, sem redesenhar os resultados."""
        new = set(ids)
        added, removed = new - self.in_ticket, self.in_ticket - new
        self.in_ticket = new
        if removed & self.row_refs.keys():
            self._render(keep_scroll=True)  # item saiu do ticket: redesenha para reabilitar a linha
            return
        for rid in added & self.row_refs.keys():
            frame, cb = self.row_refs[rid]
            var = self.vars.pop(rid, None)
            if var is not None:
                var.set(False)
            cb.configure(state="disabled")
            frame.configure(fg_color=T["blue_soft"])
            badge(frame, "NO TICKET", bg=T["blue"], icon="check").grid(row=0, column=5, sticky="e", padx=8)
        self._update_count()

    def _render(self, keep_scroll=False):
        if self._render_job is not None:
            self.after_cancel(self._render_job)
            self._render_job = None
        # Monta o resultado novo escondido; o antigo fica na tela até a troca (sem piscar).
        target = self.buf.begin()
        self.vars = {}
        self.row_refs = {}
        missing = sum(1 for r in self.results if not r.found)
        npos = sum(len(r.positions) for r in self.results)
        self.summary.configure(text=f"{len(self.results) - missing} encontrado(s) · {missing} não encontrado(s) · {npos} posição(ões)")
        self._render_chunk(target, list(self.results), keep_scroll)

    def _render_chunk(self, target, pending, keep_scroll):
        for res in pending[:CARDS_PER_TICK]:
            (self._card(target, res) if res.found else self._missing_card(target, res)).pack(fill="x", pady=6, padx=(0, 6))
        rest = pending[CARDS_PER_TICK:]
        if rest:
            self._render_job = self.after(1, self._render_chunk, target, rest, keep_scroll)
            return
        self._render_job = None
        self.buf.commit(keep_scroll)
        self._update_count()

    def _missing_card(self, target, res):
        c = card(target, border_color=T["primary"])
        row = ctk.CTkFrame(c, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=14)
        badge(row, f"ITEM LINHA {res.index}", bg=T["primary"]).pack(side="left")
        label(row, res.criteria.material, 15, "bold").pack(side="left", padx=12)
        muted(row, "Não encontrado na LX02 com os filtros informados", 12).pack(side="left")
        return c

    def _card(self, target, res):
        first = res.positions[0]
        c = card(target)
        ctk.CTkFrame(c, fg_color=T["blue"], width=5, height=10, corner_radius=3).pack(side="left", fill="y", padx=(6, 0), pady=10)
        body = ctk.CTkFrame(c, fg_color="transparent")
        body.pack(side="left", fill="both", expand=True)

        head = ctk.CTkFrame(body, fg_color="transparent")
        head.pack(fill="x", padx=12, pady=(12, 6))
        badge(head, f"ITEM LINHA {res.index}").pack(side="left")
        label(head, first.material, 16, "bold").pack(side="left", padx=(12, 8))
        muted(head, short(first.descricao, 60), 12).pack(side="left")

        right = ctk.CTkFrame(head, fg_color="transparent")
        right.pack(side="right")
        group_var = tk.BooleanVar()
        ids = [p.row_id for p in res.positions if p.row_id not in self.in_ticket]
        ctk.CTkCheckBox(right, text="Todas", variable=group_var, font=font(11), width=70,
                        checkbox_width=18, checkbox_height=18, fg_color=T["blue"], border_color=T["border"],
                        command=lambda: self._toggle(ids, group_var.get()),
                        state="normal" if ids else "disabled").pack(side="right")
        label(right, f"{fmt(res.total)} {first.um}", 15, "bold", color=T["blue"]).pack(side="right", padx=(0, 4))
        muted(right, f"{len(res.positions)} posição(ões) · total", 11).pack(side="right", padx=6)

        filt = res.criteria.label()
        if filt != res.criteria.material.strip():
            muted(body, f"Filtro: {filt}", 10).pack(anchor="w", padx=12)

        for p in res.positions:
            self._position_row(body, p)
        ctk.CTkFrame(body, fg_color="transparent", height=8).pack()
        return c

    def _position_row(self, master, p):
        taken = p.row_id in self.in_ticket
        row = ctk.CTkFrame(master, fg_color=T["blue_soft"] if taken else T["row"], corner_radius=8)
        row.pack(fill="x", padx=12, pady=3)
        var = tk.BooleanVar()
        cb = ctk.CTkCheckBox(row, text="", variable=var, width=24, checkbox_width=20, checkbox_height=20,
                             fg_color=T["primary"], hover_color=T["primary_dark"], border_color="#B8C0CC",
                             command=self._update_count, state="disabled" if taken else "normal")
        cb.grid(row=0, column=0, padx=(10, 4), pady=8)
        self.row_refs[p.row_id] = (row, cb)
        if not taken:
            self.vars[p.row_id] = var
        pos = ctk.CTkFrame(row, fg_color="transparent")
        pos.grid(row=0, column=1, sticky="w", padx=6, pady=4)
        muted(pos, "POSIÇÃO", 9, height=12).pack(anchor="w")
        label(pos, p.posicao, 15, "bold", height=22).pack(anchor="w")
        muted(row, f"Tp {p.tipo_deposito}\n{p.centro}/{p.deposito}", 10, justify="left").grid(row=0, column=2, sticky="w", padx=8)
        class_pill(row, p.classe).grid(row=0, column=3, sticky="w", padx=8)
        info = p.num_especial or "—"
        if p.lote:
            info += f"   ·   Lote {p.lote}"
        label(row, short(info, 40), 11, color=T["text"] if p.num_especial else T["muted"]).grid(row=0, column=4, sticky="w", padx=8)
        row.grid_columnconfigure(5, weight=1)
        for col, width in ROW_COLS.items():
            row.grid_columnconfigure(col, minsize=width)
        if taken:
            badge(row, "NO TICKET", bg=T["blue"], icon="check").grid(row=0, column=5, sticky="e", padx=8)
        if p.data_entrada:
            muted(row, p.data_entrada.strftime("Entrada %d/%m/%Y"), 10).grid(row=0, column=6, sticky="e", padx=8)
        label(row, f"{fmt(p.disponivel)} {p.um}", 14, "bold", color=T["blue"], anchor="e").grid(row=0, column=7, sticky="e", padx=(8, 14))

    def _toggle(self, ids, value):
        for rid in ids:
            if rid in self.vars:
                self.vars[rid].set(value)
        self._update_count()

    def _select_all(self):
        self._toggle(list(self.vars), True)

    def _selected(self):
        return [rid for rid, v in self.vars.items() if v.get()]

    def _update_count(self):
        n = len(self._selected())
        self.add_btn.configure(text=f"Adicionar ao ticket ({n})" if n else "Adicionar ao ticket",
                               state="normal" if n else "disabled")

    def _add_selected(self):
        ids = self._selected()
        if ids:
            self.controller.add_to_ticket(ids)

    def set_status(self, text):
        pass
