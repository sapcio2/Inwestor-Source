"""
Purchase Widget
===============

Widget prezentujący propozycje wykorzystania dostępnej gotówki
na Dashboardzie Inwestora 4.0.

RC1.15.3.2:
- prezentacja danych Action Plannera,
- prezentacja danych Portfolio Intelligence,
- technika, siła zakupu i ryzyko,
- rekomendacja i uzasadnienie AI,
- przewijanie przez wspólny ScrollableFrame.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any

from app.core.services.purchase_service import purchase_service
from app.dashboard.widgets.scrollable_frame import ScrollableFrame


class PurchaseWidget(ttk.LabelFrame):
    """Prezentuje przewijany plan proponowanych zakupów."""

    MAX_VISIBLE_ROWS = 10

    def __init__(self, parent: Any) -> None:
        super().__init__(
            parent,
            text="CENTRUM ZAKUPÓW 2.0",
            padding=10,
        )

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        self.cash_label = ttk.Label(
            self,
            text="Dostępna gotówka: --",
            font=("Segoe UI", 10, "bold"),
            anchor="w",
            justify="left",
        )
        self.cash_label.grid(
            row=0,
            column=0,
            sticky="ew",
        )

        self.portfolio_label = ttk.Label(
            self,
            text="Ocena portfela: --",
            font=("Segoe UI", 8),
            anchor="w",
            justify="left",
        )
        self.portfolio_label.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(4, 10),
        )

        self.scrollable_frame = ScrollableFrame(
            self,
            canvas_height=300,
        )
        self.scrollable_frame.grid(
            row=2,
            column=0,
            sticky="nsew",
        )

        self.content_frame = (
            self.scrollable_frame.content_frame
        )
        self.content_frame.columnconfigure(
            0,
            weight=1,
        )

        self.refresh()

    def _clear(self) -> None:
        """Usuwa dotychczasową zawartość widgetu."""

        for widget in self.content_frame.winfo_children():
            widget.destroy()

    def refresh(self) -> None:
        """Odświeża plan zakupów."""

        plan = purchase_service.get_purchase_plan()
        self.update_data(plan)

    def update_data(self, cash_plan: dict) -> None:
        """
        Aktualizuje widget na podstawie rozszerzonego
        planu wykorzystania gotówki.
        """

        self._clear()

        available_cash = self._as_float(
            cash_plan.get("available_cash")
        )
        reserve = self._as_float(
            cash_plan.get("reserve")
        )
        deployable = self._as_float(
            cash_plan.get("deployable")
        )
        remaining = self._as_float(
            cash_plan.get("remaining")
        )

        portfolio_score = self._as_int(
            cash_plan.get("portfolio_score")
        )
        portfolio_priority = str(
            cash_plan.get(
                "portfolio_priority",
                "Brak głównego priorytetu.",
            )
        ).strip()

        self.cash_label.configure(
            text=(
                f"Dostępna gotówka: "
                f"{available_cash:,.2f} PLN\n"
                f"Do wykorzystania: "
                f"{deployable:,.2f} PLN  •  "
                f"Rezerwa: {reserve:,.2f} PLN"
            )
        )

        self.portfolio_label.configure(
            text=(
                f"Ocena portfela: {portfolio_score}/100\n"
                f"{portfolio_priority}"
            )
        )

        rows = cash_plan.get("rows", [])

        purchase_rows = [
            row
            for row in rows
            if self._as_int(row.get("quantity")) > 0
        ]

        if not purchase_rows:
            self._show_empty_state()
            return

        visible_rows = purchase_rows[
            :self.MAX_VISIBLE_ROWS
        ]

        running_cash = deployable

        for row_number, row in enumerate(visible_rows):
            amount = self._as_float(
                row.get("amount_pln")
            )

            running_cash = max(
                0.0,
                running_cash - amount,
            )

            self._build_purchase_card(
                row_number=row_number,
                row=row,
                running_cash=running_cash,
            )

            if row_number < len(visible_rows) - 1:
                ttk.Separator(
                    self.content_frame,
                    orient="horizontal",
                ).grid(
                    row=row_number * 2 + 1,
                    column=0,
                    sticky="ew",
                    pady=4,
                )

        self.scrollable_frame.scroll_to_top()
        self.scrollable_frame.refresh_scrollregion()

        if remaining < 0:
            self.cash_label.configure(
                text=(
                    f"Dostępna gotówka: "
                    f"{available_cash:,.2f} PLN\n"
                    "Uwaga: plan przekracza "
                    "dostępną gotówkę."
                )
            )

    def _build_purchase_card(
        self,
        *,
        row_number: int,
        row: dict,
        running_cash: float,
    ) -> None:
        """Buduje pojedynczą kartę propozycji zakupu."""

        quantity = self._as_int(
            row.get("quantity")
        )
        amount = self._as_float(
            row.get("amount_pln")
        )
        projected_weight = self._as_float(
            row.get("projected_weight")
        )

        technical_score = row.get("technical_score")
        buy_strength = self._as_int(
            row.get("buy_strength")
        )

        risk = str(
            row.get("risk", "UNKNOWN")
        ).strip().upper()

        recommendation = str(
            row.get(
                "recommendation",
                "BRAK ANALIZY",
            )
        ).strip()

        action = str(
            row.get("action", "OBSERWUJ")
        ).strip()

        signal = str(
            row.get("signal", "BRAK SYGNAŁU")
        ).strip()

        reason = self._first_text(
            row.get("reasons")
        )
        warning = self._first_text(
            row.get("warnings")
        )

        item_frame = ttk.Frame(
            self.content_frame,
            padding=(4, 7),
        )
        item_frame.grid(
            row=row_number * 2,
            column=0,
            sticky="ew",
        )
        item_frame.columnconfigure(
            0,
            weight=1,
        )

        badge_bg, badge_fg = self._badge_style(
            action
        )

        tk.Label(
            item_frame,
            text=f" PRIORYTET {row_number + 1} ",
            font=("Segoe UI", 9, "bold"),
            background=badge_bg,
            foreground=badge_fg,
            padx=3,
            pady=1,
            borderwidth=0,
        ).grid(
            row=0,
            column=0,
            sticky="w",
            pady=(0, 4),
        )

        ttk.Label(
            item_frame,
            text=self._company_text(row),
            font=("Segoe UI", 10, "bold"),
            anchor="w",
            justify="left",
        ).grid(
            row=1,
            column=0,
            sticky="ew",
        )

        ttk.Label(
            item_frame,
            text=f"{action}  •  {signal}",
            font=("Segoe UI", 9),
            anchor="w",
            justify="left",
        ).grid(
            row=2,
            column=0,
            sticky="ew",
            pady=(2, 0),
        )

        ttk.Label(
            item_frame,
            text=(
                f"Kup: {quantity} akcji  •  "
                f"Koszt: {amount:,.2f} PLN"
            ),
            font=("Segoe UI", 9, "bold"),
            anchor="w",
            justify="left",
        ).grid(
            row=3,
            column=0,
            sticky="ew",
            pady=(5, 0),
        )

        ttk.Label(
            item_frame,
            text=(
                f"Technika: "
                f"{self._score_text(technical_score)}  •  "
                f"Siła zakupu: {buy_strength}/100  •  "
                f"Ryzyko: {self._risk_text(risk)}"
            ),
            font=("Segoe UI", 9),
            anchor="w",
            justify="left",
        ).grid(
            row=4,
            column=0,
            sticky="ew",
            pady=(4, 0),
        )

        ttk.Label(
            item_frame,
            text=f"AI: {recommendation}",
            font=("Segoe UI", 9, "bold"),
            anchor="w",
            justify="left",
        ).grid(
            row=5,
            column=0,
            sticky="ew",
            pady=(4, 0),
        )

        if reason:
            ttk.Label(
                item_frame,
                text=f"Dlaczego: {reason}",
                font=("Segoe UI", 8),
                anchor="w",
                justify="left",
                wraplength=330,
            ).grid(
                row=6,
                column=0,
                sticky="ew",
                pady=(3, 0),
            )

        details_row = 7

        if warning:
            ttk.Label(
                item_frame,
                text=f"Uwaga: {warning}",
                font=("Segoe UI", 8),
                anchor="w",
                justify="left",
                wraplength=330,
            ).grid(
                row=details_row,
                column=0,
                sticky="ew",
                pady=(3, 0),
            )
            details_row += 1

        ttk.Label(
            item_frame,
            text=(
                f"Udział po zakupie: "
                f"{projected_weight:.1f}%\n"
                f"Pozostanie do wykorzystania: "
                f"{running_cash:,.2f} PLN"
            ),
            font=("Segoe UI", 8),
            anchor="w",
            justify="left",
        ).grid(
            row=details_row,
            column=0,
            sticky="ew",
            pady=(4, 0),
        )

    def _show_empty_state(self) -> None:
        """Wyświetla komunikat, gdy nie ma propozycji zakupu."""

        ttk.Label(
            self.content_frame,
            text=(
                "Brak propozycji zakupów.\n"
                "Gotówka pozostaje do dyspozycji."
            ),
            anchor="w",
            justify="left",
        ).grid(
            row=0,
            column=0,
            sticky="ew",
            padx=4,
            pady=4,
        )

        self.scrollable_frame.scroll_to_top()
        self.scrollable_frame.refresh_scrollregion()

    @staticmethod
    def _company_text(row: dict) -> str:
        """Buduje nazwę spółki prezentowaną w karcie."""

        ticker = str(
            row.get("ticker", "")
        ).strip()

        name = str(
            row.get("name", "")
        ).strip()

        if name and name.upper() != ticker.upper():
            return f"{ticker} — {name}"

        return ticker or "BRAK TICKERA"

    @staticmethod
    def _first_text(value: Any) -> str:
        """Zwraca pierwszy niepusty tekst z listy."""

        if not isinstance(value, (list, tuple)):
            return ""

        for item in value:
            text = str(item).strip()

            if text:
                return text

        return ""

    @staticmethod
    def _score_text(value: Any) -> str:
        """Formatuje wynik techniczny."""

        if value is None:
            return "brak danych"

        try:
            score = int(float(value))
        except (TypeError, ValueError):
            return "brak danych"

        score = max(0, min(score, 100))

        return f"{score}/100"

    @staticmethod
    def _risk_text(risk: str) -> str:
        """Zamienia techniczną nazwę ryzyka na polski tekst."""

        risk_names = {
            "LOW": "NISKIE",
            "MEDIUM": "ŚREDNIE",
            "HIGH": "WYSOKIE",
            "UNKNOWN": "BRAK DANYCH",
        }

        return risk_names.get(
            risk,
            risk or "BRAK DANYCH",
        )

    @staticmethod
    def _as_float(value: Any) -> float:
        """Bezpiecznie zamienia wartość na float."""

        try:
            return float(value or 0.0)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _as_int(value: Any) -> int:
        """Bezpiecznie zamienia wartość na int."""

        try:
            return int(float(value or 0))
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _badge_style(action: str) -> tuple[str, str]:
        """Zwraca kolory dotychczasowej etykiety priorytetu."""

        styles = {
            "KUP TRANSZĘ": (
                "#DFF3E6",
                "#0A6B2D",
            ),
            "LIMIT / OBSERWUJ": (
                "#FFF1CC",
                "#8A5200",
            ),
            "CZEKAJ": (
                "#DCEBFA",
                "#0F5C9D",
            ),
        }

        return styles.get(
            action,
            (
                "#DCEBFA",
                "#0F5C9D",
            ),
        )


purchase_widget_class = PurchaseWidget
