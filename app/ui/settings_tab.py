from __future__ import annotations

import json
import tkinter as tk
from tkinter import messagebox, ttk

from app.config import CONFIG_PATH, USER_DATA_DIR, USER_STATE_DIR
from app.database.db import connect, init_schema
from app.database.migrations import TARGET_SCHEMA_VERSION


class SettingsTab(ttk.Frame):
    def __init__(
        self,
        parent,
        connection,
        theme_callback=None,
        initial_theme="light",
    ):
        super().__init__(parent, padding=16)
        self.connection = connection
        self.theme_callback = theme_callback
        self.initial_theme = (
            initial_theme
            if initial_theme in {"light", "dark"}
            else "light"
        )
        self._build()
        self.refresh()

    def _build(self):
        ttk.Label(
            self,
            text="Ustawienia aplikacji",
            style="Title.TLabel",
        ).pack(anchor="w", pady=(0, 12))

        appearance = ttk.LabelFrame(self, text="Wygląd", padding=12)
        appearance.pack(fill="x", pady=6)

        ttk.Label(appearance, text="Motyw").grid(
            row=0, column=0, sticky="w", padx=5, pady=5
        )
        self.theme_var = tk.StringVar(
            value=self.initial_theme,
        )
        ttk.Combobox(
            appearance,
            textvariable=self.theme_var,
            state="readonly",
            values=["light", "dark"],
            width=12,
        ).grid(row=0, column=1, padx=5, pady=5)
        ttk.Button(
            appearance,
            text="Zastosuj",
            command=self.apply_theme,
        ).grid(row=0, column=2, padx=8)

        database = ttk.LabelFrame(self, text="Baza i aplikacja", padding=12)
        database.pack(fill="x", pady=6)
        self.db_status = tk.StringVar(value="—")
        self.schema_status = tk.StringVar(value="—")
        self.config_status = tk.StringVar(value=str(CONFIG_PATH))

        for row, (label, var) in enumerate([
            ("Połączenie SQLite", self.db_status),
            ("Wersja schematu", self.schema_status),
            ("Plik konfiguracji", self.config_status),
            ("Katalog danych", tk.StringVar(value=str(USER_DATA_DIR))),
            ("Katalog logów", tk.StringVar(value=str(USER_STATE_DIR))),
        ]):
            ttk.Label(database, text=label).grid(
                row=row, column=0, sticky="w", padx=5, pady=5
            )
            ttk.Label(database, textvariable=var).grid(
                row=row, column=1, sticky="w", padx=12, pady=5
            )

        ttk.Button(
            database,
            text="Sprawdź bazę",
            command=self.refresh,
        ).grid(row=3, column=0, padx=5, pady=8, sticky="w")

        info = ttk.LabelFrame(self, text="Inwestor 2.0", padding=12)
        info.pack(fill="x", pady=6)
        ttk.Label(
            info,
            text=(
                "Wersja 2.0 zachowuje zgodność z bazą 1.9, ale porządkuje "
                "interfejs, nawigację, instalację i codzienny przepływ pracy."
            ),
            wraplength=900,
            justify="left",
        ).pack(anchor="w")

    def apply_theme(self):
        if self.theme_callback:
            self.theme_callback(self.theme_var.get())

    def refresh(self):
        try:
            self.connection.execute("SELECT 1").fetchone()
            self.db_status.set("AKTYWNE")
        except Exception:
            try:
                self.connection = connect()
                init_schema(self.connection)
                self.db_status.set("PONOWNIE POŁĄCZONO")
            except Exception as exc:
                self.db_status.set(f"BŁĄD: {exc}")

        try:
            row = self.connection.execute(
                "SELECT COALESCE(MAX(version),0) AS version "
                "FROM schema_migrations"
            ).fetchone()
            current = int(row["version"] if row else 0)
            self.schema_status.set(
                f"{current} / docelowo {TARGET_SCHEMA_VERSION}"
            )
        except Exception as exc:
            self.schema_status.set(f"BŁĄD: {exc}")
