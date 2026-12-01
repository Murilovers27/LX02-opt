"""Componentes visuais reutilizáveis (customtkinter): fontes, cards, etiquetas e botões."""
from __future__ import annotations

from functools import lru_cache

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont

from lx02coleta.config import THEME as T


def setup() -> None:
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")


@lru_cache(maxsize=None)
def font(size: int = 12, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family=T["font"], size=size, weight=weight)


def fmt(q: float) -> str:
    return f"{q:g}".replace(".", ",")


def card(master, **kw) -> ctk.CTkFrame:
    opts = dict(fg_color=T["card"], corner_radius=12, border_width=1, border_color=T["border"])
    opts.update(kw)
    return ctk.CTkFrame(master, **opts)


def label(master, text="", size=12, weight="normal", color=None, **kw) -> ctk.CTkLabel:
    return ctk.CTkLabel(master, text=text, font=font(size, weight), text_color=color or T["text"], **kw)


def muted(master, text="", size=11, **kw) -> ctk.CTkLabel:
    return label(master, text, size=size, color=T["muted"], **kw)


def badge(master, text, bg=None, fg="#FFFFFF", size=10, icon=None) -> ctk.CTkLabel:
    img = icon_image(icon, size + 2, fg) if icon else None
    return ctk.CTkLabel(master, text=f" {text}  " if img else f"  {text}  ", fg_color=bg or T["blue"],
                        text_color=fg, corner_radius=6, font=font(size, "bold"), height=22,
                        image=img, compound="left")


def class_pill(master, classe: str) -> ctk.CTkLabel:
    bg, fg = T["class_colors"].get(classe, (T["grey"], T["muted"]))
    return ctk.CTkLabel(master, text=f"  {classe}  ", fg_color=bg, text_color=fg,
                        corner_radius=11, font=font(10, "bold"), height=22)


def button(master, text, command, kind="primary", icon=None, icon_side="left", **kw) -> ctk.CTkButton:
    styles = {
        "primary": dict(fg_color=T["primary"], hover_color=T["primary_dark"], text_color="#FFFFFF"),
        "blue": dict(fg_color=T["blue"], hover_color=T["blue_dark"], text_color="#FFFFFF"),
        "ghost": dict(fg_color=T["card"], hover_color=T["blue_soft"], text_color=T["blue"],
                      border_width=1, border_color=T["border"]),
        "danger_ghost": dict(fg_color="transparent", hover_color="#FDECEA", text_color=T["primary"]),
    }
    opts = dict(height=36, corner_radius=8, font=font(12, "bold"))
    opts.update(styles[kind])
    opts.update(kw)
    if icon:
        opts.update(image=icon_image(icon, 15, opts["text_color"]), compound=icon_side)
        text = f" {text}" if icon_side == "left" and text else (f"{text} " if text else "")
    return ctk.CTkButton(master, text=text, command=command, **opts)


def entry(master, placeholder="", width=120, **kw) -> ctk.CTkEntry:
    opts = dict(height=32, corner_radius=6, border_width=1, border_color=T["border"],
                fg_color=T["card"], text_color=T["text"], font=font(12))
    opts.update(kw)
    return ctk.CTkEntry(master, placeholder_text=placeholder, width=width, **opts)


def stat_tile(master, title: str, value: str, color: str) -> ctk.CTkFrame:
    tile = card(master)
    ctk.CTkFrame(tile, fg_color=color, height=4, corner_radius=2).pack(fill="x", padx=14, pady=(12, 0))
    label(tile, value, 26, "bold", color=color).pack(anchor="w", padx=14, pady=(6, 0))
    muted(tile, title).pack(anchor="w", padx=14, pady=(0, 12))
    return tile


def clear(frame) -> None:
    for child in frame.winfo_children():
        child.destroy()


# Ícones da fonte nativa do Windows (Segoe MDL2 Assets): nítidos e alinhados, ao contrário dos emojis.
ICON_FONT = "Segoe MDL2 Assets"
ICONS = {"search": "", "upload": "", "receipt": "", "close": "",
         "check": "", "arrow": "", "paste": "", "clear": "",
         "pdf": "", "add": "", "new": ""}


@lru_cache(maxsize=None)
def icon_font(size: int = 14) -> ctk.CTkFont:
    return ctk.CTkFont(family=ICON_FONT, size=size)


def icon(master, name: str, size=14, color=None, **kw) -> ctk.CTkLabel:
    return ctk.CTkLabel(master, text=ICONS[name], font=icon_font(size), text_color=color or T["text"], **kw)


@lru_cache(maxsize=None)
def icon_image(name: str, size: int = 16, color: str = "#FFFFFF"):
    """Ícone da Segoe MDL2 desenhado como imagem: pode ser usado junto com texto em botões."""
    px = size * 3  # desenha maior e reduz: bordas suaves
    try:
        fnt = ImageFont.truetype("segmdl2.ttf", int(px * 0.78))
    except OSError:
        return None
    img = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((px / 2, px / 2), ICONS[name], font=fnt, fill=color, anchor="mm")
    return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))


def num(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def short(text: str, n: int) -> str:
    text = text or ""
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


class Buffered:
    """Redesenha uma lista sem piscar: monta o conteúdo novo escondido e só troca quando pronto.

    O conteúdo antigo continua na tela enquanto o novo é montado; a troca acontece de uma vez.
    """

    def __init__(self, parent, scroll_frame=None):
        self.parent = parent
        self.scroll = scroll_frame
        self.current = None
        self.pending = None

    def begin(self) -> ctk.CTkFrame:
        if self.pending is not None:
            self.pending.destroy()
        self.pending = ctk.CTkFrame(self.parent, fg_color="transparent")
        return self.pending

    def commit(self, keep_scroll=False) -> None:
        if self.pending is None:
            return
        canvas = getattr(self.scroll, "_parent_canvas", None)
        pos = canvas.yview()[0] if canvas is not None and keep_scroll else 0.0
        self.pending.pack(fill="x")
        if self.current is not None:
            self.current.destroy()
        self.current, self.pending = self.pending, None
        if canvas is not None:
            canvas.update_idletasks()
            canvas.yview_moveto(pos)
