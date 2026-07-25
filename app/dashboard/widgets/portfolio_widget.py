from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING

from app.core.services.portfolio_service import portfolio_service
from app.dashboard.formatters import format_pln
from app.dashboard.widgets.theme_support import DashboardThemeMixin
from app.intelligence.portfolio_intelligence import (
    PortfolioRanking,
    portfolio_intelligence,
)

if TYPE_CHECKING:
    from app.intelligence.dashboard_intelligence import DashboardData


class PortfolioWidget(
    DashboardThemeMixin,
    ttk.LabelFrame,
):
    """Widget prezentujący podsumowanie i ranking portfela."""

    def __init__(self, parent):
        self._set_dashboard_theme()

        super().__init__(
            parent,
            text="💼 PORTFEL",
            padding=self.spacing.page,
        )

        self._last_summary = None
        self._last_ranking: PortfolioRanking | None = None

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        self.summary_frame = ttk.Frame(self)
        self.summary_frame.columnconfigure(0, weight=1)
        self.summary_frame.columnconfigure(1, weight=0)

        self.value_var = ttk.Label(
            self.summary_frame,
            font=self.fonts.screen_title,
            anchor="w",
        )

        self.value_desc = ttk.Label(
            self.summary_frame,
            text="Wycena otwartych pozycji w bazie",
            font=self.fonts.body,
            foreground=self.palette.neutral_fg,
            anchor="w",
        )

        self.separator = ttk.Separator(
            self.summary_frame,
            orient="horizontal",
        )

        self.positions_label = ttk.Label(
            self.summary_frame,
            text="Pozycje",
            font=self.fonts.body_bold,
            anchor="w",
        )

        self.positions_var = ttk.Label(
            self.summary_frame,
            font=self.fonts.decision_title,
            anchor="e",
        )

        self.profit_label = ttk.Label(
            self.summary_frame,
            text="Wynik",
            font=self.fonts.body_bold,
            anchor="w",
        )

        self.profit_var = ttk.Label(
            self.summary_frame,
            font=self.fonts.decision_title,
            anchor="e",
        )

        self.cash_label = ttk.Label(
            self.summary_frame,
            text="Gotówka",
            font=self.fonts.body_bold,
            anchor="w",
        )

        self.cash_var = ttk.Label(
            self.summary_frame,
            font=self.fonts.decision_title,
            anchor="e",
        )

        self.warning_var = ttk.Label(
            self,
            text="⚠ Dane wymagają uzgodnienia z XTB",
            font=self.fonts.body,
            foreground=self.status_colors.attention_fg,
            anchor="w",
        )

        canvas_background = self.palette.surface

        self.ranking_container = ttk.Frame(self)
        self.ranking_container.columnconfigure(0, weight=1)
        self.ranking_container.rowconfigure(0, weight=1)

        self.ranking_canvas = tk.Canvas(
            self.ranking_container,
            highlightthickness=0,
            borderwidth=0,
            background=canvas_background,
        )

        self.ranking_scrollbar = ttk.Scrollbar(
            self.ranking_container,
            orient="vertical",
            command=self.ranking_canvas.yview,
        )

        self.ranking_canvas.configure(
            yscrollcommand=self.ranking_scrollbar.set,
        )

        self.ranking_frame = ttk.Frame(
            self.ranking_canvas,
        )

        self.ranking_frame.columnconfigure(0, weight=1)

        self.ranking_window = self.ranking_canvas.create_window(
            (0, 0),
            window=self.ranking_frame,
            anchor="nw",
        )

        self.ranking_canvas.grid(
            row=0,
            column=0,
            sticky="nsew",
        )

        self.ranking_scrollbar.grid(
            row=0,
            column=1,
            sticky="ns",
        )

        self.ranking_separator = ttk.Separator(
            self.ranking_frame,
            orient="horizontal",
        )

        self.ranking_title = ttk.Label(
            self.ranking_frame,
            text="🏆 RANKING PORTFELA",
            font=self.fonts.section_title,
            anchor="w",
        )

        self.quality_var = ttk.Label(
            self.ranking_frame,
            font=self.fonts.ticker,
            anchor="w",
        )

        self.best_stock_var = ttk.Label(
            self.ranking_frame,
            font=self.fonts.body_bold,
            anchor="w",
            justify="left",
        )

        self.best_buy_var = ttk.Label(
            self.ranking_frame,
            font=self.fonts.body,
            anchor="w",
            justify="left",
        )

        self.highest_risk_var = ttk.Label(
            self.ranking_frame,
            font=self.fonts.body,
            anchor="w",
        )

        self.weakest_stock_var = ttk.Label(
            self.ranking_frame,
            font=self.fonts.body,
            anchor="w",
        )

        self.priority_var = ttk.Label(
            self.ranking_frame,
            font=self.fonts.body_bold,
            anchor="w",
            justify="left",
            foreground=self.status_colors.attention_fg,
        )

        self.summary_frame.grid(
            row=0,
            column=0,
            sticky="ew",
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

        self.positions_label.grid(
            row=3,
            column=0,
            sticky="w",
            pady=(0, 8),
        )

        self.positions_var.grid(
            row=3,
            column=1,
            sticky="e",
            pady=(0, 8),
        )

        self.profit_label.grid(
            row=4,
            column=0,
            sticky="w",
            pady=(0, 8),
        )

        self.profit_var.grid(
            row=4,
            column=1,
            sticky="e",
            pady=(0, 8),
        )

        self.cash_label.grid(
            row=5,
            column=0,
            sticky="w",
            pady=(0, 8),
        )

        self.cash_var.grid(
            row=5,
            column=1,
            sticky="e",
            pady=(0, 8),
        )

        self.warning_var.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(6, 0),
        )

        self.ranking_container.grid(
            row=2,
            column=0,
            sticky="nsew",
            pady=(16, 0),
        )

        self.ranking_separator.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 12),
        )

        self.ranking_title.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        self.quality_var.grid(
            row=2,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        self.best_stock_var.grid(
            row=3,
            column=0,
            sticky="ew",
            pady=(0, 7),
        )

        self.best_buy_var.grid(
            row=4,
            column=0,
            sticky="ew",
            pady=(0, 7),
        )

        self.highest_risk_var.grid(
            row=5,
            column=0,
            sticky="ew",
            pady=(0, 7),
        )

        self.weakest_stock_var.grid(
            row=6,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        self.priority_var.grid(
            row=7,
            column=0,
            sticky="ew",
            pady=(0, 8),
        )

        self.bind(
            "<Configure>",
            self._update_wraplength,
        )

        self.ranking_frame.bind(
            "<Configure>",
            self._update_ranking_scrollregion,
        )

        self.ranking_canvas.bind(
            "<Configure>",
            self._update_ranking_width,
        )

        self.ranking_canvas.bind(
            "<Enter>",
            self._bind_mousewheel,
        )

        self.ranking_canvas.bind(
            "<Leave>",
            self._unbind_mousewheel,
        )

        self.refresh()

    def on_theme_changed(self, mode: str) -> None:
        """
        Aktualizuje wygląd widgetu bez ponownego pobierania danych.
        """

        self._set_dashboard_theme(mode)

        self.configure(
            padding=self.spacing.page,
        )

        self.value_var.configure(
            font=self.fonts.screen_title,
        )
        self.value_desc.configure(
            font=self.fonts.body,
            foreground=self.palette.neutral_fg,
        )
        self.positions_label.configure(
            font=self.fonts.body_bold,
        )
        self.positions_var.configure(
            font=self.fonts.decision_title,
        )
        self.profit_label.configure(
            font=self.fonts.body_bold,
        )
        self.profit_var.configure(
            font=self.fonts.decision_title,
        )
        self.cash_label.configure(
            font=self.fonts.body_bold,
        )
        self.cash_var.configure(
            font=self.fonts.decision_title,
        )
        self.warning_var.configure(
            font=self.fonts.body,
            foreground=self.status_colors.attention_fg,
        )

        self.ranking_canvas.configure(
            background=self.palette.surface,
        )
        self.ranking_title.configure(
            font=self.fonts.section_title,
        )
        self.quality_var.configure(
            font=self.fonts.ticker,
        )
        self.best_stock_var.configure(
            font=self.fonts.body_bold,
        )
        self.best_buy_var.configure(
            font=self.fonts.body,
        )
        self.highest_risk_var.configure(
            font=self.fonts.body,
        )
        self.weakest_stock_var.configure(
            font=self.fonts.body,
        )
        self.priority_var.configure(
            font=self.fonts.body_bold,
            foreground=self.status_colors.attention_fg,
        )

        self._render_summary(self._last_summary)

        if self._last_ranking is not None:
            self._refresh_ranking(
                ranking=self._last_ranking,
                preloaded=True,
            )

    def _render_summary(self, summary) -> None:
        """Prezentuje zapamiętane podsumowanie portfela."""

        if summary is None:
            self.value_var.configure(
                text="Brak danych",
            )
            self.positions_var.configure(
                text="--",
            )
            self.profit_var.configure(
                text="--",
                foreground=self.status_colors.critical_fg,
            )
            self.cash_var.configure(
                text="--",
                foreground=self.palette.neutral_fg,
            )
            return

        self.value_var.configure(
            text=format_pln(summary.portfolio_value),
        )
        self.positions_var.configure(
            text=str(summary.positions),
        )

        profit = summary.portfolio_profit

        if profit >= 0:
            profit_color = self.status_colors.ok_fg
        else:
            profit_color = self.status_colors.critical_fg

        self.profit_var.configure(
            text=format_pln(profit),
            foreground=profit_color,
        )
        self.cash_var.configure(
            text=format_pln(summary.available_cash),
            foreground=self.status_colors.info_fg,
        )

    def _update_wraplength(self, event):
        """Dopasowuje tekst rankingu do szerokości panelu."""

        wraplength = max(event.width - 76, 180)

        self.priority_var.configure(
            wraplength=wraplength,
        )

        self.best_buy_var.configure(
            wraplength=wraplength,
        )

        self.best_stock_var.configure(
            wraplength=wraplength,
        )

    def _update_ranking_scrollregion(self, _event=None):
        """Aktualizuje zakres przewijania rankingu."""

        self.ranking_canvas.configure(
            scrollregion=self.ranking_canvas.bbox("all"),
        )

    def _update_ranking_width(self, event):
        """Dopasowuje szerokość ramki do Canvas."""

        self.ranking_canvas.itemconfigure(
            self.ranking_window,
            width=event.width,
        )

    def _bind_mousewheel(self, _event=None):
        """Włącza przewijanie kółkiem nad rankingiem."""

        self.ranking_canvas.bind_all(
            "<MouseWheel>",
            self._on_mousewheel,
        )

        self.ranking_canvas.bind_all(
            "<Button-4>",
            self._on_mousewheel_linux_up,
        )

        self.ranking_canvas.bind_all(
            "<Button-5>",
            self._on_mousewheel_linux_down,
        )

    def _unbind_mousewheel(self, _event=None):
        """Wyłącza globalne powiązanie kółka."""

        self.ranking_canvas.unbind_all("<MouseWheel>")
        self.ranking_canvas.unbind_all("<Button-4>")
        self.ranking_canvas.unbind_all("<Button-5>")

    def _on_mousewheel(self, event):
        """Obsługuje kółko myszy w Windows i części środowisk X11."""

        direction = -1 if event.delta > 0 else 1

        self.ranking_canvas.yview_scroll(
            direction,
            "units",
        )

    def _on_mousewheel_linux_up(self, _event):
        """Przewija ranking w górę w systemie Linux."""

        self.ranking_canvas.yview_scroll(
            -1,
            "units",
        )

    def _on_mousewheel_linux_down(self, _event):
        """Przewija ranking w dół w systemie Linux."""

        self.ranking_canvas.yview_scroll(
            1,
            "units",
        )


    @staticmethod
    def _trend_icon(trend: str) -> str:
        """Zwraca czytelny symbol trendu."""

        return {
            "UP": "↑",
            "DOWN": "↓",
            "NEUTRAL": "→",
        }.get(str(trend).upper(), "→")

    @classmethod
    def _technical_suffix(cls, insight) -> str:
        """Buduje krótki opis wyniku technicznego."""

        parts = [
            f" • {cls._trend_icon(insight.trend)} "
            f"{insight.trend}"
        ]

        if insight.technical_score is not None:
            parts.append(
                f" • techn. {insight.technical_score}/100"
            )

        return "".join(parts)

    @staticmethod
    def _signal_suffix(insight) -> str:
        """Dodaje sygnał skanera do kandydata zakupowego."""

        signal = str(insight.scan_signal).strip()

        if not signal:
            return ""

        return f" • {signal}"

    @staticmethod
    def _trend_description(trend: str) -> tuple[str, str]:
        """Zwraca symbol i polski opis trendu."""

        normalized = str(trend).strip().upper()

        descriptions = {
            "UP": ("⬆", "WZROSTOWY"),
            "DOWN": ("⬇", "SPADKOWY"),
            "NEUTRAL": ("➡", "NEUTRALNY"),
        }

        return descriptions.get(
            normalized,
            ("➡", "NIEOKREŚLONY"),
        )

    @classmethod
    def _build_buy_candidate_text(cls, insight) -> str:
        """Buduje kompaktowy opis kandydata do zakupu."""

        trend_icon, trend_text = cls._trend_description(
            insight.trend
        )

        if insight.technical_score is not None:
            technical_text = (
                f"{insight.technical_score}/100"
            )
        else:
            technical_text = "brak skanu"

        signal = str(insight.scan_signal).strip()
        signal_text = signal if signal else "brak"

        if insight.rsi is not None:
            signal_text += f" • RSI: {insight.rsi:.1f}"

        lines = [
            "🛒 OBSERWUJ POD ZAKUP",
            (
                f"{insight.ticker} • siła zakupu "
                f"{insight.buy_strength}/100"
            ),
            (
                f"Technika: {technical_text} • "
                f"Trend: {trend_icon} {trend_text}"
            ),
            f"Sygnał: {signal_text}",
        ]

        return "\n".join(lines)

    def _buy_candidate_color(
        self,
        buy_strength: int,
    ) -> str:
        """Dobiera kolor sekcji według siły zakupu."""

        if buy_strength >= 75:
            return self.status_colors.ok_fg

        if buy_strength >= 55:
            return self.status_colors.attention_fg

        return self.palette.neutral_fg

    def refresh(
        self,
        data: DashboardData | None = None,
    ) -> None:
        """
        Odświeża podsumowanie i ranking portfela.

        Jeśli przekazano DashboardData, widget korzysta ze wspólnego
        modelu Dashboardu. Bez argumentu zachowuje dotychczasowy,
        samodzielny sposób pobierania danych.
        """

        if data is None:
            summary = portfolio_service.get_summary()
        else:
            summary = data.summary

        self._last_summary = summary
        self._render_summary(summary)

        if data is None:
            self._refresh_ranking()
        else:
            self._refresh_ranking(
                ranking=data.ranking,
                preloaded=True,
            )

    def _refresh_ranking(
        self,
        ranking: PortfolioRanking | None = None,
        *,
        preloaded: bool = False,
    ) -> None:
        """Pobiera lub prezentuje gotowy ranking portfela."""

        if not preloaded:
            try:
                positions = portfolio_service.get_positions()
                ranking = portfolio_intelligence.rank_portfolio(
                    positions
                )
            except Exception:
                self._show_ranking_error()
                return

        if ranking is None:
            self._last_ranking = None
            self._show_empty_ranking()
            return

        self._last_ranking = ranking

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
            trend_icon, trend_text = self._trend_description(
                best_stock.trend
            )

            if best_stock.technical_score is not None:
                technical_text = (
                    f"{best_stock.technical_score}/100"
                )
            else:
                technical_text = "brak skanu"

            self.best_stock_var.config(
                text=(
                    "🏆 NAJLEPSZA POZYCJA\n"
                    f"{best_stock.ticker} • "
                    f"{best_stock.score}/100\n"
                    f"Trend: {trend_icon} {trend_text} • "
                    f"Technika: {technical_text}"
                ),
                foreground=self.status_colors.ok_fg,
            )

        if best_buy is not None:
            self.best_buy_var.config(
                text=self._build_buy_candidate_text(
                    best_buy
                ),
                foreground=self._buy_candidate_color(
                    best_buy.buy_strength
                ),
            )

        if highest_risk is not None:
            risk_color = {
                "LOW": self.status_colors.ok_fg,
                "MEDIUM": self.status_colors.attention_fg,
                "HIGH": self.status_colors.critical_fg,
            }.get(
                highest_risk.risk,
                self.palette.neutral_fg,
            )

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
                foreground=self.status_colors.critical_fg,
            )

        self.priority_var.config(
            text=(
                f"🎯 Priorytet: "
                f"{self._shorten_priority(ranking.priority)}"
            ),
        )

    def _quality_color(
        self,
        score: int,
    ) -> str:
        """Zwraca kolor wskaźnika jakości portfela."""

        if score < 40:
            return self.status_colors.critical_fg

        if score < 60:
            return self.status_colors.attention_fg

        return self.status_colors.ok_fg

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
            foreground=self.palette.neutral_fg,
        )
        self.best_stock_var.config(
            text="Brak pozycji do analizy.",
            foreground=self.palette.neutral_fg,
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
            foreground=self.status_colors.critical_fg,
        )
        self.best_stock_var.config(
            text="Nie udało się pobrać rankingu portfela.",
            foreground=self.status_colors.critical_fg,
        )
        self.best_buy_var.config(text="")
        self.highest_risk_var.config(text="")
        self.weakest_stock_var.config(text="")
        self.priority_var.config(
            text="🎯 Priorytet: sprawdź dane portfela.",
        )
