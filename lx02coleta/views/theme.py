"""Componentes visuais reutilizáveis (PySide6): folha de estilo, rótulos, cards, botões e ícones."""
from __future__ import annotations

from functools import lru_cache

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QFrame, QLabel, QLayout, QPushButton, QWidget

from lx02coleta.config import THEME as T

# Ícones da fonte nativa do Windows (Segoe MDL2 Assets).
ICON_FONT = "Segoe MDL2 Assets"
ICONS = {"search": "", "upload": "", "receipt": "", "close": "",
         "check": "", "arrow": "", "paste": "", "clear": "",
         "pdf": "", "add": "", "new": "", "merge": ""}

ICONS["dashboard"] = ""

ICON_COLORS = {"primary": "#FFFFFF", "blue": "#FFFFFF", "ghost": T["blue"], "danger": T["primary"]}

STYLE = f"""
QWidget {{ font-family: "{T['font']}"; font-size: 13px; color: {T['text']}; }}
QMainWindow, QWidget#page, QDialog, QMessageBox {{ background: {T['bg']}; }}
QToolTip {{ background: {T['card']}; border: 1px solid {T['border']}; }}

QFrame#card {{ background: {T['card']}; border: 1px solid {T['border']}; border-radius: 12px; }}
QFrame#accent {{ background: {T['primary']}; border-radius: 2px; }}

QFrame#sidebar {{ background: {T['blue']}; }}
QFrame#sidebar QLabel {{ background: transparent; color: #C9D6E8; }}
QFrame#sidebar QLabel#brand {{ color: #FFFFFF; font-size: 32px; font-weight: 700; }}
QPushButton#nav {{ background: transparent; color: #FFFFFF; border: none; border-radius: 10px;
    text-align: left; padding: 12px 14px; font-size: 14px; font-weight: 600; }}
QPushButton#nav:hover {{ background: {T['blue_dark']}; }}
QPushButton#nav:checked {{ background: #FFFFFF; color: {T['blue']}; }}

QLabel#h1 {{ font-size: 24px; font-weight: 700; }}
QLabel#h2 {{ font-size: 16px; font-weight: 700; }}
QLabel#muted {{ color: {T['muted']}; font-size: 12px; }}
QLabel#caption {{ color: {T['muted']}; font-size: 11px; font-weight: 600; }}
QLabel#ok {{ color: #1E7B3A; font-size: 12px; }}
QLabel#badge {{ background: {T['blue_soft']}; color: {T['blue']}; border-radius: 6px;
    padding: 4px 10px; font-size: 12px; font-weight: 700; }}

QPushButton {{ border-radius: 8px; padding: 8px 16px; font-weight: 600; }}
QPushButton[kind="primary"] {{ background: {T['primary']}; color: #FFFFFF; border: none; }}
QPushButton[kind="primary"]:hover {{ background: {T['primary_dark']}; }}
QPushButton[kind="blue"] {{ background: {T['blue']}; color: #FFFFFF; border: none; }}
QPushButton[kind="blue"]:hover {{ background: {T['blue_dark']}; }}
QPushButton[kind="ghost"] {{ background: {T['card']}; color: {T['blue']}; border: 1px solid {T['border']}; }}
QPushButton[kind="ghost"]:hover {{ background: {T['blue_soft']}; }}
QPushButton[kind="danger"] {{ background: transparent; border: none; padding: 4px; }}
QPushButton[kind="danger"]:hover {{ background: #FDECEA; }}
QPushButton[kind="blue"]:disabled {{ background: #C5CDD9; color: #FFFFFF; }}

QLineEdit, QComboBox {{ background: {T['card']}; border: 1px solid {T['border']}; border-radius: 6px;
    padding: 5px 8px; }}
QLineEdit:focus, QComboBox:focus {{ border: 1px solid {T['blue']}; }}
QSpinBox {{ min-height: 28px; }}
QComboBox::drop-down {{ border: none; width: 18px; }}
QComboBox QAbstractItemView {{ background: {T['card']}; selection-background-color: {T['blue_soft']};
    selection-color: {T['text']}; }}

QScrollArea {{ background: transparent; border: none; }}
QWidget#grid {{ background: {T['card']}; }}
QWidget#grid QLineEdit, QWidget#grid QComboBox {{ padding: 4px 5px; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 0; }}
QScrollBar::handle {{ background: #C5CDD9; border-radius: 4px; min-height: 30px; min-width: 30px; margin: 1px; }}
QScrollBar::handle:hover {{ background: #9AA5B4; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QTreeWidget, QTableWidget {{ background: {T['card']}; border: 1px solid {T['border']}; border-radius: 8px;
    selection-background-color: {T['blue_soft']}; selection-color: {T['text']}; outline: none; }}
QHeaderView::section {{ background: {T['row']}; color: {T['muted']}; border: none;
    border-bottom: 1px solid {T['border']}; padding: 8px; font-size: 11px; font-weight: 700; }}
QSplitter::handle {{ background: transparent; }}
"""


def fmt(q: float) -> str:
    text = f"{q:.3f}".rstrip("0").rstrip(".")  # sem notação científica em totais grandes
    return text.replace(".", ",")


def num(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def short(text: str, n: int) -> str:
    text = text or ""
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def label(text: str = "", kind: str = "", wrap: bool = False) -> QLabel:
    w = QLabel(text)
    if kind:
        w.setObjectName(kind)
    w.setWordWrap(wrap)
    return w


def card() -> QFrame:
    w = QFrame()
    w.setObjectName("card")
    return w


def accent(width: int) -> QFrame:
    w = QFrame()
    w.setObjectName("accent")
    w.setFixedSize(width, 4)
    return w


@lru_cache(maxsize=None)
def icon(name: str, color: str = "#FFFFFF") -> QIcon:
    """Desenha o glifo da Segoe MDL2 como ícone (gerado em alta resolução: nítido em qualquer zoom)."""
    pix = QPixmap(64, 64)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    font = QFont(ICON_FONT)
    font.setPixelSize(52)
    painter.setFont(font)
    painter.setPen(QColor(color))
    painter.drawText(QRect(0, 0, 64, 64), Qt.AlignmentFlag.AlignCenter, ICONS[name])
    painter.end()
    return QIcon(pix)


def button(text: str, slot=None, kind: str = "primary", icon_name: str | None = None) -> QPushButton:
    b = QPushButton(text)
    b.setProperty("kind", kind)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setAutoDefault(False)
    if icon_name:
        b.setIcon(icon(icon_name, ICON_COLORS[kind]))
        b.setIconSize(QSize(15, 15))
    if slot is not None:
        b.clicked.connect(lambda _checked=False: slot())
    return b


def clear_layout(layout: QLayout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        widget: QWidget | None = item.widget()
        if widget is not None:
            widget.hide()
            widget.deleteLater()
