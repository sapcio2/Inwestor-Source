from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.services.scanner import read_universe_all, write_universe


def default_provider_ticker(ticker: str, market: str) -> str:
    ticker = ticker.strip().upper()
    market = market.strip().upper()
    if market == "GPW":
        return f"{ticker}.WA"
    if market == "XETRA":
        return f"{ticker}.DE"
    return ticker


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
            "provider_ticker": tk.StringVar(value=row.get("provider_ticker", "")),
        }
        self.enabled = tk.BooleanVar(value=str(row.get("enabled", "1")) == "1")
        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)
        labels = [("Ticker", "ticker"), ("Nazwa", "name"), ("Rynek", "market"), ("Waluta", "currency"), ("Ticker dostawcy", "provider_ticker")]
        for i, (label, key) in enumerate(labels):
            ttk.Label(frame, text=label).grid(row=i, column=0, sticky="w", padx=(0, 10), pady=4)
            ttk.Entry(frame, textvariable=self.vars[key], width=34).grid(row=i, column=1, sticky="ew", pady=4)
        ttk.Checkbutton(frame, text="Aktywna", variable=self.enabled).grid(row=5, column=0, columnspan=2, sticky="w", pady=(6, 4))
        buttons = ttk.Frame(frame)
        buttons.grid(row=6, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(buttons, text="Anuluj", command=self.destroy).pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Zapisz", command=self.accept).pack(side="right")
        self.bind("<Return>", lambda _e: self.accept())
        self.bind("<Escape>", lambda _e: self.destroy())
        self.grab_set()

    def accept(self):
        ticker = self.vars["ticker"].get().strip().upper()
        if not ticker:
            messagebox.showwarning("Lista skanera", "Podaj ticker.", parent=self)
            return
        market = self.vars["market"].get().strip().upper() or "GPW"
        currency = self.vars["currency"].get().strip().upper() or ("PLN" if market == "GPW" else "USD")
        provider = self.vars["provider_ticker"].get().strip() or default_provider_ticker(ticker, market)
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
        self.geometry("900x560")
        self.minsize(760, 440)
        self.transient(parent)
        self.rows = read_universe_all()
        self.saved = False
        self.build()
        self.refresh()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.grab_set()

    def build(self):
        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")
        ttk.Label(top, text="Lista spółek analizowanych przez Skaner rynku", font=("Sans", 12, "bold")).pack(side="left")
        self.count_var = tk.StringVar()
        ttk.Label(top, textvariable=self.count_var).pack(side="right")
        box = ttk.Frame(self, padding=(10, 0, 10, 6))
        box.pack(fill="both", expand=True)
        columns = ("ticker", "name", "market", "currency", "provider", "enabled")
        headings = ("Ticker", "Spółka", "Rynek", "Waluta", "Ticker dostawcy", "Aktywna")
        widths = (90, 230, 90, 80, 150, 80)
        self.tree = ttk.Treeview(box, columns=columns, show="headings", selectmode="browse")
        for c, h, w in zip(columns, headings, widths):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="center")
        self.tree.column("name", anchor="w")
        y = ttk.Scrollbar(box, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=y.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        y.grid(row=0, column=1, sticky="ns")
        box.rowconfigure(0, weight=1)
        box.columnconfigure(0, weight=1)
        self.tree.bind("<Double-1>", lambda _e: self.edit())
        tools = ttk.Frame(self, padding=(10, 4))
        tools.pack(fill="x")
        ttk.Button(tools, text="Dodaj spółkę", command=self.add).pack(side="left", padx=3)
        ttk.Button(tools, text="Edytuj", command=self.edit).pack(side="left", padx=3)
        ttk.Button(tools, text="Włącz / wyłącz", command=self.toggle).pack(side="left", padx=3)
        ttk.Button(tools, text="Usuń", command=self.delete).pack(side="left", padx=3)
        footer = ttk.Frame(self, padding=10)
        footer.pack(fill="x")
        ttk.Label(footer, text="Zmiany będą użyte przy następnym skanowaniu.").pack(side="left")
        ttk.Button(footer, text="Anuluj", command=self.destroy).pack(side="right", padx=(6, 0))
        ttk.Button(footer, text="Zapisz listę", command=self.save).pack(side="right")

    def refresh(self, ticker=None):
        self.rows.sort(key=lambda r: (r["market"], r["name"].casefold(), r["ticker"]))
        self.tree.delete(*self.tree.get_children())
        selected = None
        for i, row in enumerate(self.rows):
            iid = str(i)
            self.tree.insert("", "end", iid=iid, values=(row["ticker"], row["name"], row["market"], row["currency"], row["provider_ticker"], "TAK" if row["enabled"] == "1" else "NIE"))
            if ticker == row["ticker"]:
                selected = iid
        active = sum(1 for row in self.rows if row["enabled"] == "1")
        self.count_var.set(f"Wszystkie: {len(self.rows)}   Aktywne: {active}")
        if selected is not None:
            self.tree.selection_set(selected)
            self.tree.focus(selected)
            self.tree.see(selected)

    def selected_index(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Lista skanera", "Najpierw wybierz spółkę.", parent=self)
            return None
        return int(selected[0])

    def add(self):
        dialog = CompanyEditor(self)
        self.wait_window(dialog)
        if dialog.result is None:
            return
        if any(r["ticker"] == dialog.result["ticker"] for r in self.rows):
            messagebox.showwarning("Lista skanera", "Ten ticker już istnieje.", parent=self)
            return
        self.rows.append(dialog.result)
        self.refresh(dialog.result["ticker"])

    def edit(self):
        i = self.selected_index()
        if i is None:
            return
        dialog = CompanyEditor(self, dict(self.rows[i]))
        self.wait_window(dialog)
        if dialog.result is None:
            return
        if any(j != i and r["ticker"] == dialog.result["ticker"] for j, r in enumerate(self.rows)):
            messagebox.showwarning("Lista skanera", "Ten ticker już istnieje.", parent=self)
            return
        self.rows[i] = dialog.result
        self.refresh(dialog.result["ticker"])

    def toggle(self):
        i = self.selected_index()
        if i is None:
            return
        self.rows[i]["enabled"] = "0" if self.rows[i]["enabled"] == "1" else "1"
        self.refresh(self.rows[i]["ticker"])

    def delete(self):
        i = self.selected_index()
        if i is None:
            return
        row = self.rows[i]
        if messagebox.askyesno("Lista skanera", f"Usunąć {row['name']} ({row['ticker']})?", parent=self):
            del self.rows[i]
            self.refresh()

    def save(self):
        try:
            path = write_universe(self.rows)
        except Exception as exc:
            messagebox.showerror("Lista skanera", str(exc), parent=self)
            return
        self.saved = True
        messagebox.showinfo("Lista skanera", f"Zapisano {len(self.rows)} spółek.\n\n{path}", parent=self)
        self.destroy()
