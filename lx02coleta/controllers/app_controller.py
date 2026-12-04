"""Controller: recebe eventos da view, chama os services e devolve dados prontos para exibir.

A view nunca acessa pandas nem regras de negócio; os services nunca conhecem Tkinter.
"""
from __future__ import annotations

import os
from pathlib import Path

from lx02coleta.models.entities import SearchCriteria, StockPosition, TicketHeader
from lx02coleta.services.consolidation_service import ConsolidationService, MaterialSpread, ScanOptions
from lx02coleta.services.dashboard_service import DashboardService
from lx02coleta.services.lx02_service import LX02LoadError, LX02Service
from lx02coleta.services.pdf_service import PdfService
from lx02coleta.services.search_service import SearchService
from lx02coleta.services.ticket_service import TicketError, TicketService


class AppController:
    def __init__(self) -> None:
        self.lx02 = LX02Service()
        self.search_service = SearchService(self.lx02)
        self.tickets = TicketService()
        self.pdf = PdfService()
        self.consolidation = ConsolidationService(self.lx02)
        self.dashboard = DashboardService(self.consolidation)
        self._spreads: list[MaterialSpread] = []
        self.view = None  # injetada por bind_view
        self._last_positions: dict[int, StockPosition] = {}
        self._row_line: dict[int, int] = {}

    def bind_view(self, view) -> None:
        self.view = view

    # ---------- base ----------
    def load_file(self, path: str) -> None:
        try:
            self.view.set_busy(True)
            self.lx02.load(path)
        except LX02LoadError as exc:
            self.view.error(str(exc))
            return
        finally:
            self.view.set_busy(False)
        # nova base invalida o ticket anterior (row_ids mudam)
        self.tickets.reset()
        self._refresh_ticket()
        self.view.show_base_summary(self.lx02.summary())

    # ---------- busca ----------
    def search(self, criteria: list[SearchCriteria]) -> None:
        if not self.lx02.loaded:
            self.view.error("Carregue uma planilha LX02 primeiro.")
            return
        if all(c.is_empty() for c in criteria):
            self.view.error("Informe pelo menos um Material.")
            return
        results = self.search_service.search(criteria)
        self._last_positions = {p.row_id: p for r in results for p in r.positions}
        self._row_line = {p.row_id: r.index for r in results for p in r.positions}
        self.view.show_search_results(results)

    # ---------- consolidação ----------
    def consolidation_filters(self) -> tuple[list[str], list[str]]:
        return self.consolidation.filter_values()

    def load_dashboard(self, deposito: str, tipo_deposito: str) -> None:
        self.view.show_dashboard(self.dashboard.build(deposito, tipo_deposito))

    def scan_positions(self, options: ScanOptions) -> None:
        if not self.lx02.loaded:
            self.view.error("Carregue uma planilha LX02 primeiro.")
            return
        self._spreads = self.consolidation.scan(options)
        self.view.show_consolidation(self._spreads)

    def export_consolidation(self, path: str) -> None:
        if not self._spreads:
            self.view.error("Não há materiais na lista para exportar.")
            return
        try:
            out = self.consolidation.export(self._spreads, path)
        except PermissionError:
            self.view.error("Não foi possível salvar a planilha. Ela está aberta em outro programa?")
            return
        self.view.info_status(f"Mapa de consolidação salvo: {out}")
        if hasattr(os, "startfile"):
            os.startfile(Path(out))

    # ---------- ticket ----------
    def add_to_ticket(self, row_ids: list[int]) -> None:
        before = len(self.tickets.ticket.items)
        for rid in row_ids:
            pos = self._last_positions.get(rid)
            if pos is None:
                continue
            try:
                self.tickets.add(pos, linha=self._row_line.get(rid))
            except TicketError as exc:
                self.view.error(str(exc))
        self._refresh_ticket()
        added = len(self.tickets.ticket.items) - before
        self.view.info_status(f"{added} posição(ões) adicionada(s) ao ticket "
                              f"(total {len(self.tickets.ticket.items)}).")

    def set_quantity(self, row_id: int, qty: float) -> None:
        try:
            self.tickets.set_quantity(row_id, qty)
        except TicketError as exc:
            self.view.error(str(exc))
        self._refresh_ticket()

    def remove_items(self, row_ids: list[int]) -> None:
        for rid in row_ids:
            self.tickets.remove(rid)
        self._refresh_ticket()

    def new_ticket(self) -> None:
        self.tickets.reset()
        self._refresh_ticket()

    def export_pdf(self, header: TicketHeader, path: str) -> None:
        self.tickets.set_header(header)
        try:
            self.tickets.validate_for_export()
        except TicketError as exc:
            self.view.error(str(exc))
            return
        ticket = self.tickets.ticket
        novo = not ticket.numero
        if novo:  # gera com o próximo número e só grava a sequência se o PDF sair
            ticket.numero = self.tickets.protocols.peek()
        try:
            out = self.pdf.export(ticket, self.tickets.route_items(), path)
        except PermissionError:
            if novo:
                ticket.numero = ""
            self.view.error("Não foi possível salvar o PDF. Ele está aberto em outro programa?")
            return
        if novo:
            self.tickets.protocols.commit(ticket.numero)
        self._refresh_ticket()
        self.view.info_status(f"PDF gerado (protocolo {ticket.numero}): {out}")
        if hasattr(os, "startfile"):
            os.startfile(Path(out))  # abre no leitor padrão do Windows

    def ticket_number(self) -> str:
        return self.tickets.display_number()

    def _refresh_ticket(self) -> None:
        if self.view is not None:
            self.view.show_ticket(self.tickets.display_number(), self.tickets.route_items())
