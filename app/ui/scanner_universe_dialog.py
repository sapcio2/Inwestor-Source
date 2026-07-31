from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.core.services.scanner_universe_import_service import (
    default_provider_ticker as service_default_provider_ticker,
    import_group,
    import_watchlist,
)
from app.core.services.watchlist_service import WatchlistService
from app.data.watchlist_groups import get_group_names
from app.services.scanner import read_universe_all, write_universe


WATCHLIST_SOURCE = "Aktywna Watchlista"


def default_provider_ticker(ticker: str, market: str) -> str:
    """Zachowuje publiczne API używane przez wcześniejsze testy."""
    return service_default_provider_ticker(ticker, market)


class CompanyEditor(tk.Toplevel):
    def __init__(self, parent, row=None):
        super().__init__(parent)
        self.title("Spółka skanera")
        self.resizable(False, False)
        self.transient(parent)
        self.result = None
        row = row or {}
        self.vars = {
            "ticker": tk.StringVar(value=row.get("ticker", "")),
            "name": tk.StringVar(value=row.get("name", "")),
            "market": tk.StringVar(value=row.get("market", "GPW")),
            "currency": tk.StringVar(value=row.get("currency", "PLN")),
            "provider_ticker": tk.StringVar(
                value=row.get("provider_ticker", "")
            ),
        }
        self.enabled = tk.BooleanVar(
            value=str(row.get("enabled", "1")) == "1"
        )

        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)

        labels = [
            ("Ticker", "ticker"),
            ("Nazwa", "name"),
            ("Rynek", "market"),
            ("Waluta", "currency"),
            ("Ticker dostawcy", "provider_ticker"),
        ]
        for row_index, (label, key) in enumerate(labels):
            ttk.Label(frame, text=label).grid(
                row=row_index,
                column=0,
                sticky="w",
                padx=(0, 10),
                pady=4,
            )
            ttk.Entry(
                frame,
                textvariable=self.vars[key],
                width=34,
            ).grid(
                row=row_index,
                column=1,
                sticky="ew",
                pady=4,
            )

        ttk.Checkbutton(
            frame,
            text="Aktywna",
            variable=self.enabled,
        ).grid(
            row=5,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(6, 4),
        )

        buttons = ttk.Frame(frame)
        buttons.grid(
            row=6,
            column=0,
            columnspan=2,
            sticky="e",
            pady=(10, 0),
        )
        ttk.Button(
            buttons,
            text="Anuluj",
            command=self.destroy,
        ).pack(side="right", padx=(6, 0))
        ttk.Button(
            buttons,
            text="Zapisz",
            command=self.accept,
        ).pack(side="right")

        self.bind("<Return>", lambda _event: self.accept())
        self.bind("<Escape>", lambda _event: self.destroy())
        self.grab_set()

    def accept(self):
        ticker = self.vars["ticker"].get().strip().upper()
        if not ticker:
            messagebox.showwarning(
                "Lista skanera",
                "Podaj ticker.",
                parent=self,
            )
            return

        market = self.vars["market"].get().strip().upper() or "GPW"
        currency = (
            self.vars["currency"].get().strip().upper()
            or ("PLN" if market == "GPW" else "USD")
        )
        provider = (
            self.vars["provider_ticker"].get().strip()
            or default_provider_ticker(ticker, market)
        )

        self.result = {
            "ticker": ticker,
            "name": self.vars["name"].get().strip() or ticker,
            "market": market,
            "currency": currency,
            "provider_ticker": provider,
            "enabled": "1" if self.enabled.get() else "0",
        }
        self.destroy()


class ScannerUniverseDialog(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Lista spółek skanera")
        self.geometry("980x620")
        self.minsize(820, 500)
        self.transient(parent)

        self.rows = read_universe_all()
        self.saved = False
        self.import_source_var = tk.StringVar()

        self.build()
        self.refresh()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.grab_set()

    @staticmethod
    def import_sources() -> tuple[str, ...]:
        return (*get_group_names(), WATCHLIST_SOURCE)

    def build(self):
        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")

        ttk.Label(
            top,
            text="Lista spółek analizowanych przez Skaner rynku",
            font=("Sans", 12, "bold"),
        ).pack(side="left")

        self.count_var = tk.StringVar()
        ttk.Label(
            top,
            textvariable=self.count_var,
        ).pack(side="right")

        import_frame = ttk.LabelFrame(
            self,
            text="Import wielu spółek",
            padding=10,
        )
        import_frame.pack(fill="x", padx=10, pady=(0, 8))

        ttk.Label(
            import_frame,
            text="Źródło:",
        ).pack(side="left")

        sources = self.import_sources()
        self.import_combo = ttk.Combobox(
            import_frame,
            textvariable=self.import_source_var,
            values=sources,
            state="readonly",
            width=28,
        )
        self.import_combo.pack(side="left", padx=(8, 8))
        if sources:
            self.import_source_var.set(sources[0])

        ttk.Button(
            import_frame,
            text="Importuj brakujące spółki",
            command=self.import_selected_source,
        ).pack(side="left")

        ttk.Label(
            import_frame,
            text=(
                "Istniejące wpisy i ręcznie ustawione tickery dostawcy "
                "nie są nadpisywane."
            ),
        ).pack(side="left", padx=(14, 0))

        box = ttk.Frame(self, padding=(10, 0, 10, 6))
        box.pack(fill="both", expand=True)

        columns = (
            "ticker",
            "name",
            "market",
            "currency",
            "provider",
            "enabled",
        )
        headings = (
            "Ticker",
            "Spółka",
            "Rynek",
            "Waluta",
            "Ticker dostawcy",
            "Aktywna",
        )
        widths = (90, 260, 90, 80, 160, 80)

        self.tree = ttk.Treeview(
            box,
            columns=columns,
            show="headings",
            selectmode="browse",
        )
        for column, heading, width in zip(columns, headings, widths):
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=width, anchor="center")
        self.tree.column("name", anchor="w")

        scrollbar = ttk.Scrollbar(
            box,
            orient="vertical",
            command=self.tree.yview,
        )
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        box.rowconfigure(0, weight=1)
        box.columnconfigure(0, weight=1)

        self.tree.bind("<Double-1>", lambda _event: self.edit())

        tools = ttk.Frame(self, padding=(10, 4))
        tools.pack(fill="x")
        ttk.Button(
            tools,
            text="Dodaj spółkę",
            command=self.add,
        ).pack(side="left", padx=3)
        ttk.Button(
            tools,
            text="Edytuj",
            command=self.edit,
        ).pack(side="left", padx=3)
        ttk.Button(
            tools,
            text="Włącz / wyłącz",
            command=self.toggle,
        ).pack(side="left", padx=3)
        ttk.Button(
            tools,
            text="Usuń",
            command=self.delete,
        ).pack(side="left", padx=3)

        footer = ttk.Frame(self, padding=10)
        footer.pack(fill="x")
        ttk.Label(
            footer,
            text="Zmiany będą użyte przy następnym skanowaniu.",
        ).pack(side="left")
        ttk.Button(
            footer,
            text="Anuluj",
            command=self.destroy,
        ).pack(side="right", padx=(6, 0))
        ttk.Button(
            footer,
            text="Zapisz listę",
            command=self.save,
        ).pack(side="right")

    def refresh(self, ticker=None):
        self.rows.sort(
            key=lambda row: (
                row["market"],
                row["name"].casefold(),
                row["ticker"],
            )
        )
        self.tree.delete(*self.tree.get_children())

        selected = None
        for index, row in enumerate(self.rows):
            iid = str(index)
            self.tree.insert(
                "",
                "end",
                iid=iid,
                values=(
                    row["ticker"],
                    row["name"],
                    row["market"],
                    row["currency"],
                    row["provider_ticker"],
                    "TAK" if row["enabled"] == "1" else "NIE",
                ),
            )
            if ticker == row["ticker"]:
                selected = iid

        active = sum(
            1 for row in self.rows if row["enabled"] == "1"
        )
        self.count_var.set(
            f"Wszystkie: {len(self.rows)}   Aktywne: {active}"
        )

        if selected is not None:
            self.tree.selection_set(selected)
            self.tree.focus(selected)
            self.tree.see(selected)

    def selected_index(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo(
                "Lista skanera",
                "Najpierw wybierz spółkę.",
                parent=self,
            )
            return None
        return int(selected[0])

    def add(self):
        dialog = CompanyEditor(self)
        self.wait_window(dialog)
        if dialog.result is None:
            return

        if any(
            row["ticker"] == dialog.result["ticker"]
            for row in self.rows
        ):
            messagebox.showwarning(
                "Lista skanera",
                "Ten ticker już istnieje.",
                parent=self,
            )
            return

        self.rows.append(dialog.result)
        self.refresh(dialog.result["ticker"])

    def edit(self):
        index = self.selected_index()
        if index is None:
            return

        dialog = CompanyEditor(self, dict(self.rows[index]))
        self.wait_window(dialog)
        if dialog.result is None:
            return

        if any(
            other_index != index
            and row["ticker"] == dialog.result["ticker"]
            for other_index, row in enumerate(self.rows)
        ):
            messagebox.showwarning(
                "Lista skanera",
                "Ten ticker już istnieje.",
                parent=self,
            )
            return

        self.rows[index] = dialog.result
        self.refresh(dialog.result["ticker"])

    def toggle(self):
        index = self.selected_index()
        if index is None:
            return

        self.rows[index]["enabled"] = (
            "0" if self.rows[index]["enabled"] == "1" else "1"
        )
        self.refresh(self.rows[index]["ticker"])

    def delete(self):
        index = self.selected_index()
        if index is None:
            return

        row = self.rows[index]
        confirmed = messagebox.askyesno(
            "Lista skanera",
            f"Usunąć {row['name']} ({row['ticker']})?",
            parent=self,
        )
        if confirmed:
            del self.rows[index]
            self.refresh()

    def import_selected_source(self):
        source = self.import_source_var.get().strip()
        if not source:
            messagebox.showinfo(
                "Lista skanera",
                "Wybierz źródło importu.",
                parent=self,
            )
            return

        try:
            if source == WATCHLIST_SOURCE:
                items = WatchlistService().get_items(enabled_only=True)
                result = import_watchlist(self.rows, items)
            else:
                result = import_group(self.rows, source)
        except Exception as exc:
            messagebox.showerror(
                "Lista skanera",
                f"Nie udało się wykonać importu.\n\n{exc}",
                parent=self,
            )
            return

        self.refresh()

        messagebox.showinfo(
            "Import do skanera",
            (
                f"Źródło: {result.source_name}\n\n"
                f"Dodano: {result.added}\n"
                f"Już istniało: {result.existing}\n"
                f"Razem na liście: {result.total}\n\n"
                "Kliknij „Zapisz listę”, aby utrwalić zmiany."
            ),
            parent=self,
        )

    def save(self):
        try:
            path = write_universe(self.rows)
        except Exception as exc:
            messagebox.showerror(
                "Lista skanera",
                str(exc),
                parent=self,
            )
            return

        self.saved = True
        messagebox.showinfo(
            "Lista skanera",
            f"Zapisano {len(self.rows)} spółek.\n\n{path}",
            parent=self,
        )
        self.destroy()
