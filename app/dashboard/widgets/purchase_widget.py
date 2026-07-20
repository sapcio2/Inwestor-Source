"""
Purchase Widget
===============

Widget prezentujący propozycje wykorzystania dostępnej gotówki
na Dashboardzie Inwestora 4.0.

RC1.15.3.3:
- prezentacja danych Action Plannera,
- prezentacja danych Portfolio Intelligence,
- kolorowanie techniki i siły zakupu,
- kolorowanie poziomu ryzyka,
- wyróżnienie rekomendacji AI,
- wyróżnienie powodów i ostrzeżeń,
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

    COLOR_GREEN_BG = "#DFF3E6"
    COLOR_GREEN_FG = "#0A6B2D"

    COLOR_YELLOW_BG = "#FFF1CC"
    COLOR_YELLOW_FG = "#8A5200"

    COLOR_RED_BG = "#FDE2E2"
    COLOR_RED_FG = "#B42318"

    COLOR_BLUE_BG = "#DCEBFA"
    COLOR_BLUE_FG = "#0F5C9D"

    COLOR_GRAY_BG = "#ECEFF2"
    COLOR_GRAY_FG = "#44505C"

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

        technical_score = self._optional_score(
            row.get("technical_score")
        )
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
        ).strip().upper()

        action = str(
            row.get("action", "OBSERWUJ")
        ).strip().upper()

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
        item_frame.columnconfigure(0, weight=1)

        badge_bg, badge_fg = self._action_colors(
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

        metrics_frame = ttk.Frame(item_frame)
        metrics_frame.grid(
            row=4,
            column=0,
            sticky="w",
            pady=(5, 0),
        )

        technical_bg, technical_fg = (
            self._score_colors(technical_score)
        )

        self._build_metric_badge(
            parent=metrics_frame,
            column=0,
            text=(
                "TECHNIKA "
                f"{self._score_text(technical_score)}"
            ),
            background=technical_bg,
            foreground=technical_fg,
        )

        strength_bg, strength_fg = (
            self._score_colors(buy_strength)
        )

        self._build_metric_badge(
            parent=metrics_frame,
            column=1,
            text=f"SIŁA {buy_strength}/100",
            background=strength_bg,
            foreground=strength_fg,
        )

        risk_bg, risk_fg = self._risk_colors(risk)

        self._build_metric_badge(
            parent=metrics_frame,
            column=2,
            text=f"RYZYKO {self._risk_text(risk)}",
            background=risk_bg,
            foreground=risk_fg,
        )

        recommendation_bg, recommendation_fg = (
            self._recommendation_colors(
                recommendation
            )
        )

        tk.Label(
            item_frame,
            text=f" AI: {recommendation} ",
            font=("Segoe UI", 9, "bold"),
            background=recommendation_bg,
            foreground=recommendation_fg,
            padx=4,
            pady=2,
            borderwidth=0,
            anchor="w",
            justify="left",
        ).grid(
            row=5,
            column=0,
            sticky="w",
            pady=(6, 0),
        )

        details_row = 6

        if reason:
            reason_bg, reason_fg = self._reason_colors()

            tk.Label(
                item_frame,
                text=f"✓ {reason}",
                font=("Segoe UI", 8),
                background=reason_bg,
                foreground=reason_fg,
                anchor="w",
                justify="left",
                wraplength=330,
                padx=4,
                pady=2,
                borderwidth=0,
            ).grid(
                row=details_row,
                column=0,
                sticky="ew",
                pady=(4, 0),
            )
            details_row += 1

        if warning:
            warning_bg, warning_fg = (
                self._warning_colors()
            )

            tk.Label(
                item_frame,
                text=f"⚠ {warning}",
                font=("Segoe UI", 8),
                background=warning_bg,
                foreground=warning_fg,
                anchor="w",
                justify="left",
                wraplength=330,
                padx=4,
                pady=2,
                borderwidth=0,
            ).grid(
                row=details_row,
                column=0,
                sticky="ew",
                pady=(4, 0),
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
            pady=(5, 0),
        )

    def _build_metric_badge(
        self,
        *,
        parent: ttk.Frame,
        column: int,
        text: str,
        background: str,
        foreground: str,
    ) -> None:
        """Buduje małą kolorową etykietę wskaźnika."""

        tk.Label(
            parent,
            text=f" {text} ",
            font=("Segoe UI", 8, "bold"),
            background=background,
            foreground=foreground,
            padx=2,
            pady=1,
            borderwidth=0,
        ).grid(
            row=0,
            column=column,
            sticky="w",
            padx=(0, 4),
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
    def _optional_score(value: Any) -> int | None:
        """Zwraca wynik 0-100 albo None przy braku danych."""

        if value is None:
            return None

        try:
            score = int(float(value))
        except (TypeError, ValueError):
            return None

        return max(0, min(score, 100))

    @staticmethod
    def _score_text(value: int | None) -> str:
        """Formatuje wynik techniczny."""

        if value is None:
            return "BRAK"

        return f"{value}/100"

    @staticmethod
    def _risk_text(risk: str) -> str:
        """Zamienia nazwę ryzyka na polski tekst."""

        risk_names = {
            "LOW": "NISKIE",
            "MEDIUM": "ŚREDNIE",
            "HIGH": "WYSOKIE",
            "UNKNOWN": "BRAK",
        }

        return risk_names.get(
            risk,
            risk or "BRAK",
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

    def _action_colors(
        self,
        action: str,
    ) -> tuple[str, str]:
        """Zwraca kolory etykiety priorytetu."""

        styles = {
            "KUP TRANSZĘ": (
                self.COLOR_GREEN_BG,
                self.COLOR_GREEN_FG,
            ),
            "LIMIT / OBSERWUJ": (
                self.COLOR_YELLOW_BG,
                self.COLOR_YELLOW_FG,
            ),
            "CZEKAJ": (
                self.COLOR_BLUE_BG,
                self.COLOR_BLUE_FG,
            ),
        }

        return styles.get(
            action,
            (
                self.COLOR_BLUE_BG,
                self.COLOR_BLUE_FG,
            ),
        )

    def _score_colors(
        self,
        score: int | None,
    ) -> tuple[str, str]:
        """Zwraca kolory wyniku technicznego lub siły zakupu."""

        if score is None:
            return (
                self.COLOR_GRAY_BG,
                self.COLOR_GRAY_FG,
            )

        if score >= 70:
            return (
                self.COLOR_GREEN_BG,
                self.COLOR_GREEN_FG,
            )

        if score >= 50:
            return (
                self.COLOR_YELLOW_BG,
                self.COLOR_YELLOW_FG,
            )

        return (
            self.COLOR_RED_BG,
            self.COLOR_RED_FG,
        )

    def _risk_colors(
        self,
        risk: str,
    ) -> tuple[str, str]:
        """Zwraca kolory poziomu ryzyka."""

        styles = {
            "LOW": (
                self.COLOR_GREEN_BG,
                self.COLOR_GREEN_FG,
            ),
            "MEDIUM": (
                self.COLOR_YELLOW_BG,
                self.COLOR_YELLOW_FG,
            ),
            "HIGH": (
                self.COLOR_RED_BG,
                self.COLOR_RED_FG,
            ),
            "UNKNOWN": (
                self.COLOR_GRAY_BG,
                self.COLOR_GRAY_FG,
            ),
        }

        return styles.get(
            risk,
            (
                self.COLOR_GRAY_BG,
                self.COLOR_GRAY_FG,
            ),
        )

    def _recommendation_colors(
        self,
        recommendation: str,
    ) -> tuple[str, str]:
        """Zwraca kolory rekomendacji Portfolio Intelligence."""

        if recommendation == "DOKUP PRZY KOREKCIE":
            return (
                self.COLOR_GREEN_BG,
                self.COLOR_GREEN_FG,
            )

        if recommendation in {
            "OBSERWUJ",
            "WSTRZYMAJ SIĘ",
        }:
            return (
                self.COLOR_YELLOW_BG,
                self.COLOR_YELLOW_FG,
            )

        if recommendation in {
            "NIE ZWIĘKSZAJ",
            "ROZWAŻ REDUKCJĘ",
        }:
            return (
                self.COLOR_RED_BG,
                self.COLOR_RED_FG,
            )

        return (
            self.COLOR_GRAY_BG,
            self.COLOR_GRAY_FG,
        )

    def _reason_colors(self) -> tuple[str, str]:
        """Zwraca kolory pozytywnego uzasadnienia."""

        return (
            self.COLOR_GREEN_BG,
            self.COLOR_GREEN_FG,
        )

    def _warning_colors(self) -> tuple[str, str]:
        """Zwraca kolory ostrzeżenia."""

        return (
            self.COLOR_RED_BG,
            self.COLOR_RED_FG,
        )


purchase_widget_class = PurchaseWidget
