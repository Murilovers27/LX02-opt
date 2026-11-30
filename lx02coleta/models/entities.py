"""Entidades de domínio (sem dependência de pandas ou interface)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass(frozen=True)
class StockPosition:
    """Uma linha da LX02 = um quant em uma posição do depósito."""

    row_id: int
    material: str
    centro: str
    deposito: str
    tipo_estoque: str
    lote: str
    estoque_especial: str
    num_especial: str
    descricao: str
    tipo_deposito: str
    posicao: str
    disponivel: float
    um: str
    data_entrada: date | None
    classe: str


@dataclass
class SearchCriteria:
    """Uma linha de busca. Só Material é obrigatório; campos vazios = qualquer valor."""

    material: str = ""
    centro: str = ""
    deposito: str = ""
    num_especial: str = ""
    classe: str = "Todas"

    def is_empty(self) -> bool:
        return not self.material.strip()

    def label(self) -> str:
        parts = [self.material.strip()]
        for name, value in (("C", self.centro), ("D", self.deposito), ("Nº", self.num_especial)):
            if value.strip():
                parts.append(f"{name}:{value.strip()}")
        if self.classe and self.classe != "Todas":
            parts.append(self.classe)
        return " ".join(parts)


@dataclass
class SearchResult:
    index: int
    criteria: SearchCriteria
    positions: list[StockPosition]

    @property
    def found(self) -> bool:
        return bool(self.positions)

    @property
    def total(self) -> float:
        return sum(p.disponivel for p in self.positions)


@dataclass
class TicketItem:
    position: StockPosition
    quantidade: float
    linha: int | None = None  # linha da grade de busca que originou o item


@dataclass
class TicketHeader:
    destinatario: str = ""   # para quem é a transferência
    executor: str = ""       # quem irá coletar
    data: date = field(default_factory=date.today)


@dataclass
class Ticket:
    numero: str
    header: TicketHeader = field(default_factory=TicketHeader)
    items: list[TicketItem] = field(default_factory=list)
    criado_em: datetime = field(default_factory=datetime.now)
