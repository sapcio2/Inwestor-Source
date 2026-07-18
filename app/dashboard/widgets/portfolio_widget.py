from tkinter import ttk

from app.core.services.portfolio_service import portfolio_service


def format_pln(value: float) -> str:
    """Formatuje kwotę do pełnych PLN z odstępem tysięcy."""
    return f"{value:,.0f}".replace(",", " ") + " PLN"


class PortfolioWidget(ttk.LabelFrame):
    """Widget prezentujący podsumowanie portfela."""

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

        self.refresh()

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
            text=f"💵 Gotówka dostępna: {format_pln(summary.available_cash)}",
            foreground="#1565C0",
        )
