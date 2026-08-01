from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from app.config import (
    BACKUP_DIR,
    EXPORTS_DIR,
    USER_DATA_DIR,
    USER_CONFIG_DIR,
    USER_STATE_DIR,
)
from app.services.backup_manager import (
    delete_managed_backup,
    open_directory,
)
from app.services.logging_service import (
    LOG_PATH,
    log_exception,
)
from app.services.profile_manager import (
    database_profile_state,
    detect_legacy_installations,
    export_profile,
    import_profile,
    migrate_from_legacy,
    profile_paths,
    profile_statistics,
)
from app.ui.dialogs.migration_progress_dialog import (
    MigrationProgressDialog,
)
from app.ui.dialogs.migration_wizard_dialog import (
    MigrationWizardDialog,
)
from app.ui.backup_center_model import (
    collect_backup_records,
    default_backup_filename,
    format_backup_timestamp,
    inspect_backup_file,
)


class ProfileTab(ttk.Frame):
    def __init__(
        self,
        parent,
        connection,
        reconnect_callback=None,
    ):
        super().__init__(parent, padding=16)
        self.connection = connection
        self.reconnect_callback = reconnect_callback
        self._action_buttons: list[ttk.Button] = []
        self._busy = False
        self._selected_backup_path: Path | None = None
        self._build()
        self.refresh()

    def _build(self):
        ttk.Label(
            self,
            text="Centrum backupów i migracji",
            style="Title.TLabel",
        ).pack(anchor="w", pady=(0, 8))

        ttk.Label(
            self,
            text=(
                "Pełny profil Inwestora możesz zapisać "
                "w jednym pliku .inv i odtworzyć na innym "
                "komputerze lub serwerze."
            ),
            wraplength=1000,
            justify="left",
        ).pack(anchor="w", pady=(0, 12))

        actions = ttk.LabelFrame(
            self,
            text="Główne operacje",
            padding=12,
        )
        actions.pack(fill="x", pady=6)

        self.export_button = ttk.Button(
            actions,
            text="Utwórz backup .inv",
            command=self.export,
            style="Accent.TButton",
        )
        self.export_button.grid(
            row=0,
            column=0,
            padx=5,
            pady=5,
        )

        self.import_button = ttk.Button(
            actions,
            text="Przywróć backup .inv",
            command=self.import_file,
        )
        self.import_button.grid(
            row=0,
            column=1,
            padx=5,
            pady=5,
        )

        self.legacy_button = ttk.Button(
            actions,
            text="Migruj z Inwestora 2.0 / 1.9",
            command=self.migrate_legacy,
        )
        self.legacy_button.grid(
            row=0,
            column=2,
            padx=5,
            pady=5,
        )

        self.refresh_button = ttk.Button(
            actions,
            text="Odśwież",
            command=self.refresh,
        )
        self.refresh_button.grid(
            row=0,
            column=3,
            padx=5,
            pady=5,
        )

        self._action_buttons = [
            self.export_button,
            self.import_button,
            self.legacy_button,
            self.refresh_button,
        ]

        options = ttk.LabelFrame(
            self,
            text="Zakres backupu",
            padding=12,
        )
        options.pack(fill="x", pady=6)

        self.include_reports = tk.BooleanVar(value=True)
        self.include_backups = tk.BooleanVar(value=False)
        self.include_xtb = tk.BooleanVar(value=True)
        self.include_logs = tk.BooleanVar(value=False)

        for index, (label, variable) in enumerate([
            ("Raporty", self.include_reports),
            ("Archiwalne backupy", self.include_backups),
            ("Pliki XTB", self.include_xtb),
            ("Logi", self.include_logs),
        ]):
            ttk.Checkbutton(
                options,
                text=label,
                variable=variable,
            ).grid(
                row=0,
                column=index,
                padx=12,
                pady=5,
                sticky="w",
            )

        progress_frame = ttk.LabelFrame(
            self,
            text="Status operacji",
            padding=12,
        )
        progress_frame.pack(fill="x", pady=6)

        self.status_var = tk.StringVar(
            value="Gotowy"
        )
        ttk.Label(
            progress_frame,
            textvariable=self.status_var,
        ).pack(anchor="w")

        self.progress = ttk.Progressbar(
            progress_frame,
            mode="indeterminate",
        )
        self.progress.pack(
            fill="x",
            pady=(8, 0),
        )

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
            box = ttk.LabelFrame(
                metrics,
                text=label,
                padding=10,
            )
            box.grid(
                row=0,
                column=index,
                padx=4,
                sticky="nsew",
            )
            metrics.columnconfigure(
                index,
                weight=1,
            )
            variable = tk.StringVar(value="—")
            ttk.Label(
                box,
                textvariable=variable,
                style="Metric.TLabel",
            ).pack()
            self.metrics[key] = variable

        history_box = ttk.LabelFrame(
            self,
            text="Ostatnie backupy",
            padding=12,
        )
        history_box.pack(fill="x", pady=6)

        self.history_tree = ttk.Treeview(
            history_box,
            columns=(
                "date",
                "kind",
                "name",
                "size",
                "path",
            ),
            show="headings",
            height=5,
        )
        self.history_tree.heading(
            "date",
            text="Data",
        )
        self.history_tree.heading(
            "kind",
            text="Typ",
        )
        self.history_tree.heading(
            "name",
            text="Plik",
        )
        self.history_tree.heading(
            "size",
            text="Rozmiar",
        )
        self.history_tree.heading(
            "path",
            text="Lokalizacja",
        )
        self.history_tree.column(
            "date",
            width=150,
            anchor="w",
        )
        self.history_tree.column(
            "kind",
            width=110,
            anchor="w",
        )
        self.history_tree.column(
            "name",
            width=240,
            anchor="w",
        )
        self.history_tree.column(
            "size",
            width=100,
            anchor="e",
        )
        self.history_tree.column(
            "path",
            width=520,
            anchor="w",
        )
        self.history_tree.pack(fill="x")
        self.history_tree.bind(
            "<<TreeviewSelect>>",
            self._on_history_selection,
        )
        self.history_tree.bind(
            "<Double-1>",
            lambda _event: self.verify_selected_backup(),
        )

        history_actions = ttk.Frame(history_box)
        history_actions.pack(
            fill="x",
            pady=(8, 0),
        )

        self.verify_button = ttk.Button(
            history_actions,
            text="Sprawdź zaznaczony backup",
            command=self.verify_selected_backup,
        )
        self.verify_button.pack(side="left")

        self.restore_selected_button = ttk.Button(
            history_actions,
            text="Przywróć zaznaczony backup",
            command=self.restore_selected_backup,
        )
        self.restore_selected_button.pack(
            side="left",
            padx=(8, 0),
        )

        self.open_backup_directory_button = ttk.Button(
            history_actions,
            text="Otwórz katalog",
            command=self.open_backup_directory,
        )
        self.open_backup_directory_button.pack(
            side="left",
            padx=(8, 0),
        )

        self.delete_backup_button = ttk.Button(
            history_actions,
            text="Usuń zaznaczony backup",
            command=self.delete_selected_backup,
        )
        self.delete_backup_button.pack(
            side="left",
            padx=(8, 0),
        )

        self._action_buttons.extend([
            self.verify_button,
            self.restore_selected_button,
            self.open_backup_directory_button,
            self.delete_backup_button,
        ])

        details_box = ttk.LabelFrame(
            self,
            text="Szczegóły zaznaczonego backupu",
            padding=12,
        )
        details_box.pack(fill="x", pady=6)

        self.inspection_vars = {}

        detail_fields = [
            ("status", "Status"),
            ("app_version", "Wersja Inwestora"),
            ("schema", "Schema bazy"),
            ("created_at", "Data utworzenia"),
            ("file_count", "Liczba plików"),
            ("profile_id", "Identyfikator profilu"),
            ("reason", "Informacja"),
        ]

        for row, (key, label) in enumerate(
            detail_fields
        ):
            ttk.Label(
                details_box,
                text=f"{label}:",
            ).grid(
                row=row,
                column=0,
                sticky="nw",
                padx=(0, 12),
                pady=2,
            )
            variable = tk.StringVar(value="—")
            ttk.Label(
                details_box,
                textvariable=variable,
                wraplength=780,
                justify="left",
            ).grid(
                row=row,
                column=1,
                sticky="w",
                pady=2,
            )
            self.inspection_vars[key] = variable

        details_box.columnconfigure(
            1,
            weight=1,
        )

        paths_box = ttk.LabelFrame(
            self,
            text="Lokalizacje danych",
            padding=12,
        )
        paths_box.pack(fill="x", pady=6)

        self.paths_tree = ttk.Treeview(
            paths_box,
            columns=("name", "path"),
            show="headings",
            height=6,
        )
        self.paths_tree.heading(
            "name",
            text="Element",
        )
        self.paths_tree.heading(
            "path",
            text="Ścieżka",
        )
        self.paths_tree.column(
            "name",
            width=150,
            anchor="w",
        )
        self.paths_tree.column(
            "path",
            width=850,
            anchor="w",
        )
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

        while (
            value >= 1024
            and index < len(units) - 1
        ):
            value /= 1024
            index += 1

        return f"{value:.1f} {units[index]}"

    def _set_busy(
        self,
        busy: bool,
        message: str = "",
    ) -> None:
        self._busy = bool(busy)
        state = (
            "disabled"
            if self._busy
            else "normal"
        )

        for button in self._action_buttons:
            button.configure(state=state)

        if self._busy:
            self.progress.start(12)
        else:
            self.progress.stop()

        self.status_var.set(
            message
            or (
                "Operacja w toku…"
                if self._busy
                else "Gotowy"
            )
        )
        self.update_idletasks()

    def _refresh_history(self) -> None:
        self.history_tree.delete(
            *self.history_tree.get_children()
        )

        records = collect_backup_records(
            (
                EXPORTS_DIR,
                BACKUP_DIR,
            ),
            limit=25,
            automatic_directory=BACKUP_DIR,
        )

        for record in records:
            item_id = self.history_tree.insert(
                "",
                "end",
                values=(
                    format_backup_timestamp(
                        record.modified_at
                    ),
                    record.kind_label,
                    record.name,
                    self.human_size(
                        record.size_bytes
                    ),
                    str(record.path),
                ),
            )
            self.history_tree.set(
                item_id,
                "path",
                str(record.path),
            )

        self._clear_inspection()

    def _clear_inspection(self) -> None:
        self._selected_backup_path = None

        for variable in self.inspection_vars.values():
            variable.set("—")

    def _selected_history_path(
        self,
    ) -> Path | None:
        selection = self.history_tree.selection()

        if not selection:
            return None

        values = self.history_tree.item(
            selection[0],
            "values",
        )

        if len(values) < 5:
            return None

        path = Path(str(values[4]))

        return path if path.exists() else None

    def _on_history_selection(
        self,
        _event=None,
    ) -> None:
        path = self._selected_history_path()

        if path is None:
            self._clear_inspection()
            return

        self._selected_backup_path = path
        self._show_backup_inspection(path)

    def _show_backup_inspection(
        self,
        path: Path,
    ):
        inspection = inspect_backup_file(path)

        schema_text = (
            str(inspection.schema_version)
            if inspection.schema_version is not None
            else "—"
        )

        if (
            inspection.migration_required
            and inspection.target_schema_version
            is not None
        ):
            schema_text += (
                " → "
                f"{inspection.target_schema_version}"
            )

        self.inspection_vars["status"].set(
            inspection.status_label
        )
        self.inspection_vars["app_version"].set(
            inspection.app_version
        )
        self.inspection_vars["schema"].set(
            schema_text
        )
        self.inspection_vars["created_at"].set(
            inspection.created_at
        )
        self.inspection_vars["file_count"].set(
            str(inspection.file_count)
        )
        self.inspection_vars["profile_id"].set(
            inspection.profile_id
        )
        self.inspection_vars["reason"].set(
            inspection.reason or "—"
        )

        return inspection


    def open_backup_directory(self) -> None:
        path = (
            self._selected_backup_path
            or self._selected_history_path()
        )
        directory = path.parent if path is not None else EXPORTS_DIR

        try:
            open_directory(directory)
        except Exception as exc:
            log_exception("Otwieranie katalogu backupów", exc)
            messagebox.showerror("Katalog backupów", str(exc))

    def delete_selected_backup(self) -> None:
        path = (
            self._selected_backup_path
            or self._selected_history_path()
        )

        if path is None:
            messagebox.showwarning(
                "Usuwanie backupu",
                "Najpierw zaznacz backup na liście.",
            )
            return

        if not messagebox.askyesno(
            "Usuwanie backupu",
            "Czy na pewno usunąć ten backup?\n\n"
            f"{path.name}\n\n"
            "Tej operacji nie można cofnąć.",
        ):
            return

        try:
            deleted = delete_managed_backup(
                path,
                directories=(EXPORTS_DIR, BACKUP_DIR),
            )
            self.message.set(f"Usunięto backup: {deleted.name}")
            self.status_var.set("Backup usunięty")
            self._refresh_history()
        except Exception as exc:
            log_exception("Usuwanie backupu", exc)
            messagebox.showerror("Usuwanie backupu", str(exc))

    def verify_selected_backup(self) -> None:
        path = (
            self._selected_backup_path
            or self._selected_history_path()
        )

        if path is None:
            messagebox.showwarning(
                "Sprawdzanie backupu",
                "Najpierw zaznacz backup na liście.",
            )
            return

        self._set_busy(
            True,
            "Sprawdzanie manifestu i zgodności backupu…",
        )

        try:
            inspection = self._show_backup_inspection(
                path
            )
            self.status_var.set(
                inspection.status_label
            )

            if inspection.status == "error":
                messagebox.showerror(
                    "Sprawdzanie backupu",
                    "Backup jest uszkodzony lub "
                    "nieprawidłowy.\n\n"
                    f"{inspection.reason}",
                )
            elif not inspection.compatible:
                messagebox.showwarning(
                    "Sprawdzanie backupu",
                    "Backup nie jest zgodny z tą "
                    "wersją programu.\n\n"
                    f"{inspection.reason}",
                )
            else:
                messagebox.showinfo(
                    "Sprawdzanie backupu",
                    f"Status: {inspection.status_label}\n"
                    f"Wersja: {inspection.app_version}\n"
                    f"Schema: "
                    f"{inspection.schema_version}\n"
                    f"Liczba plików: "
                    f"{inspection.file_count}",
                )
        finally:
            self._set_busy(
                False,
                self.status_var.get(),
            )

    def restore_selected_backup(self) -> None:
        path = (
            self._selected_backup_path
            or self._selected_history_path()
        )

        if path is None:
            messagebox.showwarning(
                "Przywracanie profilu",
                "Najpierw zaznacz backup na liście.",
            )
            return

        inspection = self._show_backup_inspection(path)

        if not inspection.compatible:
            messagebox.showerror(
                "Przywracanie profilu",
                "Tego backupu nie można bezpiecznie "
                "przywrócić.\n\n"
                f"{inspection.reason}",
            )
            return

        self._restore_from_path(path)

    def refresh(self):
        stats = profile_statistics()

        self.metrics["db"].set(
            self.human_size(
                stats["database_size"]
            )
            if stats["database_exists"]
            else "brak"
        )
        self.metrics["reports"].set(
            f"{stats['report_count']} / "
            f"{self.human_size(stats['reports_size'])}"
        )
        self.metrics["backups"].set(
            f"{stats['backup_count']} / "
            f"{self.human_size(stats['backup_size'])}"
        )
        self.metrics["xtb"].set(
            f"{stats['xtb_count']} / "
            f"{self.human_size(stats['xtb_size'])}"
        )
        self.metrics["total"].set(
            self.human_size(stats["total_size"])
        )

        self.paths_tree.delete(
            *self.paths_tree.get_children()
        )

        for name, path in profile_paths().items():
            self.paths_tree.insert(
                "",
                "end",
                values=(name, path),
            )

        self._refresh_history()

    def export(self):
        EXPORTS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )
        destination = filedialog.asksaveasfilename(
            title="Utwórz backup Inwestora",
            initialdir=str(EXPORTS_DIR),
            initialfile=default_backup_filename(),
            defaultextension=".inv",
            filetypes=[
                ("Backup Inwestora", "*.inv"),
            ],
        )

        if not destination:
            return

        self._set_busy(
            True,
            "Tworzenie i weryfikacja backupu…",
        )

        try:
            result = export_profile(
                Path(destination),
                include_reports=(
                    self.include_reports.get()
                ),
                include_backups=(
                    self.include_backups.get()
                ),
                include_xtb=(
                    self.include_xtb.get()
                ),
                include_logs=(
                    self.include_logs.get()
                ),
            )

            manifest = result.get(
                "manifest",
                {},
            )
            schema = manifest.get(
                "database_schema_version",
                "—",
            )
            file_count = manifest.get(
                "file_count",
                "—",
            )

            self.message.set(
                "Backup utworzony: "
                f"{result['path']} | "
                f"schema {schema} | "
                f"{file_count} plików"
            )
            self.status_var.set(
                "Backup utworzony poprawnie"
            )

            messagebox.showinfo(
                "Backup profilu",
                "Backup został utworzony "
                "i zweryfikowany.\n\n"
                f"Plik:\n{result['path']}\n\n"
                f"Rozmiar: "
                f"{self.human_size(result['size_bytes'])}\n"
                f"Schema: {schema}\n"
                f"Liczba plików: {file_count}",
            )
            self.refresh()

        except Exception as exc:
            log_exception(
                "Eksport profilu",
                exc,
            )
            self.status_var.set(
                "Błąd tworzenia backupu"
            )
            messagebox.showerror(
                "Backup profilu",
                f"{exc}\n\n"
                f"Szczegóły zapisano w:\n"
                f"{LOG_PATH}",
            )

        finally:
            self._set_busy(
                False,
                self.status_var.get(),
            )

    def import_file(self):
        source = filedialog.askopenfilename(
            title="Przywróć backup Inwestora",
            filetypes=[
                ("Backup Inwestora", "*.inv"),
                ("Wszystkie", "*.*"),
            ],
        )

        if not source:
            return

        self._restore_from_path(Path(source))

    def _restore_from_path(
        self,
        source: Path,
    ) -> None:
        dialog = MigrationWizardDialog(
            self,
            source=Path(source),
        )

        if not dialog.show():
            return

        wizard = dialog.wizard

        self._set_busy(
            True,
            "Przywracanie profilu w tle…",
        )

        try:
            progress_dialog = MigrationProgressDialog(
                self,
                wizard=wizard,
            )
            state = progress_dialog.show()

            if state is None:
                return

            result = state.restore_result

            if self.reconnect_callback:
                self.reconnect_callback()

            migration = result.get(
                "migration",
                {},
            )
            schema_before = migration.get(
                "schema_before",
            )
            schema_after = migration.get(
                "schema_after",
            )

            migration_text = (
                f"\nMigracja schematu: "
                f"{schema_before} → {schema_after}"
                if migration.get("executed")
                else "\nMigracja schematu: nie była potrzebna"
            )

            self.message.set(
                "Przywrócono: "
                f"{', '.join(result['imported'])}"
            )
            self.status_var.set(
                "Profil przywrócony poprawnie"
            )

            messagebox.showinfo(
                "Przywracanie profilu",
                "Profil został przywrócony.\n\n"
                f"Backup bezpieczeństwa:\n"
                f"{result['preimport_backup'] or 'brak'}"
                f"{migration_text}",
            )
            self.refresh()

        except Exception as exc:
            log_exception(
                "Import profilu",
                exc,
            )
            self.status_var.set(
                "Błąd przywracania profilu"
            )
            messagebox.showerror(
                "Przywracanie profilu",
                f"{exc}\n\n"
                f"Szczegóły zapisano w:\n"
                f"{LOG_PATH}",
            )

        finally:
            self._set_busy(
                False,
                self.status_var.get(),
            )

    def migrate_legacy(self):
        candidates = detect_legacy_installations()

        if not candidates:
            messagebox.showinfo(
                "Migracja",
                "Nie znaleziono bazy w "
                "~/Inwestor_2.0 ani ~/Inwestor_1.9.",
            )
            return

        candidate = candidates[0]

        if len(candidates) > 1:
            labels = "\n".join(
                f"• {item['label']}: "
                f"{item['path']}"
                for item in candidates
            )
            use_latest = messagebox.askyesno(
                "Migracja",
                "Znaleziono kilka wersji:\n\n"
                f"{labels}\n\n"
                "Wybrać najnowszą znalezioną wersję?",
            )

            if not use_latest:
                return

        destination_state = database_profile_state(
            Path(profile_paths()["database"])
        )
        overwrite = False

        if (
            destination_state["exists"]
            and not destination_state["is_empty"]
        ):
            overwrite = messagebox.askyesno(
                "Migracja",
                "Docelowa baza zawiera dane. "
                "Przed nadpisaniem zostanie "
                "utworzony backup bazy.\n\n"
                "Nadpisać ją bazą ze starej wersji?",
            )

            if not overwrite:
                return

        self._set_busy(
            True,
            "Migracja danych ze starej wersji…",
        )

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
                "Migracja zakończona z "
                f"{candidate['label']}."
            )
            self.status_var.set(
                "Migracja zakończona poprawnie"
            )

            messagebox.showinfo(
                "Migracja",
                "Migracja zakończona.\n\n"
                f"Przeniesiono: "
                f"{', '.join(result['migrated'])}\n"
                "Automatyczne zastąpienie pustej "
                "bazy: "
                f"{'tak' if result['automatic_empty_overwrite'] else 'nie'}\n"
                "Backup poprzedniej bazy: "
                f"{result['database_backup'] or 'nie był potrzebny'}",
            )
            self.refresh()

        except Exception as exc:
            log_exception(
                "Migracja profilu",
                exc,
            )
            self.status_var.set(
                "Błąd migracji"
            )
            messagebox.showerror(
                "Migracja",
                f"{exc}\n\n"
                f"Szczegóły zapisano w:\n"
                f"{LOG_PATH}",
            )

        finally:
            self._set_busy(
                False,
                self.status_var.get(),
            )
