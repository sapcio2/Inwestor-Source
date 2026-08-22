from __future__ import annotations

import sqlite3
import tkinter as tk
from tkinter import ttk

from app.core.services.identity import IdentityError, IdentityService, UserRole
from app.database.db import connect, init_schema


def _user_count(connection: sqlite3.Connection) -> int:
    row = connection.execute("SELECT COUNT(*) FROM auth_users").fetchone()
    return int(row[0])


def needs_first_admin(connection: sqlite3.Connection) -> bool:
    return _user_count(connection) == 0


class FirstAdminDialog:
    def __init__(self) -> None:
        self.created = False
        self.root = tk.Tk()
        self.root.title("Inwestor 5.0 RC1 — pierwsze uruchomienie")
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self._cancel)

        outer = ttk.Frame(self.root, padding=24)
        outer.grid(row=0, column=0, sticky="nsew")

        ttk.Label(
            outer,
            text="Pierwsze uruchomienie",
            font=("TkDefaultFont", 15, "bold"),
        ).grid(row=0, column=0, columnspan=2, sticky="w")

        ttk.Label(
            outer,
            text=(
                "Utwórz pierwsze konto administratora.\n"
                "To okno pojawia się tylko wtedy, gdy baza nie zawiera użytkowników."
            ),
            justify="left",
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 18))

        self.username = tk.StringVar(value="admin")
        self.display_name = tk.StringVar(value="Administrator")
        self.password = tk.StringVar()
        self.password_repeat = tk.StringVar()
        self.error = tk.StringVar()

        fields = (
            ("Nazwa użytkownika", self.username, False),
            ("Nazwa wyświetlana", self.display_name, False),
            ("Hasło", self.password, True),
            ("Powtórz hasło", self.password_repeat, True),
        )

        first_entry = None
        for row, (label, variable, secret) in enumerate(fields, start=2):
            ttk.Label(outer, text=label).grid(
                row=row, column=0, sticky="w", padx=(0, 14), pady=5
            )
            entry = ttk.Entry(
                outer,
                textvariable=variable,
                width=34,
                show="*" if secret else "",
            )
            entry.grid(row=row, column=1, sticky="ew", pady=5)
            if first_entry is None:
                first_entry = entry

        ttk.Label(
            outer,
            text="Hasło: minimum 12 znaków, mała litera, wielka litera i cyfra.",
            justify="left",
        ).grid(row=6, column=0, columnspan=2, sticky="w", pady=(8, 4))

        ttk.Label(
            outer,
            textvariable=self.error,
            foreground="#b00020",
            justify="left",
            wraplength=430,
        ).grid(row=7, column=0, columnspan=2, sticky="w", pady=(4, 8))

        buttons = ttk.Frame(outer)
        buttons.grid(row=8, column=0, columnspan=2, sticky="e", pady=(8, 0))

        ttk.Button(buttons, text="Anuluj", command=self._cancel).grid(
            row=0, column=0, padx=(0, 8)
        )
        ttk.Button(
            buttons,
            text="Utwórz administratora",
            command=self._create,
        ).grid(row=0, column=1)

        self.root.bind("<Return>", lambda _event: self._create())
        self.root.bind("<Escape>", lambda _event: self._cancel())

        self.root.update_idletasks()
        width = self.root.winfo_reqwidth()
        height = self.root.winfo_reqheight()
        x = max(0, (self.root.winfo_screenwidth() - width) // 2)
        y = max(0, (self.root.winfo_screenheight() - height) // 2)
        self.root.geometry(f"+{x}+{y}")

        if first_entry is not None:
            first_entry.focus_set()
            first_entry.selection_range(0, "end")

    def _create(self) -> None:
        username = self.username.get().strip()
        display_name = self.display_name.get().strip()
        password = self.password.get()
        repeated = self.password_repeat.get()

        if password != repeated:
            self.error.set("Hasła nie są identyczne.")
            return

        connection = connect()
        try:
            init_schema(connection)
            if not needs_first_admin(connection):
                self.error.set(
                    "Konto użytkownika już istnieje. "
                    "Kreator pierwszego uruchomienia został zablokowany."
                )
                return

            user = IdentityService(connection).create_user(
                username=username,
                password=password,
                display_name=display_name,
                role=UserRole.ADMIN,
                enabled=True,
                must_change_password=False,
            )
        except IdentityError as exc:
            self.error.set(str(exc))
            return
        finally:
            connection.close()

        self.created = True
        print("FIRST ADMIN USER CREATED")
        print(f"ID: {user.id}")
        print(f"Username: {user.username}")
        print(f"Role: {user.role}")
        self.root.destroy()

    def _cancel(self) -> None:
        self.created = False
        self.root.destroy()

    def run(self) -> bool:
        self.root.mainloop()
        return self.created


def ensure_first_admin(*, dialog_factory=FirstAdminDialog) -> bool:
    connection = connect()
    try:
        init_schema(connection)
        required = needs_first_admin(connection)
    finally:
        connection.close()

    if not required:
        return True

    return bool(dialog_factory().run())
