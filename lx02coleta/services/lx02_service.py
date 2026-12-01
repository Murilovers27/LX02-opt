"""Carregamento e normalização da planilha LX02 (único módulo que conhece pandas)."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

from lx02coleta.config import LX02_COLUMNS, REQUIRED_FIELDS, SPECIAL_STOCK_CLASSES
from lx02coleta.models.entities import StockPosition
from lx02coleta.services.normalize import clean, norm_header, norm_key

KEY_FIELDS = ("material", "centro", "deposito", "num_especial")


class LX02LoadError(Exception):
    pass


class LX02Service:
    def __init__(self) -> None:
        self.df: pd.DataFrame | None = None
        self.source: Path | None = None
        self.positions: list[StockPosition] = []
        # material_key -> posições já convertidas e ordenadas pela rota
        self.by_material: dict[str, list[StockPosition]] = {}
        self._keys: dict[int, tuple[str, str, str]] = {}

    # ---------- carga ----------
    def load(self, path: str | Path) -> pd.DataFrame:
        path = Path(path)
        raw = self._read(path)
        self.df = self._normalize(raw)
        self.source = path
        self._build_index(self.df)
        return self.df

    def _build_index(self, df: pd.DataFrame) -> None:
        """Converte a base uma única vez e indexa por material: a busca vira consulta a dicionário."""
        from lx02coleta.services.route_service import route_sort_key

        self.positions = self.to_positions(df)
        self._keys = dict(zip(df["row_id"].tolist(),
                              zip(df["centro_key"].tolist(), df["deposito_key"].tolist(),
                                  df["num_especial_key"].tolist())))
        index: dict[str, list[StockPosition]] = {}
        for pos, key in zip(self.positions, df["material_key"].tolist()):
            index.setdefault(key, []).append(pos)
        for lst in index.values():
            lst.sort(key=route_sort_key)
        self.by_material = index

    def keys_of(self, row_id: int) -> tuple[str, str, str]:
        """(centro, depósito, nº especial) normalizados da posição."""
        return self._keys[row_id]

    @property
    def loaded(self) -> bool:
        return self.df is not None

    def summary(self) -> dict:
        if self.df is None:
            return {}
        df = self.df
        return {
            "arquivo": self.source.name if self.source else "",
            "linhas": len(df),
            "materiais": df["material_key"].nunique(),
            "centros": ", ".join(sorted(df["centro"].unique())[:10]),
            "por_classe": df["classe"].value_counts().to_dict(),
        }

    @staticmethod
    def _read(path: Path) -> pd.DataFrame:
        if not path.exists():
            raise LX02LoadError(f"Arquivo não encontrado: {path}")
        ext = path.suffix.lower()
        try:
            if ext in (".xlsx", ".xlsm", ".xls"):
                return pd.read_excel(path, dtype=object)
            if ext in (".csv", ".txt"):
                for enc in ("utf-8-sig", "latin-1"):
                    try:
                        return pd.read_csv(path, dtype=str, sep=None, engine="python", encoding=enc)
                    except UnicodeDecodeError:
                        continue
        except Exception as exc:  # noqa: BLE001 - repassa mensagem amigável
            raise LX02LoadError(f"Falha ao ler {path.name}: {exc}") from exc
        raise LX02LoadError(f"Formato não suportado: {ext} (use .xlsx ou .csv)")

    @staticmethod
    def _normalize(raw: pd.DataFrame) -> pd.DataFrame:
        header_map = {norm_header(c): c for c in raw.columns}
        data = {}
        for field, header in LX02_COLUMNS.items():
            src = header_map.get(norm_header(header))
            if src is None:
                if field in REQUIRED_FIELDS:
                    raise LX02LoadError(f"Coluna obrigatória ausente na planilha: '{header}'")
                data[field] = [""] * len(raw)
            else:
                data[field] = raw[src].tolist()
        df = pd.DataFrame(data)

        text_fields = [f for f in LX02_COLUMNS if f not in ("disponivel", "data_entrada")]
        for f in text_fields:
            df[f] = df[f].map(clean)
        df["disponivel"] = df["disponivel"].map(_to_number)
        df["data_entrada"] = df["data_entrada"].map(_to_date)
        df["estoque_especial"] = df["estoque_especial"].str.upper()
        df["classe"] = df["estoque_especial"].map(
            lambda c: SPECIAL_STOCK_CLASSES.get(c, f"ESPECIAL {c}"))
        for f in KEY_FIELDS:
            df[f"{f}_key"] = df[f].map(norm_key)
        df = df[df["material"] != ""].reset_index(drop=True)
        df["row_id"] = df.index
        return df

    # ---------- conversão ----------
    @staticmethod
    def to_positions(df: pd.DataFrame) -> list[StockPosition]:
        cols = [f for f in StockPosition.__dataclass_fields__]
        return [StockPosition(**{c: r[c] for c in cols}) for r in df[cols].to_dict("records")]


def _to_number(value) -> float:
    text = clean(value)
    if not text:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    # formato brasileiro 1.234,56
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return 0.0


def _to_date(value) -> date | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = clean(value)
    if not text:
        return None
    if text.replace(".", "", 1).isdigit():  # serial do Excel
        return (datetime(1899, 12, 30) + timedelta(days=float(text))).date()
    for f in ("%d/%m/%Y", "%d.%m.%Y", "%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text, f).date()
        except ValueError:
            pass
    parsed = pd.to_datetime(text, dayfirst=True, errors="coerce")
    return None if pd.isna(parsed) else parsed.date()
