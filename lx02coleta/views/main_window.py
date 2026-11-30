"""Janela principal: barra lateral azul + cabeçalho + páginas (Base, Busca, Ticket)."""
from tkinter import messagebox

import customtkinter as ctk

from lx02coleta.config import APP_NAME, APP_VERSION
from lx02coleta.config import THEME as T
from lx02coleta.views import theme
from lx02coleta.views.load_tab import LoadTab
from lx02coleta.views.search_tab import SearchTab
from lx02coleta.views.theme import font, label, muted
from lx02coleta.views.ticket_tab import TicketTab

PAGES = {
    "base": ("1", "Base LX02", "Carregar base", "Selecione a exportação LX02 mais recente do SAP"),
    "busca": ("2", "Busca de itens", "Buscar itens", "Informe até 20 linhas e escolha as posições de coleta"),
    "ticket": ("3", "Ticket", "Ticket de coleta", "Confira a rota, ajuste quantidades e gere o PDF"),
}


class MainWindow(ctk.CTk):
    def __init__(self, controller):
        theme.setup()
        super().__init__(fg_color=T["bg"])
        self.controller = controller
        self.title(f"{APP_NAME} {APP_VERSION}")
        self.geometry("1400x820")
        self.minsize(1200, 700)
        self.after(0, lambda: self.state("zoomed"))
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=0, column=1, sticky="nsew", padx=28, pady=(20, 12))
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(content, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        self.page_title = label(header, "", 24, "bold")
        self.page_title.pack(anchor="w")
        ctk.CTkFrame(header, fg_color=T["primary"], width=56, height=4, corner_radius=2).pack(anchor="w", pady=(2, 4))
        self.page_sub = muted(header, "", 12)
        self.page_sub.pack(anchor="w")

        host = ctk.CTkFrame(content, fg_color="transparent")
        host.grid(row=1, column=0, sticky="nsew")
        host.grid_columnconfigure(0, weight=1)
        host.grid_rowconfigure(0, weight=1)
        self.load_tab = LoadTab(host, controller, on_continue=lambda: self.show_page("busca"))
        self.search_tab = SearchTab(host, controller)
        self.ticket_tab = TicketTab(host, controller)
        self.pages = {"base": self.load_tab, "busca": self.search_tab, "ticket": self.ticket_tab}
        for page in self.pages.values():
            page.grid(row=0, column=0, sticky="nsew")

        self.status = muted(content, "Carregue a planilha LX02 para começar.", 11, anchor="w")
        self.status.grid(row=2, column=0, sticky="ew", pady=(8, 0))

        controller.bind_view(self)
        controller.new_ticket()
        self.show_page("base")

    def _build_sidebar(self):
        side = ctk.CTkFrame(self, fg_color=T["blue"], corner_radius=0, width=240)
        side.grid(row=0, column=0, sticky="ns")
        side.grid_propagate(False)
        side.pack_propagate(False)

        brand = ctk.CTkFrame(side, fg_color="transparent")
        brand.pack(fill="x", padx=24, pady=(28, 30))
        label(brand, "LX02", 34, "bold", color="#FFFFFF").pack(anchor="w")
        ctk.CTkFrame(brand, fg_color=T["primary"], width=48, height=5, corner_radius=2).pack(anchor="w", pady=(0, 6))
        label(brand, "Coleta & Transferência", 13, color="#C9D6E8").pack(anchor="w")

        self.nav = {}
        for key, (num, name, *_rest) in PAGES.items():
            b = ctk.CTkButton(side, text=f"  {num}    {name}", anchor="w", height=46, corner_radius=10,
                              fg_color="transparent", hover_color=T["blue_dark"], text_color="#FFFFFF",
                              font=font(14, "bold"), command=lambda k=key: self.show_page(k))
            b.pack(fill="x", padx=14, pady=3)
            self.nav[key] = b

        bottom = ctk.CTkFrame(side, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", padx=24, pady=20)
        self.base_info = label(bottom, "Nenhuma base carregada", 11, color="#C9D6E8", wraplength=190, justify="left")
        self.base_info.pack(anchor="w")
        label(bottom, f"v{APP_VERSION}", 10, color="#8FA6C6").pack(anchor="w", pady=(8, 0))

    def show_page(self, key):
        if key == "busca" and not self.controller.lx02.loaded:
            self.error("Carregue uma planilha LX02 primeiro.")
            return
        for k, b in self.nav.items():
            active = k == key
            b.configure(fg_color="#FFFFFF" if active else "transparent",
                        text_color=T["blue"] if active else "#FFFFFF",
                        hover_color=T["blue_soft"] if active else T["blue_dark"])
        _, _, title, sub = PAGES[key]
        self.page_title.configure(text=title)
        self.page_sub.configure(text=sub)
        self.pages[key].tkraise()

    # ----- interface usada pelo controller -----
    def set_busy(self, busy: bool):
        self.configure(cursor="watch" if busy else "")
        self.update_idletasks()

    def error(self, msg: str):
        messagebox.showerror(APP_NAME, msg, parent=self)

    def info_status(self, msg: str):
        self.status.configure(text=msg)

    def show_base_summary(self, summary: dict):
        self.load_tab.show_summary(summary)
        self.base_info.configure(text=f"● Base carregada\n{summary['arquivo']}\n{summary['linhas']} posições")
        self.status.configure(text=f"Base carregada: {summary['arquivo']} ({summary['linhas']} linhas).")

    def show_search_results(self, results):
        self.search_tab.show_results(results)

    def show_ticket(self, numero, items):
        self.ticket_tab.show_ticket(numero, items)
        self.search_tab.set_ticket_ids(i.position.row_id for i in items)
        self.nav["ticket"].configure(text=f"  3    Ticket" + (f"   ({len(items)})" if items else ""))
