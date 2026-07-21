"""
Purchase Widget
===============

Widget prezentujący propozycje wykorzystania dostępnej gotówki
na Dashboardzie Inwestora 4.0.

RC1.16.0a v2 — Dashboard UX:
- całkowicie przebudowany układ kart zakupowych,
- sekcje układane automatycznie jedna pod drugą,
- brak ręcznego współdzielenia numerów wierszy,
- większy i czytelniejszy ticker,
- rekomendacja AI bezpośrednio pod nazwą spółki,
- równomiernie rozmieszczone wskaźniki,
- pełnoszeroki blok parametrów zlecenia,
- osobne sekcje uzasadnienia i ostrzeżenia,
- zachowanie logiki PurchaseService bez zmian.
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

    COLOR_CARD_BG = "#F7F8FA"
    COLOR_ORDER_BG = "#F1F3F5"
    COLOR_ORDER_FG = "#263238"

    COLOR_SEPARATOR = "#C8CDD2"
    COLOR_TEXT_MUTED = "#52606D"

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

        self.content_frame = self.scrollable_frame.content_frame
        self.content_frame.columnconfigure(0, weight=1)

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
        """Buduje kompletną kartę propozycji zakupu."""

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
        buy_strength = self._optional_score(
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

        card = tk.Frame(
            self.content_frame,
            background=self.COLOR_CARD_BG,
            padx=8,
            pady=8,
            borderwidth=0,
            highlightthickness=0,
        )
        card.grid(
            row=row_number,
            column=0,
            sticky="ew",
            padx=(0, 2),
            pady=(0, 6),
        )

        self._build_header(
            parent=card,
            row=row,
            priority=row_number + 1,
            action=action,
        )

        self._build_recommendation(
            parent=card,
            recommendation=recommendation,
        )

        self._build_metrics(
            parent=card,
            technical_score=technical_score,
            buy_strength=buy_strength,
            risk=risk,
        )

        self._build_separator(card)

        self._build_order_block(
            parent=card,
            action=action,
            signal=signal,
            quantity=quantity,
            amount=amount,
        )

        if reason:
            self._build_reason(
                parent=card,
                text=reason,
            )

        if warning:
            self._build_warning(
                parent=card,
                text=warning,
            )

        self._build_footer(
            parent=card,
            projected_weight=projected_weight,
            running_cash=running_cash,
        )

    def _build_header(
        self,
        *,
        parent: tk.Frame,
        row: dict,
        priority: int,
        action: str,
    ) -> None:
        """Buduje nagłówek z tickerem, nazwą i priorytetem."""

        ticker = str(
            row.get("ticker", "")
        ).strip() or "BRAK TICKERA"

        name = str(
            row.get("name", "")
        ).strip()

        header = tk.Frame(
            parent,
            background=self.COLOR_CARD_BG,
        )
        header.pack(
            fill="x",
            anchor="n",
        )

        header.columnconfigure(0, weight=1)
        header.columnconfigure(1, weight=0)

        tk.Label(
            header,
            text=ticker,
            font=("Segoe UI", 15, "bold"),
            background=self.COLOR_CARD_BG,
            foreground=self.COLOR_ORDER_FG,
            anchor="w",
            justify="left",
        ).grid(
            row=0,
            column=0,
            sticky="w",
        )

        badge_bg, badge_fg = self._action_colors(
            action
        )

        tk.Label(
            header,
            text=f" PRIORYTET {priority} ",
            font=("Segoe UI", 8, "bold"),
            background=badge_bg,
            foreground=badge_fg,
            padx=4,
            pady=2,
            borderwidth=0,
        ).grid(
            row=0,
            column=1,
            sticky="e",
            padx=(10, 2),
        )

        if name and name.upper() != ticker.upper():
            tk.Label(
                header,
                text=name,
                font=("Segoe UI", 8),
                background=self.COLOR_CARD_BG,
                foreground=self.COLOR_TEXT_MUTED,
                anchor="w",
                justify="left",
            ).grid(
                row=1,
                column=0,
                columnspan=2,
                sticky="ew",
                pady=(0, 4),
            )

    def _build_recommendation(
        self,
        *,
        parent: tk.Frame,
        recommendation: str,
    ) -> None:
        """Buduje główną rekomendację Portfolio Intelligence."""

        recommendation_bg, recommendation_fg = (
            self._recommendation_colors(
                recommendation
            )
        )

        recommendation_row = tk.Frame(
            parent,
            background=self.COLOR_CARD_BG,
        )
        recommendation_row.pack(
            fill="x",
            pady=(0, 6),
        )

        tk.Label(
            recommendation_row,
            text=f" AI: {recommendation} ",
            font=("Segoe UI", 9, "bold"),
            background=recommendation_bg,
            foreground=recommendation_fg,
            padx=6,
            pady=3,
            borderwidth=0,
            anchor="w",
            justify="left",
        ).pack(
            side="left",
            anchor="w",
        )

    def _build_metrics(
        self,
        *,
        parent: tk.Frame,
        technical_score: int | None,
        buy_strength: int | None,
        risk: str,
    ) -> None:
        """Buduje równomierny rząd trzech wskaźników."""

        metrics = tk.Frame(
            parent,
            background=self.COLOR_CARD_BG,
        )
        metrics.pack(
            fill="x",
            pady=(0, 6),
        )

        for column in range(3):
            metrics.columnconfigure(
                column,
                weight=1,
                uniform="purchase_metrics",
            )

        technical_bg, technical_fg = (
            self._score_colors(technical_score)
        )

        self._build_metric_badge(
            parent=metrics,
            column=0,
            text=(
                "TECHNIKA "
                f"{self._score_short_text(technical_score)}"
            ),
            background=technical_bg,
            foreground=technical_fg,
        )

        strength_bg, strength_fg = (
            self._score_colors(buy_strength)
        )

        self._build_metric_badge(
            parent=metrics,
            column=1,
            text=(
                "SIŁA "
                f"{self._score_short_text(buy_strength)}"
            ),
            background=strength_bg,
            foreground=strength_fg,
        )

        risk_bg, risk_fg = self._risk_colors(risk)

        self._build_metric_badge(
            parent=metrics,
            column=2,
            text=f"RYZYKO {self._risk_text(risk)}",
            background=risk_bg,
            foreground=risk_fg,
        )

    def _build_separator(
        self,
        parent: tk.Frame,
    ) -> None:
        """Buduje subtelną linię oddzielającą sekcje."""

        tk.Frame(
            parent,
            background=self.COLOR_SEPARATOR,
            height=1,
        ).pack(
            fill="x",
            pady=(1, 6),
        )

    def _build_order_block(
        self,
        *,
        parent: tk.Frame,
        action: str,
        signal: str,
        quantity: int,
        amount: float,
    ) -> None:
        """Buduje pełnoszeroki blok parametrów zlecenia."""

        order = tk.Frame(
            parent,
            background=self.COLOR_ORDER_BG,
            padx=8,
            pady=6,
            borderwidth=0,
        )
        order.pack(
            fill="x",
            pady=(0, 6),
        )

        order.columnconfigure(0, weight=1)
        order.columnconfigure(1, weight=0)

        tk.Label(
            order,
            text=action,
            font=("Segoe UI", 9, "bold"),
            background=self.COLOR_ORDER_BG,
            foreground=self.COLOR_ORDER_FG,
            anchor="w",
            justify="left",
        ).grid(
            row=0,
            column=0,
            sticky="w",
        )

        tk.Label(
            order,
            text=signal,
            font=("Segoe UI", 8),
            background=self.COLOR_ORDER_BG,
            foreground=self.COLOR_TEXT_MUTED,
            anchor="e",
            justify="right",
        ).grid(
            row=0,
            column=1,
            sticky="e",
            padx=(12, 0),
        )

        tk.Label(
            order,
            text=(
                f"{quantity} akcji  •  "
                f"{amount:,.2f} PLN"
            ),
            font=("Segoe UI", 10, "bold"),
            background=self.COLOR_ORDER_BG,
            foreground=self.COLOR_ORDER_FG,
            anchor="w",
            justify="left",
        ).grid(
            row=1,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(4, 0),
        )

    def _build_reason(
        self,
        *,
        parent: tk.Frame,
        text: str,
    ) -> None:
        """Buduje pozytywne uzasadnienie."""

        reason_bg, reason_fg = self._reason_colors()

        tk.Label(
            parent,
            text=f"✓ {text}",
            font=("Segoe UI", 8),
            background=reason_bg,
            foreground=reason_fg,
            anchor="w",
            justify="left",
            wraplength=440,
            padx=6,
            pady=4,
            borderwidth=0,
        ).pack(
            fill="x",
            pady=(0, 5),
        )

    def _build_warning(
        self,
        *,
        parent: tk.Frame,
        text: str,
    ) -> None:
        """Buduje wyróżnione ostrzeżenie."""

        warning_bg, warning_fg = self._warning_colors()

        tk.Label(
            parent,
            text=f"⚠ {text}",
            font=("Segoe UI", 8),
            background=warning_bg,
            foreground=warning_fg,
            anchor="w",
            justify="left",
            wraplength=440,
            padx=6,
            pady=4,
            borderwidth=0,
        ).pack(
            fill="x",
            pady=(0, 5),
        )

    def _build_footer(
        self,
        *,
        parent: tk.Frame,
        projected_weight: float,
        running_cash: float,
    ) -> None:
        """Buduje stopkę karty."""

        self._build_separator(parent)

        tk.Label(
            parent,
            text=(
                f"Udział po zakupie: "
                f"{projected_weight:.1f}%  •  "
                f"Pozostanie: {running_cash:,.2f} PLN"
            ),
            font=("Segoe UI", 8),
            background=self.COLOR_CARD_BG,
            foreground=self.COLOR_TEXT_MUTED,
            anchor="w",
            justify="left",
        ).pack(
            fill="x",
            pady=(0, 1),
        )

    def _build_metric_badge(
        self,
        *,
        parent: tk.Frame,
        column: int,
        text: str,
        background: str,
        foreground: str,
    ) -> None:
        """Buduje kolorową etykietę wskaźnika."""

        container = tk.Frame(
            parent,
            background=self.COLOR_CARD_BG,
        )
        container.grid(
            row=0,
            column=column,
            sticky="ew",
            padx=(
                0 if column == 0 else 3,
                0 if column == 2 else 3,
            ),
        )

        tk.Label(
            container,
            text=text,
            font=("Segoe UI", 8, "bold"),
            background=background,
            foreground=foreground,
            padx=5,
            pady=2,
            borderwidth=0,
            anchor="center",
            justify="center",
        ).pack(
            fill="x",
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
        """Zwraca wynik 0–100 albo None przy braku danych."""

        if value is None:
            return None

        try:
            score = int(float(value))
        except (TypeError, ValueError):
            return None

        return max(0, min(score, 100))

    @staticmethod
    def _score_short_text(value: int | None) -> str:
        """Formatuje skrócony wynik wskaźnika."""

        if value is None:
            return "BRAK"

        return str(value)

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
                self.COLOR_YELLOW_BG,
                self.COLOR_YELLOW_FG,
            ),
        )

    def _score_colors(
        self,
        score: int | None,
    ) -> tuple[str, str]:
        """Zwraca kolory techniki lub siły zakupu."""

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
