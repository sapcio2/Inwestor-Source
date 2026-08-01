from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter import ttk

from app.services.migration_wizard import MigrationWizard, WizardState


class MigrationWizardDialog(tk.Toplevel):
    def __init__(self, parent, *, source: Path, wizard: MigrationWizard | None = None) -> None:
        super().__init__(parent)
        self.source = Path(source)
        self.wizard = wizard or MigrationWizard(self.source)
        self.result = False
        self.state: WizardState | None = None

        self.title("Kreator migracji profilu")
        self.geometry("720x620")
        self.minsize(640, 520)
        self.transient(parent)

        self.summary_var = tk.StringVar(value="Sprawdzanie backupu…")
        self.path_var = tk.StringVar(value=str(self.source))
        self.version_var = tk.StringVar(value="—")
        self.schema_var = tk.StringVar(value="—")
        self.migration_var = tk.StringVar(value="—")
        self.reason_var = tk.StringVar(value="—")

        self._build()
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self.update_idletasks()
        self._center_over_parent(parent)
        self._inspect()

    def _build(self) -> None:
        container = ttk.Frame(self, padding=18)
        container.pack(fill="both", expand=True)

        ttk.Label(
            container,
            text="Kreator migracji profilu",
            style="Title.TLabel",
        ).pack(anchor="w")

        ttk.Label(
            container,
            text="Sprawdź szczegóły backupu przed zastąpieniem aktualnego profilu.",
            style="Muted.TLabel",
            wraplength=660,
            justify="left",
        ).pack(anchor="w", pady=(4, 14))

        summary = ttk.LabelFrame(container, text="Podsumowanie", padding=12)
        summary.pack(fill="x")
        ttk.Label(
            summary,
            textvariable=self.summary_var,
            wraplength=620,
            justify="left",
        ).pack(anchor="w")

        details = ttk.LabelFrame(container, text="Szczegóły backupu", padding=12)
        details.pack(fill="x", pady=(12, 0))

        for row, (label, variable) in enumerate((
            ("Plik", self.path_var),
            ("Wersja Inwestora", self.version_var),
            ("Schema", self.schema_var),
            ("Migracja", self.migration_var),
            ("Informacja", self.reason_var),
        )):
            ttk.Label(details, text=f"{label}:").grid(
                row=row, column=0, sticky="nw", padx=(0, 12), pady=3
            )
            ttk.Label(
                details,
                textvariable=variable,
                wraplength=520,
                justify="left",
            ).grid(row=row, column=1, sticky="w", pady=3)

        details.columnconfigure(1, weight=1)

        steps_frame = ttk.LabelFrame(container, text="Kroki migracji", padding=12)
        steps_frame.pack(fill="both", expand=True, pady=(12, 0))

        self.steps_list = tk.Listbox(steps_frame, height=10, exportselection=False)
        scrollbar = ttk.Scrollbar(
            steps_frame,
            orient="vertical",
            command=self.steps_list.yview,
        )
        self.steps_list.configure(yscrollcommand=scrollbar.set)
        self.steps_list.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        warning = ttk.LabelFrame(container, text="Ważne", padding=12)
        warning.pack(fill="x", pady=(12, 0))
        ttk.Label(
            warning,
            text=(
                "Przywracanie zastąpi aktualną bazę danych. Przed operacją "
                "zostanie utworzony backup bezpieczeństwa. Restore jest "
                "transakcyjny i w razie błędu zostanie wycofany."
            ),
            wraplength=640,
            justify="left",
        ).pack(anchor="w")

        actions = ttk.Frame(container)
        actions.pack(fill="x", pady=(16, 0))

        self.cancel_button = ttk.Button(actions, text="Anuluj", command=self._cancel)
        self.cancel_button.pack(side="right")

        self.start_button = ttk.Button(
            actions,
            text="Rozpocznij przywracanie",
            command=self._accept,
            style="Accent.TButton",
            state="disabled",
        )
        self.start_button.pack(side="right", padx=(0, 8))

    def _inspect(self) -> None:
        try:
            self.state = self.wizard.inspect()
        except Exception as exc:
            self.summary_var.set("Backup nie może zostać przywrócony.")
            self.reason_var.set(str(exc))
            self.start_button.configure(state="disabled")
            self._fill_steps(())
            return

        manifest = self.state.manifest
        self.version_var.set(str(manifest.get("app_version") or "—"))

        source_schema = self.state.source_schema_version
        target_schema = self.state.target_schema_version
        if source_schema is not None and target_schema is not None:
            schema_text = (
                f"{source_schema} → {target_schema}"
                if self.state.migration_required
                else str(source_schema)
            )
        else:
            schema_text = "—"

        self.schema_var.set(schema_text)
        self.migration_var.set(
            "Wymagana" if self.state.migration_required else "Nie jest wymagana"
        )
        self.reason_var.set(
            str(self.state.migration_analysis.get("reason") or "—")
        )
        self.summary_var.set("Backup jest zgodny i gotowy do przywrócenia.")
        self._fill_steps(self.state.migration_analysis.get("steps", ()))
        self.start_button.configure(state="normal")
        self.start_button.focus_set()

    def _fill_steps(self, steps) -> None:
        self.steps_list.delete(0, "end")
        values = tuple(steps)
        if not values:
            self.steps_list.insert("end", "Migracja schematu nie jest potrzebna.")
            return
        for index, step in enumerate(values, start=1):
            self.steps_list.insert(
                "end",
                f"{index}. Schema {step['from']} → {step['to']}",
            )

    def _accept(self) -> None:
        if self.state is None or not self.state.compatible:
            return
        self.result = True
        self.destroy()

    def _cancel(self) -> None:
        self.result = False
        self.destroy()

    def show(self) -> bool:
        self.grab_set()
        self.wait_window()
        return self.result

    def _center_over_parent(self, parent) -> None:
        try:
            parent.update_idletasks()
            width = self.winfo_width()
            height = self.winfo_height()
            x = parent.winfo_rootx() + max(0, (parent.winfo_width() - width) // 2)
            y = parent.winfo_rooty() + max(0, (parent.winfo_height() - height) // 2)
            self.geometry(f"+{x}+{y}")
        except Exception:
            pass
