"""Regras do ticket de coleta: adicionar, ajustar quantidade, remover, ordenar rota."""
from __future__ import annotations

from lx02coleta.models.entities import StockPosition, Ticket, TicketHeader, TicketItem
from lx02coleta.services.protocol_service import ProtocolService
from lx02coleta.services.route_service import route_sort_key


class TicketError(Exception):
    pass


class TicketService:
    def __init__(self, protocols: ProtocolService | None = None) -> None:
        self.protocols = protocols or ProtocolService()
        self.ticket = self._new()

    @staticmethod
    def _new() -> Ticket:
        return Ticket(numero="")  # o protocolo só é emitido ao gerar o PDF

    def display_number(self) -> str:
        """Protocolo do ticket, ou o próximo da sequência se ainda não foi emitido."""
        return self.ticket.numero or self.protocols.peek()

    def assign_protocol(self) -> str:
        """Emite o protocolo (uma única vez por ticket) e devolve o número."""
        if not self.ticket.numero:
            self.ticket.numero = self.protocols.next()
        return self.ticket.numero

    def reset(self) -> Ticket:
        self.ticket = self._new()
        return self.ticket

    def add(self, position: StockPosition, quantidade: float | None = None,
            linha: int | None = None) -> None:
        """Adiciona a posição (padrão: todo o disponível). Se já existir, não duplica."""
        if any(i.position.row_id == position.row_id for i in self.ticket.items):
            return
        qty = position.disponivel if quantidade is None else quantidade
        self._validate(position, qty)
        self.ticket.items.append(TicketItem(position, qty, linha))

    def set_quantity(self, row_id: int, quantidade: float) -> None:
        item = self._find(row_id)
        self._validate(item.position, quantidade)
        item.quantidade = quantidade

    def remove(self, row_id: int) -> None:
        self.ticket.items = [i for i in self.ticket.items if i.position.row_id != row_id]

    def set_header(self, header: TicketHeader) -> None:
        self.ticket.header = header

    def route_items(self) -> list[TicketItem]:
        return sorted(self.ticket.items, key=lambda i: route_sort_key(i.position))

    def validate_for_export(self) -> None:
        h = self.ticket.header
        missing = [n for n, v in (("Para quem", h.destinatario), ("Executor", h.executor)) if not v.strip()]
        if missing:
            raise TicketError("Preencha: " + ", ".join(missing))
        if not self.ticket.items:
            raise TicketError("O ticket não possui itens.")

    def _find(self, row_id: int) -> TicketItem:
        for item in self.ticket.items:
            if item.position.row_id == row_id:
                return item
        raise TicketError("Item não encontrado no ticket.")

    @staticmethod
    def _validate(position: StockPosition, qty: float) -> None:
        if qty <= 0:
            raise TicketError("A quantidade deve ser maior que zero.")
        if qty > position.disponivel + 1e-9:
            raise TicketError(
                f"Quantidade {qty:g} maior que o disponível na posição "
                f"{position.posicao} ({position.disponivel:g} {position.um}).")
