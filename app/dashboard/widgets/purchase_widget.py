"""
Purchase Widget
===============

Widget prezentujący propozycje wykorzystania dostępnej gotówki
na dashboardzie Inwestora 4.0.
"""

import tkinter as tk
from tkinter import ttk
from app.core.services.purchase_service import purchase_service


class PurchaseWidget(ttk.LabelFrame):
    """Prezentuje przewijany plan proponowanych zakupów."""

    def __init__(self, parent):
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
        )
        self.cash_label.grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="ew",
            pady=(0, 10),
        )

        self.canvas = tk.Canvas(
            self,
            highlightthickness=0,
            borderwidth=0,
            height=220,
        )

        self.scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview,
        )

        self.content_frame = ttk.Frame(self.canvas)

        self.canvas_window = self.canvas.create_window(
            (0, 0),
            window=self.content_frame,
            anchor="nw",
        )

        self.canvas.configure(
            yscrollcommand=self.scrollbar.set,
        )

        self.canvas.grid(
            row=1,
            column=0,
            sticky="nsew",
        )

        self.scrollbar.grid(
            row=1,
            column=1,
            sticky="ns",
            padx=(6, 0),
        )

        self.content_frame.columnconfigure(0, weight=1)

        self.content_frame.bind(
            "<Configure>",
            self._update_scrollregion,
        )

        self.canvas.bind(
            "<Configure>",
            self._resize_content,
        )

        self.canvas.bind(
            "<Enter>",
            self._bind_mousewheel,
        )

        self.canvas.bind(
            "<Leave>",
            self._unbind_mousewheel,
        )

        self.refresh()

    def _update_scrollregion(self, _event=None):
        """Aktualizuje obszar przewijania."""

        self.canvas.configure(
            scrollregion=self.canvas.bbox("all"),
        )

    def _resize_content(self, event):
        """Dopasowuje szerokość zawartości do panelu."""

        self.canvas.itemconfigure(
            self.canvas_window,
            width=event.width,
        )

    def _bind_mousewheel(self, _event=None):
        """Włącza przewijanie kółkiem myszy nad panelem."""

        self.canvas.bind_all(
            "<MouseWheel>",
            self._on_mousewheel,
        )
        self.canvas.bind_all(
            "<Button-4>",
            self._on_mousewheel_linux_up,
        )
        self.canvas.bind_all(
            "<Button-5>",
            self._on_mousewheel_linux_down,
        )

    def _unbind_mousewheel(self, _event=None):
        """Wyłącza przechwytywanie kółka poza panelem."""

        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(
            int(-event.delta / 120),
            "units",
        )

    def _on_mousewheel_linux_up(self, _event):
        self.canvas.yview_scroll(-1, "units")

    def _on_mousewheel_linux_down(self, _event):
        self.canvas.yview_scroll(1, "units")

    def _clear(self):
        """Usuwa dotychczasową zawartość widgetu."""

        for widget in self.content_frame.winfo_children():
            widget.destroy()

    def refresh(self):
        """Odświeża plan zakupów."""

        plan = purchase_service.get_purchase_plan()
        self.update_data(plan)

    def update_data(self, cash_plan: dict):
        """Aktualizuje widget na podstawie planu wykorzystania gotówki."""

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
                f"Dostępna gotówka: {available_cash:,.2f} PLN\n"
                f"Do wykorzystania: {deployable:,.2f} PLN  •  "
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
            return

        running_cash = deployable

        for row_number, row in enumerate(
            purchase_rows[:10]
        ):
            quantity = int(row.get("quantity", 0))
            amount = float(row.get("amount_pln", 0.0))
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
            item_frame.columnconfigure(0, weight=1)

            badge_bg, badge_fg = self._badge_style(
                row.get("action", "")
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

            ticker = str(row.get("ticker", ""))
            name = str(row.get("name", ""))

            company_text = ticker

            if name and name != ticker:
                company_text = f"{ticker} — {name}"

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

            if row_number < len(purchase_rows[:10]) - 1:
                ttk.Separator(
                    self.content_frame,
                    orient="horizontal",
                ).grid(
                    row=row_number * 2 + 1,
                    column=0,
                    sticky="ew",
                    pady=2,
                )

        self.canvas.yview_moveto(0)
        self._update_scrollregion()

        if remaining < 0:
            self.cash_label.configure(
                text=(
                    f"Dostępna gotówka: {available_cash:,.2f} PLN\n"
                    "Uwaga: plan przekracza dostępną gotówkę."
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
