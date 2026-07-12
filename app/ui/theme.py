from __future__ import annotations

import tkinter as tk
from tkinter import ttk


LIGHT = {
    "background": "#f4f6f8",
    "surface": "#ffffff",
    "surface_alt": "#eef2f5",
    "text": "#1f2933",
    "muted": "#5f6b76",
    "accent": "#2457a7",
    "accent_hover": "#1d4788",
    "border": "#d7dde3",
    "positive": "#d9ead3",
    "warning": "#fff2cc",
    "negative": "#f4cccc",
}

DARK = {
    "background": "#151a20",
    "surface": "#20262d",
    "surface_alt": "#29313a",
    "text": "#eef2f6",
    "muted": "#aeb8c2",
    "accent": "#6ca0ff",
    "accent_hover": "#8ab4ff",
    "border": "#3a444e",
    "positive": "#294d36",
    "warning": "#5a4c20",
    "negative": "#5a2929",
}


class ThemeManager:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.mode = "light"
        self.style = ttk.Style(root)
        self.style.theme_use("clam")

    def apply(self, mode: str) -> None:
        self.mode = mode if mode in {"light", "dark"} else "light"
        colors = DARK if self.mode == "dark" else LIGHT

        self.root.configure(background=colors["background"])

        self.style.configure(
            ".",
            background=colors["background"],
            foreground=colors["text"],
            fieldbackground=colors["surface"],
            bordercolor=colors["border"],
            lightcolor=colors["border"],
            darkcolor=colors["border"],
            font=("DejaVu Sans", 10),
        )
        self.style.configure(
            "TFrame",
            background=colors["background"],
        )
        self.style.configure(
            "Surface.TFrame",
            background=colors["surface"],
        )
        self.style.configure(
            "Sidebar.TFrame",
            background=colors["surface_alt"],
        )
        self.style.configure(
            "TLabel",
            background=colors["background"],
            foreground=colors["text"],
        )
        self.style.configure(
            "Surface.TLabel",
            background=colors["surface"],
            foreground=colors["text"],
        )
        self.style.configure(
            "Muted.TLabel",
            background=colors["background"],
            foreground=colors["muted"],
        )
        self.style.configure(
            "Title.TLabel",
            background=colors["background"],
            foreground=colors["text"],
            font=("DejaVu Sans", 20, "bold"),
        )
        self.style.configure(
            "Metric.TLabel",
            background=colors["surface"],
            foreground=colors["text"],
            font=("DejaVu Sans", 15, "bold"),
        )
        self.style.configure(
            "TButton",
            background=colors["surface_alt"],
            foreground=colors["text"],
            bordercolor=colors["border"],
            padding=(10, 7),
        )
        self.style.map(
            "TButton",
            background=[
                ("active", colors["accent"]),
                ("pressed", colors["accent_hover"]),
            ],
            foreground=[
                ("active", "#ffffff"),
                ("pressed", "#ffffff"),
            ],
        )
        self.style.configure(
            "Accent.TButton",
            background=colors["accent"],
            foreground="#ffffff",
            padding=(12, 8),
        )
        self.style.map(
            "Accent.TButton",
            background=[
                ("active", colors["accent_hover"]),
                ("pressed", colors["accent_hover"]),
            ],
        )
        self.style.configure(
            "Nav.TButton",
            anchor="w",
            background=colors["surface_alt"],
            foreground=colors["text"],
            borderwidth=0,
            padding=(14, 9),
        )
        self.style.map(
            "Nav.TButton",
            background=[
                ("active", colors["accent"]),
                ("pressed", colors["accent_hover"]),
            ],
            foreground=[
                ("active", "#ffffff"),
                ("pressed", "#ffffff"),
            ],
        )
        self.style.configure(
            "TLabelframe",
            background=colors["background"],
            foreground=colors["text"],
            bordercolor=colors["border"],
        )
        self.style.configure(
            "TLabelframe.Label",
            background=colors["background"],
            foreground=colors["text"],
        )
        self.style.configure(
            "Treeview",
            background=colors["surface"],
            fieldbackground=colors["surface"],
            foreground=colors["text"],
            rowheight=26,
            bordercolor=colors["border"],
        )
        self.style.configure(
            "Treeview.Heading",
            background=colors["surface_alt"],
            foreground=colors["text"],
            relief="flat",
            padding=(6, 6),
            font=("DejaVu Sans", 9, "bold"),
        )
        self.style.map(
            "Treeview",
            background=[("selected", colors["accent"])],
            foreground=[("selected", "#ffffff")],
        )
        self.style.configure(
            "TNotebook",
            background=colors["background"],
            borderwidth=0,
        )
        self.style.configure(
            "Hidden.TNotebook",
            background=colors["background"],
            borderwidth=0,
        )
        self.style.layout("Hidden.TNotebook.Tab", [])
        self.style.configure(
            "TEntry",
            fieldbackground=colors["surface"],
            foreground=colors["text"],
        )
        self.style.configure(
            "TCombobox",
            fieldbackground=colors["surface"],
            foreground=colors["text"],
        )
        self.style.configure(
            "TProgressbar",
            background=colors["accent"],
            troughcolor=colors["surface_alt"],
        )

        self._recolor_text_widgets(self.root, colors)

    def _recolor_text_widgets(self, widget, colors):
        for child in widget.winfo_children():
            if isinstance(child, tk.Text):
                child.configure(
                    background=colors["surface"],
                    foreground=colors["text"],
                    insertbackground=colors["text"],
                    selectbackground=colors["accent"],
                    selectforeground="#ffffff",
                    relief="flat",
                    highlightthickness=1,
                    highlightbackground=colors["border"],
                )
            self._recolor_text_widgets(child, colors)
