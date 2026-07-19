from tkinter import ttk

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

        self.quality_var = ttk.Label(
            self,
            font=("Segoe UI", 14, "bold"),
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

        self.quality_var.grid(
            row=9,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        self.best_stock_var.grid(
            row=10,
            column=0,
            sticky="ew",
            pady=(0, 7),
        )

        self.best_buy_var.grid(
            row=11,
            column=0,
            sticky="ew",
            pady=(0, 7),
        )

        self.highest_risk_var.grid(
            row=12,
            column=0,
            sticky="ew",
            pady=(0, 7),
        )

        self.weakest_stock_var.grid(
            row=13,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        self.priority_var.grid(
            row=14,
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

        quality_color = self._quality_color(
            ranking.portfolio_score
        )

        self.quality_var.config(
            text=(
                f"Jakość portfela: "
                f"{ranking.portfolio_score}/100"
            ),
            foreground=quality_color,
        )

        if best_stock is not None:
            self.best_stock_var.config(
                text=(
                    f"🏆 Najlepsza: "
                    f"{best_stock.ticker} • "
                    f"{best_stock.score}/100"
                ),
                foreground="#0A6E35",
            )

        if best_buy is not None:
            self.best_buy_var.config(
                text=(
                    f"🛒 Obserwuj pod zakup: "
                    f"{best_buy.ticker} • "
                    f"{best_buy.buy_strength}/100"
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
                    f"⚠ Ryzyko: "
                    f"{highest_risk.ticker} • "
                    f"{highest_risk.risk}"
                ),
                foreground=risk_color,
            )

        if weakest_stock is not None:
            self.weakest_stock_var.config(
                text=(
                    f"📉 Najsłabsza: "
                    f"{weakest_stock.ticker} • "
                    f"{weakest_stock.score}/100"
                ),
                foreground="#9C2F2F",
            )

        self.priority_var.config(
            text=(
                f"🎯 Dzisiaj: "
                f"{self._shorten_priority(ranking.priority)}"
            ),
        )

    @staticmethod
    def _quality_color(score: int) -> str:
        """Zwraca kolor wskaźnika jakości portfela."""

        if score < 40:
            return "#C62828"

        if score < 60:
            return "#A65A00"

        return "#0A8F3D"

    @staticmethod
    def _shorten_priority(priority: str) -> str:
        """Skraca priorytet do formy kokpitowej."""

        prefix = "Przeanalizuj możliwość redukcji pozycji "
        if priority.startswith(prefix):
            ticker = priority.removeprefix(prefix).rstrip(".")
            return f"Rozważ redukcję {ticker}"

        prefix = "Najpierw ogranicz ryzyko pozycji "
        if priority.startswith(prefix):
            ticker = priority.removeprefix(prefix).rstrip(".")
            return f"Ogranicz ryzyko {ticker}"

        return priority

    def _show_empty_ranking(self):
        """Wyświetla informację o braku pozycji."""

        self.quality_var.config(
            text="Jakość portfela: brak danych",
            foreground="#555555",
        )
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

        self.quality_var.config(
            text="Jakość portfela: błąd danych",
            foreground="#C62828",
        )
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
