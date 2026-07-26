"""
Purchase Widget
===============

Widget prezentujący propozycje wykorzystania dostępnej gotówki
na Dashboardzie Inwestora 4.0.

RC1.16.0b.2 — integracja z Dashboard Theme Engine:
- całkowicie przebudowany układ kart zakupowych,
- sekcje układane automatycznie jedna pod drugą,
- brak ręcznego współdzielenia numerów wierszy,
- większy i czytelniejszy ticker,
- rekomendacja AI bezpośrednio pod nazwą spółki,
- równomiernie rozmieszczone wskaźniki,
- pełnoszeroki blok parametrów zlecenia,
- osobne sekcje uzasadnienia i ostrzeżenia,
- zachowanie logiki PurchaseService bez zmian,
- kolory, fonty, odstępy i wymiary pobierane ze wspólnego motywu.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING, Any

from app.core.services.purchase_service import (
    PurchaseRecommendation,
    purchase_service,
)
from app.dashboard.widgets.scrollable_frame import ScrollableFrame
from app.dashboard.widgets.theme_support import DashboardThemeMixin

if TYPE_CHECKING:
    from app.intelligence.dashboard_intelligence import DashboardData


class PurchaseWidget(DashboardThemeMixin, ttk.LabelFrame):
    """Prezentuje przewijany plan proponowanych zakupów."""

    def __init__(self, parent: Any) -> None:
        self._set_dashboard_theme("light")
        self._cash_plan: dict | None = None
        self.MAX_VISIBLE_ROWS = (
            self.layout.max_purchase_rows
        )

        super().__init__(
            parent,
            text="CENTRUM ZAKUPÓW 2.0",
            padding=self.spacing.panel,
        )

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        self.cash_label = ttk.Label(
            self,
            text="Dostępna gotówka: --",
            font=self.fonts.section_title,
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
            font=self.fonts.small,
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
            canvas_height=self.layout.purchase_canvas_height,
        )
        self.scrollable_frame.grid(
            row=2,
            column=0,
            sticky="nsew",
        )

        self.content_frame = self.scrollable_frame.content_frame
        self.content_frame.columnconfigure(0, weight=1)

        self.scrollable_frame.apply_palette(
            self.palette.background,
        )

        self.refresh()

    def on_theme_changed(self, mode: str) -> None:
        """Przełącza motyw bez ponownego pobierania danych."""

        self._set_dashboard_theme(mode)
        self.MAX_VISIBLE_ROWS = (
            self.layout.max_purchase_rows
        )

        self.configure(
            padding=self.spacing.panel,
        )
        self.cash_label.configure(
            font=self.fonts.section_title,
        )
        self.portfolio_label.configure(
            font=self.fonts.small,
        )
        self.scrollable_frame.canvas.configure(
            height=self.layout.purchase_canvas_height,
        )
        self.scrollable_frame.apply_palette(
            self.palette.background,
        )

        if self._cash_plan is not None:
            self.update_data(self._cash_plan)

    def _clear(self) -> None:
        """Usuwa dotychczasową zawartość widgetu."""

        for widget in self.content_frame.winfo_children():
            widget.destroy()

    def refresh(
        self,
        data: DashboardData | None = None,
    ) -> None:
        """
        Odświeża plan zakupów.

        Jeśli przekazano DashboardData, widget korzysta ze wspólnego
        planu zakupów. Bez argumentu zachowuje dotychczasowy sposób
        samodzielnego pobierania danych.
        """

        if data is None:
            plan = purchase_service.get_purchase_plan()
        else:
            plan = data.purchase_plan

        self.update_data(plan)

    def update_data(self, cash_plan: dict) -> None:
        """
        Aktualizuje widget na podstawie rozszerzonego
        planu wykorzystania gotówki.
        """

        self._cash_plan = cash_plan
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

        recommendations = cash_plan.get(
            "recommendations"
        )

        if recommendations:
            purchase_recommendations = list(
                recommendations
            )
        else:
            purchase_recommendations = [
                PurchaseRecommendation(**row)
                for row in cash_plan.get("rows", [])
            ]

        purchase_recommendations = [
            recommendation
            for recommendation in purchase_recommendations
            if self._as_int(
                recommendation.quantity
            ) > 0
        ]

        if not purchase_recommendations:
            self._show_empty_state()
            return

        visible_recommendations = (
            purchase_recommendations[
                :self.MAX_VISIBLE_ROWS
            ]
        )

        running_cash = deployable

        for row_number, recommendation in enumerate(
            visible_recommendations
        ):
            amount = self._as_float(
                recommendation.amount_pln
            )

            running_cash = max(
                0.0,
                running_cash - amount,
            )

            self._build_purchase_card(
                row_number=row_number,
                recommendation=recommendation,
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
        recommendation: PurchaseRecommendation,
        running_cash: float,
    ) -> None:
        """Buduje kompletną kartę propozycji zakupu."""

        quantity = self._as_int(
            recommendation.quantity
        )
        amount = self._as_float(
            recommendation.amount_pln
        )
        projected_weight = self._as_float(
            recommendation.projected_weight
        )

        technical_score = self._optional_score(
            recommendation.technical_score
        )
        buy_strength = self._optional_score(
            recommendation.buy_strength
        )

        risk = str(
            recommendation.risk or "UNKNOWN"
        ).strip().upper()

        recommendation_text = str(
            recommendation.recommendation or "BRAK ANALIZY"
        ).strip().upper()

        action = str(
            recommendation.action or "OBSERWUJ"
        ).strip().upper()

        signal = str(
            recommendation.signal or "BRAK SYGNAŁU"
        ).strip()

        reason = self._first_text(
            recommendation.reasons
        )
        warning = self._first_text(
            recommendation.warnings
        )

        card = tk.Frame(
            self.content_frame,
            background=self.palette.card_bg,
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
            recommendation=recommendation,
            priority=row_number + 1,
            action=action,
        )

        self._build_recommendation(
            parent=card,
            recommendation=recommendation_text,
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
        recommendation: PurchaseRecommendation,
        priority: int,
        action: str,
    ) -> None:
        """Buduje nagłówek z tickerem, nazwą i priorytetem."""

        ticker = str(
            recommendation.ticker or ""
        ).strip() or "BRAK TICKERA"

        name = str(
            recommendation.name or ""
        ).strip()

        header = tk.Frame(
            parent,
            background=self.palette.card_bg,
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
            font=self.fonts.ticker,
            background=self.palette.card_bg,
            foreground=self.palette.order_fg,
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
            font=self.fonts.small_bold,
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
                font=self.fonts.small,
                background=self.palette.card_bg,
                foreground=self.palette.muted,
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
            background=self.palette.card_bg,
        )
        recommendation_row.pack(
            fill="x",
            pady=(0, 6),
        )

        tk.Label(
            recommendation_row,
            text=f" AI: {recommendation} ",
            font=self.fonts.body_bold,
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
            background=self.palette.card_bg,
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
            background=self.palette.separator,
            height=self.layout.separator_height,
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
            background=self.palette.order_bg,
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
            font=self.fonts.body_bold,
            background=self.palette.order_bg,
            foreground=self.palette.order_fg,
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
            font=self.fonts.small,
            background=self.palette.order_bg,
            foreground=self.palette.muted,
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
            font=self.fonts.metric_value,
            background=self.palette.order_bg,
            foreground=self.palette.order_fg,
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
            font=self.fonts.small,
            background=reason_bg,
            foreground=reason_fg,
            anchor="w",
            justify="left",
            wraplength=self.layout.purchase_text_wrap,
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
            font=self.fonts.small,
            background=warning_bg,
            foreground=warning_fg,
            anchor="w",
            justify="left",
            wraplength=self.layout.purchase_text_wrap,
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
            font=self.fonts.small,
            background=self.palette.card_bg,
            foreground=self.palette.muted,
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
            background=self.palette.card_bg,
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
            font=self.fonts.metric,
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
                self.palette.positive_bg,
                self.palette.positive_fg,
            ),
            "LIMIT / OBSERWUJ": (
                self.palette.warning_bg,
                self.palette.warning_fg,
            ),
            "CZEKAJ": (
                self.palette.info_bg,
                self.palette.info_fg,
            ),
        }

        return styles.get(
            action,
            (
                self.palette.warning_bg,
                self.palette.warning_fg,
            ),
        )

    def _score_colors(
        self,
        score: int | None,
    ) -> tuple[str, str]:
        """Zwraca kolory techniki lub siły zakupu."""

        if score is None:
            return (
                self.palette.neutral_bg,
                self.palette.neutral_fg,
            )

        if score >= 70:
            return (
                self.palette.positive_bg,
                self.palette.positive_fg,
            )

        if score >= 50:
            return (
                self.palette.warning_bg,
                self.palette.warning_fg,
            )

        return (
            self.palette.negative_bg,
            self.palette.negative_fg,
        )

    def _risk_colors(
        self,
        risk: str,
    ) -> tuple[str, str]:
        """Zwraca kolory poziomu ryzyka."""

        styles = {
            "LOW": (
                self.palette.positive_bg,
                self.palette.positive_fg,
            ),
            "MEDIUM": (
                self.palette.warning_bg,
                self.palette.warning_fg,
            ),
            "HIGH": (
                self.palette.negative_bg,
                self.palette.negative_fg,
            ),
            "UNKNOWN": (
                self.palette.neutral_bg,
                self.palette.neutral_fg,
            ),
        }

        return styles.get(
            risk,
            (
                self.palette.neutral_bg,
                self.palette.neutral_fg,
            ),
        )

    def _recommendation_colors(
        self,
        recommendation: str,
    ) -> tuple[str, str]:
        """Zwraca kolory rekomendacji Portfolio Intelligence."""

        if recommendation == "DOKUP PRZY KOREKCIE":
            return (
                self.palette.positive_bg,
                self.palette.positive_fg,
            )

        if recommendation in {
            "OBSERWUJ",
            "WSTRZYMAJ SIĘ",
        }:
            return (
                self.palette.warning_bg,
                self.palette.warning_fg,
            )

        if recommendation in {
            "NIE ZWIĘKSZAJ",
            "ROZWAŻ REDUKCJĘ",
        }:
            return (
                self.palette.negative_bg,
                self.palette.negative_fg,
            )

        return (
            self.palette.neutral_bg,
            self.palette.neutral_fg,
        )

    def _reason_colors(self) -> tuple[str, str]:
        """Zwraca kolory pozytywnego uzasadnienia."""

        return (
            self.palette.positive_bg,
            self.palette.positive_fg,
        )

    def _warning_colors(self) -> tuple[str, str]:
        """Zwraca kolory ostrzeżenia."""

        return (
            self.palette.negative_bg,
            self.palette.negative_fg,
        )


purchase_widget_class = PurchaseWidget
