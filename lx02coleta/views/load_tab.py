"""Página 1: carregamento da planilha LX02 com resumo em indicadores."""
from tkinter import filedialog

import customtkinter as ctk

from lx02coleta.config import THEME as T
from lx02coleta.views.theme import ICONS, button, card, clear, icon_font, icon_image, label, muted, num, stat_tile


class LoadTab(ctk.CTkFrame):
    def __init__(self, master, controller, on_continue):
        super().__init__(master, fg_color="transparent")
        self.controller = controller

        hero = card(self)
        hero.pack(fill="x")
        inner = ctk.CTkFrame(hero, fg_color="transparent")
        inner.pack(fill="x", padx=28, pady=24)
        icon = ctk.CTkLabel(inner, text=ICONS["upload"], width=64, height=64, corner_radius=32,
                            fg_color=T["blue_soft"], text_color=T["blue"], font=icon_font(26))
        icon.pack(side="left")
        text = ctk.CTkFrame(inner, fg_color="transparent")
        text.pack(side="left", padx=18, fill="x", expand=True)
        label(text, "Carregue a planilha LX02 atualizada", 18, "bold").pack(anchor="w")
        muted(text, "Exporte a transação LX02 do SAP em .xlsx ou .csv. A base fica só na memória do app.",
              12).pack(anchor="w")
        self.file_lbl = label(text, "Nenhum arquivo selecionado", 12, color=T["muted"], compound="left")
        self.file_lbl.pack(anchor="w", pady=(6, 0))
        button(inner, "Selecionar arquivo", self._browse, icon="upload", width=190, height=42).pack(side="right")

        self.stats = ctk.CTkFrame(self, fg_color="transparent")
        self.stats.pack(fill="x", pady=16)
        self.footer = ctk.CTkFrame(self, fg_color="transparent")
        self.footer.pack(fill="x")
        self.on_continue = on_continue

    def _browse(self):
        path = filedialog.askopenfilename(
            title="Selecionar planilha LX02",
            filetypes=[("Planilhas", "*.xlsx *.xls *.xlsm *.csv *.txt"), ("Todos", "*.*")])
        if path:
            self.file_lbl.configure(text=path)
            self.controller.load_file(path)

    def show_summary(self, s: dict):
        self.file_lbl.configure(text=f"  {s['arquivo']}", text_color="#1E7B3A",
                                image=icon_image("check", 13, "#1E7B3A"))
        clear(self.stats)
        cls = s["por_classe"]
        tiles = [("Posições na base", num(s['linhas']), T["blue"]),
                 ("Materiais distintos", num(s['materiais']), T["blue"]),
                 ("Estoque LIVRE", num(cls.get("LIVRE", 0)), T["class_colors"]["LIVRE"][1]),
                 ("Estoque de OV", num(cls.get("OV", 0)), T["class_colors"]["OV"][1]),
                 ("Estoque de PROJETO", num(cls.get("PROJETO", 0)), T["primary"])]
        for i, (title, value, color) in enumerate(tiles):
            stat_tile(self.stats, title, value, color).grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 12, 0))
            self.stats.grid_columnconfigure(i, weight=1)
        clear(self.footer)
        muted(self.footer, f"Centros: {s['centros']}", 12).pack(side="left")
        button(self.footer, "Ir para a busca", self.on_continue, kind="blue", icon="arrow", icon_side="right",
               width=180, height=40).pack(side="right")
