"""Numeração sequencial de protocolo dos tickets (0001, 0002, ...).

O último número emitido fica gravado em um arquivo JSON do usuário
(%APPDATA%\\LX02Coleta\\protocolo.json no Windows), então a sequência
continua entre execuções do app. O número só é consumido quando o PDF é gerado.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

DIGITS = 4


def default_path() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / "LX02Coleta" / "protocolo.json"


def fmt_protocol(n: int) -> str:
    return f"{n:0{DIGITS}d}"


class ProtocolService:
    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else default_path()

    def _last(self) -> int:
        try:
            return int(json.loads(self.path.read_text(encoding="utf-8")).get("ultimo", 0))
        except (OSError, ValueError, AttributeError):
            return 0

    def peek(self) -> str:
        """Próximo número, sem consumir."""
        return fmt_protocol(self._last() + 1)

    def next(self) -> str:
        """Reserva e grava o próximo número."""
        return self.commit(self.peek())

    def commit(self, numero: str) -> str:
        """Registra `numero` como emitido (a sequência nunca volta para trás)."""
        n = max(self._last(), int(numero))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"ultimo": n}), encoding="utf-8")
        os.replace(tmp, self.path)  # gravação atômica
        return fmt_protocol(int(numero))
