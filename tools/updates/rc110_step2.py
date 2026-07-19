#!/usr/bin/env python3
"""
Inwestor 4.0 RC1.10 — krok 2

Rozbudowa PortfolioWidget o sekcję rankingu portfela.
"""

from __future__ import annotations

import py_compile
import shutil
import sys
from datetime import datetime
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
TARGET_FILE = (
    PROJECT_ROOT
    / "app/dashboard/widgets/portfolio_widget.py"
)
BACKUP_DIR = PROJECT_ROOT / "tools/backups"

sys.path.insert(0, str(PROJECT_ROOT))


NEW_SOURCE = '''from tkinter import ttk

from app.core.services.portfolio_service import portfolio_service
from app.dashboard.formatters import format_pln
from app.intelligence.portfolio_intelligence import (
    portfolio_intelligence,
)


class PortfolioWidget(ttk.LabelFrame):
    """Widget prezentujący podsumowanie i ranking portfela."""

    def __init__(self, parent):
        super().__init__(parent, text="💼 PORTFEL", padding=18)

        self.columnconfigure(0, weight=1)

        self.value_var = ttk.Label(
            self,
            font=("Segoe UI", 22, "bold"),
            anchor="w",
        )

        self.value_desc = ttk.Label(
            self,
            text="Wycena otwartych pozycji w bazie",
            anchor="w",
        )

        self.separator = ttk.Separator(
            self,
            orient="horizontal",
        )

        self.positions_var = ttk.Label(
            self,
            font=("Segoe UI", 12, "bold"),
            anchor="w",
        )

        self.profit_var = ttk.Label(
            self,
            font=("Segoe UI", 12, "bold"),
            anchor="w",
        )

        self.cash_var = ttk.Label(
            self,
            font=("Segoe UI", 12, "bold"),
            anchor="w",
        )

        self.warning_var = ttk.Label(
            self,
            text="⚠ Dane wymagają uzgodnienia z XTB",
            font=("Segoe UI", 9),
            foreground="#8A6D1D",
            anchor="w",
        )

        self.ranking_separator = ttk.Separator(
            self,
            orient="horizontal",
        )

        self.ranking_title = ttk.Label(
            self,
            text="🏆 RANKING PORTFELA",
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        )

        self.best_stock_var = ttk.Label(
            self,
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        )

        self.best_buy_var = ttk.Label(
            self,
            font=("Segoe UI", 10),
            anchor="w",
        )

        self.highest_risk_var = ttk.Label(
            self,
            font=("Segoe UI", 10),
            anchor="w",
        )

        self.weakest_stock_var = ttk.Label(
            self,
            font=("Segoe UI", 10),
            anchor="w",
        )

        self.priority_var = ttk.Label(
            self,
            font=("Segoe UI", 9, "bold"),
            anchor="w",
            justify="left",
            foreground="#8A4B00",
        )

        self.value_var.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 2),
        )

        self.value_desc.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(0, 14),
        )

        self.separator.grid(
            row=2,
            column=0,
            sticky="ew",
            pady=(0, 14),
        )

        self.positions_var.grid(
            row=3,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        self.profit_var.grid(
            row=4,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        self.cash_var.grid(
            row=5,
            column=0,
            sticky="ew",
            pady=(0, 14),
        )

        self.warning_var.grid(
            row=6,
            column=0,
            sticky="ew",
        )

        self.ranking_separator.grid(
            row=7,
            column=0,
            sticky="ew",
            pady=(16, 12),
        )

        self.ranking_title.grid(
            row=8,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        self.best_stock_var.grid(
            row=9,
            column=0,
            sticky="ew",
            pady=(0, 7),
        )

        self.best_buy_var.grid(
            row=10,
            column=0,
            sticky="ew",
            pady=(0, 7),
        )

        self.highest_risk_var.grid(
            row=11,
            column=0,
            sticky="ew",
            pady=(0, 7),
        )

        self.weakest_stock_var.grid(
            row=12,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        self.priority_var.grid(
            row=13,
            column=0,
            sticky="ew",
        )

        self.bind(
            "<Configure>",
            self._update_wraplength,
        )

        self.refresh()

    def _update_wraplength(self, event):
        """Dopasowuje tekst priorytetu do szerokości panelu."""

        self.priority_var.configure(
            wraplength=max(event.width - 48, 200),
        )

    def refresh(self):
        summary = portfolio_service.get_summary()

        self.value_var.config(
            text=format_pln(summary.portfolio_value)
        )

        self.positions_var.config(
            text=f"📊 Aktywne pozycje: {summary.positions}"
        )

        profit = summary.portfolio_profit

        if profit >= 0:
            icon = "🟢"
            color = "#0A8F3D"
        else:
            icon = "🔴"
            color = "#C62828"

        self.profit_var.config(
            text=f"{icon} Wynik w bazie: {format_pln(profit)}",
            foreground=color,
        )

        self.cash_var.config(
            text=(
                f"💵 Gotówka dostępna: "
                f"{format_pln(summary.available_cash)}"
            ),
            foreground="#1565C0",
        )

        self._refresh_ranking()

    def _refresh_ranking(self):
        """Pobiera analizę pozycji i aktualizuje ranking."""

        try:
            positions = portfolio_service.get_positions()
            ranking = portfolio_intelligence.rank_portfolio(
                positions
            )
        except Exception:
            self._show_ranking_error()
            return

        if not ranking.insights:
            self._show_empty_ranking()
            return

        best_stock = ranking.best_stock
        best_buy = ranking.best_buy
        highest_risk = ranking.highest_risk
        weakest_stock = ranking.weakest_stock

        if best_stock is not None:
            self.best_stock_var.config(
                text=(
                    f"🏆 Najlepsza pozycja: "
                    f"{best_stock.ticker} "
                    f"({best_stock.score}/100)"
                ),
                foreground="#0A6E35",
            )

        if best_buy is not None:
            self.best_buy_var.config(
                text=(
                    f"🛒 Kandydat do zakupu: "
                    f"{best_buy.ticker} "
                    f"({best_buy.buy_strength}/100)"
                ),
            )

        if highest_risk is not None:
            risk_color = {
                "LOW": "#0A8F3D",
                "MEDIUM": "#A65A00",
                "HIGH": "#C62828",
            }.get(highest_risk.risk, "#333333")

            self.highest_risk_var.config(
                text=(
                    f"⚠ Największe ryzyko: "
                    f"{highest_risk.ticker} "
                    f"({highest_risk.risk})"
                ),
                foreground=risk_color,
            )

        if weakest_stock is not None:
            self.weakest_stock_var.config(
                text=(
                    f"📉 Najsłabsza pozycja: "
                    f"{weakest_stock.ticker} "
                    f"({weakest_stock.score}/100)"
                ),
                foreground="#9C2F2F",
            )

        self.priority_var.config(
            text=f"🎯 Priorytet: {ranking.priority}",
        )

    def _show_empty_ranking(self):
        """Wyświetla informację o braku pozycji."""

        self.best_stock_var.config(
            text="Brak pozycji do analizy.",
            foreground="#555555",
        )
        self.best_buy_var.config(text="")
        self.highest_risk_var.config(text="")
        self.weakest_stock_var.config(text="")
        self.priority_var.config(
            text="🎯 Priorytet: brak danych.",
        )

    def _show_ranking_error(self):
        """Wyświetla bezpieczny komunikat błędu rankingu."""

        self.best_stock_var.config(
            text="Nie udało się pobrać rankingu portfela.",
            foreground="#C62828",
        )
        self.best_buy_var.config(text="")
        self.highest_risk_var.config(text="")
        self.weakest_stock_var.config(text="")
        self.priority_var.config(
            text="🎯 Priorytet: sprawdź dane portfela.",
        )
'''


def create_backup() -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = (
        BACKUP_DIR
        / f"portfolio_widget.py.rc110_step2_{timestamp}.bak"
    )

    shutil.copy2(TARGET_FILE, backup_file)
    return backup_file


def update_file() -> bool:
    current_source = TARGET_FILE.read_text(encoding="utf-8")

    if current_source == NEW_SOURCE:
        return False

    TARGET_FILE.write_text(
        NEW_SOURCE,
        encoding="utf-8",
    )
    return True


def run_tests() -> None:
    py_compile.compile(
        str(TARGET_FILE),
        doraise=True,
    )

    from app.core.services.portfolio_service import portfolio_service
    from app.intelligence.portfolio_intelligence import (
        portfolio_intelligence,
    )

    positions = portfolio_service.get_positions()
    ranking = portfolio_intelligence.rank_portfolio(positions)

    print()
    print("TEST DANYCH WIDGETU")
    print("=" * 52)
    print(f"Liczba pozycji: {len(positions)}")

    if ranking.best_stock:
        print(
            f"Najlepsza pozycja: "
            f"{ranking.best_stock.ticker} "
            f"({ranking.best_stock.score}/100)"
        )

    if ranking.best_buy:
        print(
            f"Kandydat do zakupu: "
            f"{ranking.best_buy.ticker} "
            f"({ranking.best_buy.buy_strength}/100)"
        )

    if ranking.highest_risk:
        print(
            f"Największe ryzyko: "
            f"{ranking.highest_risk.ticker} "
            f"({ranking.highest_risk.risk})"
        )

    if ranking.weakest_stock:
        print(
            f"Najsłabsza pozycja: "
            f"{ranking.weakest_stock.ticker} "
            f"({ranking.weakest_stock.score}/100)"
        )

    print(f"Priorytet: {ranking.priority}")
    print("=" * 52)


def main() -> int:
    print("RC1.10 krok 2 — rozbudowa PortfolioWidget")
    print(f"Plik: {TARGET_FILE}")

    if not TARGET_FILE.exists():
        print("BŁĄD: Nie znaleziono pliku docelowego.")
        return 1

    backup_file = create_backup()
    print(f"Kopia bezpieczeństwa: {backup_file}")

    try:
        changed = update_file()

        if changed:
            print("PortfolioWidget został zaktualizowany.")
        else:
            print("Aktualizacja była już wcześniej zastosowana.")

        run_tests()

    except Exception as error:
        print()
        print(f"BŁĄD: {error}")
        print("Przywracam plik z kopii bezpieczeństwa.")
        shutil.copy2(backup_file, TARGET_FILE)
        return 1

    print()
    print("RC1.10 krok 2 zakończony pomyślnie.")
    print("Uruchom aplikację i sprawdź panel PORTFEL.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
