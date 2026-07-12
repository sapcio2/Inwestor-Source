from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from app.config import (
    EXPORTS_DIR,
    USER_DATA_DIR,
    USER_CONFIG_DIR,
    USER_STATE_DIR,
)
from app.database.db import connect, init_schema
from app.services.logging_service import LOG_PATH, log_exception
from app.services.profile_manager import (
    detect_legacy_installations,
    export_profile,
    import_profile,
    migrate_from_legacy,
    profile_paths,
    profile_statistics,
    database_profile_state,
)


class ProfileTab(ttk.Frame):
    def __init__(self, parent, connection, reconnect_callback=None):
        super().__init__(parent, padding=16)
        self.connection = connection
        self.reconnect_callback = reconnect_callback
        self._build()
        self.refresh()

    def _build(self):
        ttk.Label(
            self,
            text="Profil i przenoszenie danych",
            style="Title.TLabel",
        ).pack(anchor="w", pady=(0, 12))

        intro = ttk.Label(
            self,
            text=(
                "Inwestor 2.1 przechowuje program oddzielnie od danych. "
                "Dzięki temu możesz aktualizować aplikację bez kopiowania bazy "
                "i przenosić cały profil jednym plikiem .inv."
            ),
            wraplength=1000,
            justify="left",
        )
        intro.pack(anchor="w", pady=(0, 12))

        actions = ttk.LabelFrame(self, text="Eksport i import", padding=12)
        actions.pack(fill="x", pady=6)

        ttk.Button(
            actions,
            text="Eksportuj profil .inv",
            command=self.export,
            style="Accent.TButton",
        ).grid(row=0, column=0, padx=5, pady=5)

        ttk.Button(
            actions,
            text="Importuj profil .inv",
            command=self.import_file,
        ).grid(row=0, column=1, padx=5, pady=5)

        ttk.Button(
            actions,
            text="Migruj z Inwestora 2.0 / 1.9",
            command=self.migrate_legacy,
        ).grid(row=0, column=2, padx=5, pady=5)

        ttk.Button(
            actions,
            text="Odśwież",
            command=self.refresh,
        ).grid(row=0, column=3, padx=5, pady=5)

        options = ttk.LabelFrame(self, text="Zakres eksportu", padding=12)
        options.pack(fill="x", pady=6)

        self.include_reports = tk.BooleanVar(value=True)
        self.include_backups = tk.BooleanVar(value=False)
        self.include_xtb = tk.BooleanVar(value=True)
        self.include_logs = tk.BooleanVar(value=False)

        for index, (label, variable) in enumerate([
            ("Raporty", self.include_reports),
            ("Backupy", self.include_backups),
            ("Pliki XTB", self.include_xtb),
            ("Logi", self.include_logs),
        ]):
            ttk.Checkbutton(
                options,
                text=label,
                variable=variable,
            ).grid(row=0, column=index, padx=12, pady=5, sticky="w")

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=8)
        self.metrics = {}
        for index, (key, label) in enumerate([
            ("db", "Baza"),
            ("reports", "Raporty"),
            ("backups", "Backupy"),
            ("xtb", "Pliki XTB"),
            ("total", "Łączny rozmiar"),
        ]):
            box = ttk.LabelFrame(metrics, text=label, padding=10)
            box.grid(row=0, column=index, padx=4, sticky="nsew")
            metrics.columnconfigure(index, weight=1)
            var = tk.StringVar(value="—")
            ttk.Label(box, textvariable=var, style="Metric.TLabel").pack()
            self.metrics[key] = var

        paths_box = ttk.LabelFrame(self, text="Lokalizacje danych", padding=12)
        paths_box.pack(fill="x", pady=6)
        self.paths_tree = ttk.Treeview(
            paths_box,
            columns=("name", "path"),
            show="headings",
            height=8,
        )
        self.paths_tree.heading("name", text="Element")
        self.paths_tree.heading("path", text="Ścieżka")
        self.paths_tree.column("name", width=150, anchor="w")
        self.paths_tree.column("path", width=850, anchor="w")
        self.paths_tree.pack(fill="x")

        self.message = tk.StringVar(value="")
        ttk.Label(
            self,
            textvariable=self.message,
            style="Muted.TLabel",
            wraplength=1000,
        ).pack(anchor="w", pady=(10, 0))

    @staticmethod
    def human_size(value):
        value = float(value)
        units = ["B", "KB", "MB", "GB"]
        index = 0
        while value >= 1024 and index < len(units) - 1:
            value /= 1024
            index += 1
        return f"{value:.1f} {units[index]}"

    def refresh(self):
        stats = profile_statistics()
        self.metrics["db"].set(
            self.human_size(stats["database_size"])
            if stats["database_exists"]
            else "brak"
        )
        self.metrics["reports"].set(
            f"{stats['report_count']} / {self.human_size(stats['reports_size'])}"
        )
        self.metrics["backups"].set(
            f"{stats['backup_count']} / {self.human_size(stats['backup_size'])}"
        )
        self.metrics["xtb"].set(
            f"{stats['xtb_count']} / {self.human_size(stats['xtb_size'])}"
        )
        self.metrics["total"].set(self.human_size(stats["total_size"]))

        self.paths_tree.delete(*self.paths_tree.get_children())
        for name, path in profile_paths().items():
            self.paths_tree.insert("", "end", values=(name, path))

    def export(self):
        EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
        destination = filedialog.asksaveasfilename(
            title="Eksport profilu Inwestora",
            initialdir=str(EXPORTS_DIR),
            initialfile="Moj_Portfel.inv",
            defaultextension=".inv",
            filetypes=[("Profil Inwestora", "*.inv")],
        )
        if not destination:
            return

        try:
            result = export_profile(
                Path(destination),
                include_reports=self.include_reports.get(),
                include_backups=self.include_backups.get(),
                include_xtb=self.include_xtb.get(),
                include_logs=self.include_logs.get(),
            )
            self.message.set(
                f"Wyeksportowano profil: {result['path']}"
            )
            messagebox.showinfo(
                "Profil",
                f"Profil zapisano:\n{result['path']}\n\n"
                f"Rozmiar: {self.human_size(result['size_bytes'])}",
            )
            self.refresh()
        except Exception as exc:
            log_exception("Eksport profilu", exc)
            messagebox.showerror(
                "Profil",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )

    def import_file(self):
        source = filedialog.askopenfilename(
            title="Import profilu Inwestora",
            filetypes=[("Profil Inwestora", "*.inv"), ("Wszystkie", "*.*")],
        )
        if not source:
            return

        if not messagebox.askyesno(
            "Import profilu",
            "Import zastąpi aktualną bazę danych. "
            "Przed importem zostanie utworzony backup profilu.\n\nKontynuować?",
        ):
            return

        try:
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
            self.message.set(
                f"Zaimportowano: {', '.join(result['imported'])}"
            )
            messagebox.showinfo(
                "Profil",
                "Profil został zaimportowany.\n\n"
                f"Backup przed importem:\n{result['preimport_backup'] or 'brak'}",
            )
            self.refresh()
        except Exception as exc:
            log_exception("Import profilu", exc)
            messagebox.showerror(
                "Profil",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )

    def migrate_legacy(self):
        candidates = detect_legacy_installations()
        if not candidates:
            messagebox.showinfo(
                "Migracja",
                "Nie znaleziono bazy w ~/Inwestor_2.0 ani ~/Inwestor_1.9.",
            )
            return

        candidate = candidates[0]
        if len(candidates) > 1:
            labels = "\n".join(
                f"• {item['label']}: {item['path']}"
                for item in candidates
            )
            use_20 = messagebox.askyesno(
                "Migracja",
                "Znaleziono kilka wersji:\n\n"
                f"{labels}\n\n"
                "Wybrać najnowszą znalezioną wersję?",
            )
            if not use_20:
                return

        destination_state = database_profile_state(
            Path(profile_paths()["database"])
        )
        overwrite = False

        if destination_state["exists"] and not destination_state["is_empty"]:
            overwrite = messagebox.askyesno(
                "Migracja",
                "Docelowa baza zawiera dane. Przed nadpisaniem zostanie "
                "utworzony backup bazy.\n\n"
                "Nadpisać ją bazą ze starej wersji?",
            )
            if not overwrite:
                return

        try:
            result = migrate_from_legacy(
                Path(candidate["path"]),
                copy_reports=True,
                copy_backups=True,
                copy_xtb=True,
                overwrite_database=overwrite,
                automatic_empty_overwrite=True,
                create_database_backup=True,
            )
            if self.reconnect_callback:
                self.reconnect_callback()
            self.message.set(
                f"Migracja zakończona z {candidate['label']}."
            )
            messagebox.showinfo(
                "Migracja",
                "Migracja zakończona.\n\n"
                f"Przeniesiono: {', '.join(result['migrated'])}\n"
                f"Automatyczne zastąpienie pustej bazy: "
                f"{'tak' if result['automatic_empty_overwrite'] else 'nie'}\n"
                f"Backup poprzedniej bazy: "
                f"{result['database_backup'] or 'nie był potrzebny'}",
            )
            self.refresh()
        except Exception as exc:
            log_exception("Migracja profilu", exc)
            messagebox.showerror(
                "Migracja",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )
