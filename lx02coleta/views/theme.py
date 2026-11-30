"""Componentes visuais reutilizáveis (customtkinter): fontes, cards, etiquetas e botões."""
from __future__ import annotations

from functools import lru_cache

import customtkinter as ctk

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


def badge(master, text, bg=None, fg="#FFFFFF", size=10) -> ctk.CTkLabel:
    return ctk.CTkLabel(master, text=f"  {text}  ", fg_color=bg or T["blue"], text_color=fg,
                        corner_radius=6, font=font(size, "bold"), height=22)


def class_pill(master, classe: str) -> ctk.CTkLabel:
    bg, fg = T["class_colors"].get(classe, (T["grey"], T["muted"]))
    return ctk.CTkLabel(master, text=f"  {classe}  ", fg_color=bg, text_color=fg,
                        corner_radius=11, font=font(10, "bold"), height=22)


def button(master, text, command, kind="primary", **kw) -> ctk.CTkButton:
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
