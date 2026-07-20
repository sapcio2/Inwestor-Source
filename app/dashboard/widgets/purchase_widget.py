"""
Purchase Widget
===============

Widget prezentujący propozycje wykorzystania dostępnej gotówki
na Dashboardzie Inwestora 4.0.

Przewijanie realizowane jest przez wspólny komponent
ScrollableFrame.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any

from app.core.services.purchase_service import purchase_service
from app.dashboard.widgets.scrollable_frame import ScrollableFrame


class PurchaseWidget(ttk.LabelFrame):
    """Prezentuje przewijany plan proponowanych zakupów."""

    def __init__(self, parent: Any) -> None:
        super().__init__(
            parent,
            text="CENTRUM ZAKUPÓW",
            padding=10,
        )

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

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
            pady=(0, 10),
        )

        self.scrollable_frame = ScrollableFrame(
            self,
            canvas_height=220,
        )
        self.scrollable_frame.grid(
            row=1,
            column=0,
            sticky="nsew",
        )

        # Zachowanie dotychczasowej nazwy upraszcza kod
        # odpowiedzialny za budowanie wierszy planu zakupów.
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
        Aktualizuje widget na podstawie planu wykorzystania gotówki.
        """

        self._clear()

        available_cash = float(
            cash_plan.get("available_cash", 0.0)
        )
        reserve = float(
            cash_plan.get("reserve", 0.0)
        )
        deployable = float(
            cash_plan.get("deployable", 0.0)
        )
        remaining = float(
            cash_plan.get("remaining", 0.0)
        )

        self.cash_label.configure(
            text=(
                f"Dostępna gotówka: "
                f"{available_cash:,.2f} PLN\n"
                f"Do wykorzystania: "
                f"{deployable:,.2f} PLN  •  "
                f"Rezerwa: {reserve:,.2f} PLN"
            )
        )

        rows = cash_plan.get("rows", [])

        purchase_rows = [
            row
            for row in rows
            if int(row.get("quantity", 0)) > 0
        ]

        if not purchase_rows:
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
            return

        visible_rows = purchase_rows[:10]
        running_cash = deployable

        for row_number, row in enumerate(visible_rows):
            quantity = int(
                row.get("quantity", 0)
            )
            amount = float(
                row.get("amount_pln", 0.0)
            )
            projected_weight = float(
                row.get("projected_weight", 0.0)
            )

            running_cash = max(
                0.0,
                running_cash - amount,
            )

            item_frame = ttk.Frame(
                self.content_frame,
                padding=(4, 6),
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
                str(row.get("action", ""))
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

            ticker = str(
                row.get("ticker", "")
            )
            name = str(
                row.get("name", "")
            )

            company_text = ticker

            if name and name != ticker:
                company_text = (
                    f"{ticker} — {name}"
                )

            ttk.Label(
                item_frame,
                text=company_text,
                font=("Segoe UI", 10, "bold"),
                anchor="w",
            ).grid(
                row=1,
                column=0,
                sticky="ew",
            )

            ttk.Label(
                item_frame,
                text=(
                    f"{row.get('action', 'OBSERWUJ')}  •  "
                    f"{row.get('signal', 'BRAK SYGNAŁU')}"
                ),
                font=("Segoe UI", 9),
                anchor="w",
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
            ).grid(
                row=3,
                column=0,
                sticky="ew",
                pady=(4, 0),
            )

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
                row=4,
                column=0,
                sticky="ew",
                pady=(2, 0),
            )

            if row_number < len(visible_rows) - 1:
                ttk.Separator(
                    self.content_frame,
                    orient="horizontal",
                ).grid(
                    row=row_number * 2 + 1,
                    column=0,
                    sticky="ew",
                    pady=2,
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

    @staticmethod
    def _badge_style(action: str) -> tuple[str, str]:
        """Zwraca kolory etykiety priorytetu."""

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
