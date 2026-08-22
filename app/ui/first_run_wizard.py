from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from app.config import VERSION
from app.services.first_run import (
    discovery_summary,
    save_first_run_state,
)
from app.services.logging_service import LOG_PATH, log_exception
from app.services.profile_manager import (
    import_profile,
    migrate_from_legacy,
)


class FirstRunWizard(tk.Toplevel):
    def __init__(self, parent, reconnect_callback=None):
        super().__init__(parent)
        self.parent = parent
        self.reconnect_callback = reconnect_callback
        self.completed = False
        self.summary = discovery_summary()

        self.title("Inwestor 5.0 RC1 — pierwsze uruchomienie")
        self.geometry("760x560")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.finish_empty)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        ttk.Label(
            self,
            text="Kreator pierwszego uruchomienia",
            style="Title.TLabel",
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(18, 8))

        content = ttk.Frame(self, padding=20)
        content.grid(row=1, column=0, sticky="nsew")
        content.columnconfigure(0, weight=1)

        ttk.Label(
            content,
            text=(
                "Wybierz, skąd Inwestor 5.0 RC1 ma pobrać dane. "
                "Kreator bezpiecznie rozpoznaje pustą bazę utworzoną podczas instalacji."
            ),
            wraplength=700,
            justify="left",
        ).grid(row=0, column=0, sticky="w", pady=(0, 14))

        self.choice = tk.StringVar(value="")

        legacy = self.summary["legacy"]
        row = 1

        for item in legacy:
            ttk.Radiobutton(
                content,
                text=f"Migruj z {item['label']} — {item['path']}",
                variable=self.choice,
                value=f"legacy::{item['path']}",
            ).grid(row=row, column=0, sticky="w", pady=5)
            row += 1

        ttk.Radiobutton(
            content,
            text="Importuj wcześniej wyeksportowany profil .inv",
            variable=self.choice,
            value="profile",
        ).grid(row=row, column=0, sticky="w", pady=5)
        row += 1

        ttk.Radiobutton(
            content,
            text="Utwórz nowy pusty profil",
            variable=self.choice,
            value="empty",
        ).grid(row=row, column=0, sticky="w", pady=5)
        row += 1

        database = self.summary["database"]
        db_text = (
            "nie istnieje"
            if not database["exists"]
            else (
                f"pusta, {database['size_bytes']} B"
                if database["is_empty"]
                else f"zawiera {database['business_rows']} rekordów"
            )
        )

        info = ttk.LabelFrame(content, text="Wykryty stan", padding=10)
        info.grid(row=row, column=0, sticky="ew", pady=(18, 10))
        ttk.Label(
            info,
            text=f"Docelowa baza: {db_text}",
        ).pack(anchor="w")
        ttk.Label(
            info,
            text=f"Znalezione starsze instalacje: {len(legacy)}",
        ).pack(anchor="w")

        buttons = ttk.Frame(self, padding=(20, 10, 20, 18))
        buttons.grid(row=2, column=0, sticky="ew")
        buttons.columnconfigure(0, weight=1)

        ttk.Button(
            buttons,
            text="Anuluj i użyj pustego profilu",
            command=self.finish_empty,
        ).grid(row=0, column=1, padx=5)

        ttk.Button(
            buttons,
            text="Dalej",
            command=self.execute_choice,
            style="Accent.TButton",
        ).grid(row=0, column=2, padx=5)

        self.transient(parent)
        self.grab_set()

        if legacy:
            self.choice.set(f"legacy::{legacy[0]['path']}")
        else:
            self.choice.set("empty")

    def execute_choice(self):
        selected = self.choice.get()

        try:
            if selected.startswith("legacy::"):
                source = Path(selected.split("::", 1)[1])
                result = migrate_from_legacy(
                    source,
                    copy_reports=True,
                    copy_backups=True,
                    copy_xtb=True,
                    overwrite_database=False,
                    automatic_empty_overwrite=True,
                    create_database_backup=True,
                )
                if self.reconnect_callback:
                    self.reconnect_callback()
                save_first_run_state(True, VERSION, "legacy")
                self.completed = True
                messagebox.showinfo(
                    "Pierwsze uruchomienie",
                    "Migracja zakończona.\n\n"
                    f"Przeniesiono: {', '.join(result['migrated'])}\n"
                    f"Automatycznie zastąpiono pustą bazę: "
                    f"{'tak' if result['automatic_empty_overwrite'] else 'nie'}",
                    parent=self,
                )
                self.destroy()
                return

            if selected == "profile":
                source = filedialog.askopenfilename(
                    parent=self,
                    title="Wybierz profil Inwestora",
                    filetypes=[
                        ("Profil Inwestora", "*.inv"),
                        ("Wszystkie", "*.*"),
                    ],
                )
                if not source:
                    return
                result = import_profile(
                    Path(source),
                    replace_database=True,
                    import_reports=True,
                    import_backups=False,
                    import_xtb=True,
                    create_preimport_backup=True,
                )
                if self.reconnect_callback:
                    self.reconnect_callback()
                save_first_run_state(True, VERSION, "profile")
                self.completed = True
                messagebox.showinfo(
                    "Pierwsze uruchomienie",
                    "Profil został zaimportowany.",
                    parent=self,
                )
                self.destroy()
                return

            self.finish_empty()

        except Exception as exc:
            log_exception("Kreator pierwszego uruchomienia", exc)
            messagebox.showerror(
                "Pierwsze uruchomienie",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
                parent=self,
            )

    def finish_empty(self):
        save_first_run_state(True, VERSION, "empty")
        self.completed = True
        self.destroy()
