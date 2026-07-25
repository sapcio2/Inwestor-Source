from __future__ import annotations

import re
import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING

from app.core.services.recommendation_level import (
    RecommendationLevel,
)
from app.dashboard.widgets.theme_support import DashboardThemeMixin
from app.intelligence.central_decision_engine import (
    central_decision_engine,
)

if TYPE_CHECKING:
    from app.intelligence.dashboard_intelligence import DashboardData


class CentralDecisionPanel(
    DashboardThemeMixin,
    ttk.LabelFrame,
):
    """Główny panel decyzyjny Dashboardu Inwestora 4.0."""

    def __init__(self, parent):
        self._set_dashboard_theme("light")

        super().__init__(
            parent,
            text="🤖 Centrum Decyzji",
            padding=(
                self.spacing.page + self.spacing.tiny,
                self.spacing.section,
            ),
        )

        self._recommendation_level: str | None = None

        self.columnconfigure(0, weight=1)

        self.header_frame = ttk.Frame(self)
        self.header_frame.grid(
            row=0,
            column=0,
            sticky="ew",
        )
        self.header_frame.columnconfigure(0, weight=1)

        self.title_label = ttk.Label(
            self.header_frame,
            font=self.fonts.decision_title,
            anchor="w",
        )
        self.title_label.grid(
            row=0,
            column=0,
            sticky="w",
        )

        self.score_label = ttk.Label(
            self.header_frame,
            font=self.fonts.decision_title,
            anchor="e",
        )
        self.score_label.grid(
            row=0,
            column=1,
            sticky="e",
            padx=(12, 0),
        )

        self.score_canvas = tk.Canvas(
            self,
            height=18,
            highlightthickness=0,
            bd=0,
        )
        self.score_canvas.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(9, 0),
        )

        self.score_status_label = ttk.Label(
            self,
            font=self.fonts.small_bold,
            anchor="e",
        )
        self.score_status_label.grid(
            row=2,
            column=0,
            sticky="ew",
            pady=(self.spacing.badge_y, 0),
        )

        self.focus_frame = ttk.Frame(self)
        self.focus_frame.grid(
            row=3,
            column=0,
            sticky="ew",
            pady=(self.spacing.card_y, 0),
        )
        self.focus_frame.columnconfigure(1, weight=1)

        self.focus_caption_label = ttk.Label(
            self.focus_frame,
            text="🎯 PRIORYTET DNIA",
            font=self.fonts.small_bold,
            anchor="w",
        )
        self.focus_caption_label.grid(
            row=0,
            column=0,
            sticky="w",
        )

        self.focus_ticker_label = ttk.Label(
            self.focus_frame,
            font=self.fonts.section_title,
            anchor="e",
        )
        self.focus_ticker_label.grid(
            row=0,
            column=1,
            sticky="e",
            padx=(10, 0),
        )

        self.summary_caption = ttk.Label(
            self,
            text="🔴 GŁÓWNY PROBLEM",
            font=self.fonts.small_bold,
            anchor="w",
        )
        self.summary_caption.grid(
            row=4,
            column=0,
            sticky="ew",
            pady=(
                self.spacing.card_y,
                self.spacing.compact,
            ),
        )

        self.summary_label = tk.Label(
            self,
            font=self.fonts.section_title,
            anchor="w",
            justify="left",
            padx=self.spacing.panel,
            pady=self.spacing.card_y - 1,
            borderwidth=0,
        )
        self.summary_label.grid(
            row=5,
            column=0,
            sticky="ew",
        )

        self.priorities_caption = ttk.Label(
            self,
            text="🎯 DZISIAJ DLA CIEBIE",
            font=self.fonts.small_bold,
            anchor="w",
        )
        self.priorities_caption.grid(
            row=6,
            column=0,
            sticky="ew",
            pady=(
                self.spacing.panel,
                self.spacing.compact,
            ),
        )

        self.priorities_frame = ttk.Frame(self)
        self.priorities_frame.grid(
            row=7,
            column=0,
            sticky="ew",
        )
        self.priorities_frame.columnconfigure(0, weight=1)

        self.priority_labels = []

        card_definitions = [
            {
                "caption": "🔴  KRYTYCZNE",
                "foreground": self.cards.critical_fg,
                "background": self.cards.critical_bg,
            },
            {
                "caption": "🟠  WAŻNE",
                "foreground": self.cards.important_fg,
                "background": self.cards.important_bg,
            },
            {
                "caption": "🟡  DO WYKONANIA",
                "foreground": self.cards.action_fg,
                "background": self.cards.action_bg,
            },
        ]

        for row, card in enumerate(card_definitions):
            label = tk.Label(
                self.priorities_frame,
                font=self.fonts.body_bold,
                anchor="w",
                justify="left",
                padx=self.spacing.panel,
                pady=self.spacing.compact + 1,
                borderwidth=0,
                foreground=card["foreground"],
                background=card["background"],
            )
            label.grid(
                row=row,
                column=0,
                sticky="ew",
                pady=(
                    0,
                    self.spacing.compact
                    if row < 2
                    else 0,
                ),
            )

            self.priority_labels.append(
                {
                    "widget": label,
                    "caption": card["caption"],
                }
            )

        self.assistant_caption = ttk.Label(
            self,
            text="🤖 KOMENTARZ ASYSTENTA",
            font=self.fonts.small_bold,
            anchor="w",
        )
        self.assistant_caption.grid(
            row=8,
            column=0,
            sticky="ew",
            pady=(
                self.spacing.panel,
                self.spacing.compact,
            ),
        )

        self.assistant_label = tk.Label(
            self,
            font=self.fonts.body,
            anchor="w",
            justify="left",
            padx=self.spacing.panel,
            pady=self.spacing.card_y - 1,
            borderwidth=0,
            foreground=self.cards.assistant_fg,
            background=self.cards.assistant_bg,
        )
        self.assistant_label.grid(
            row=9,
            column=0,
            sticky="ew",
        )

        self.bind(
            "<Configure>",
            self._update_wraplength,
        )

        self.refresh()

    def on_theme_changed(
        self,
        mode: str,
    ) -> None:
        """Zmienia wygląd panelu bez ponownego pobierania danych."""

        self._set_dashboard_theme(mode)

        self.configure(
            padding=(
                self.spacing.page + self.spacing.tiny,
                self.spacing.section,
            ),
        )

        self.title_label.configure(
            font=self.fonts.decision_title,
        )
        self.score_label.configure(
            font=self.fonts.decision_title,
        )
        self.score_status_label.configure(
            font=self.fonts.small_bold,
        )
        self.focus_caption_label.configure(
            font=self.fonts.small_bold,
        )
        self.focus_ticker_label.configure(
            font=self.fonts.section_title,
        )
        self.summary_caption.configure(
            font=self.fonts.small_bold,
        )
        self.priorities_caption.configure(
            font=self.fonts.small_bold,
        )
        self.assistant_caption.configure(
            font=self.fonts.small_bold,
        )

        level_styles = {
            RecommendationLevel.BUY: (
                self.status_colors.ok_fg,
                self.status_colors.ok_bg,
            ),
            RecommendationLevel.WAIT: (
                self.status_colors.attention_fg,
                self.status_colors.attention_bg,
            ),
            RecommendationLevel.STOP: (
                self.status_colors.critical_fg,
                self.status_colors.critical_bg,
            ),
        }

        summary_foreground, summary_background = (
            level_styles.get(
                self._recommendation_level,
                (
                    self.status_colors.info_fg,
                    self.status_colors.info_bg,
                ),
            )
        )

        self.summary_label.configure(
            font=self.fonts.section_title,
            padx=self.spacing.panel,
            pady=self.spacing.card_y - 1,
            foreground=summary_foreground,
            background=summary_background,
        )
        self.assistant_label.configure(
            font=self.fonts.body,
            padx=self.spacing.panel,
            pady=self.spacing.card_y - 1,
            foreground=self.cards.assistant_fg,
            background=self.cards.assistant_bg,
        )

        card_styles = (
            (
                self.cards.critical_fg,
                self.cards.critical_bg,
            ),
            (
                self.cards.important_fg,
                self.cards.important_bg,
            ),
            (
                self.cards.action_fg,
                self.cards.action_bg,
            ),
        )

        for priority, (
            foreground,
            background,
        ) in zip(
            self.priority_labels,
            card_styles,
            strict=True,
        ):
            priority["widget"].configure(
                font=self.fonts.body_bold,
                padx=self.spacing.panel,
                pady=self.spacing.compact + 1,
                foreground=foreground,
                background=background,
            )

        self.score_canvas.configure(
            background=self.palette.background,
        )

        try:
            score = int(
                self.score_label.cget("text").split("/")[0]
            )
        except (TypeError, ValueError, IndexError):
            return

        self._draw_score_bar(score)

    def _update_wraplength(self, event):
        """Dopasowuje tekst i pasek do szerokości panelu."""

        text_width = max(event.width - 48, 220)

        self.summary_label.configure(
            wraplength=text_width,
        )

        self.assistant_label.configure(
            wraplength=text_width - 20,
        )

        for priority in self.priority_labels:
            priority["widget"].configure(
                wraplength=text_width - 20,
            )

        try:
            score = int(
                self.score_label.cget("text").split("/")[0]
            )
            self._draw_score_bar(score)
        except (TypeError, ValueError, IndexError):
            pass

    def _draw_score_bar(self, score: int):
        """Rysuje kolorowy pasek oceny portfela."""

        self.score_canvas.delete("all")

        width = max(
            self.score_canvas.winfo_width(),
            300,
        )
        height = 18

        if score <= 30:
            color = self.status_colors.critical_fg
        elif score <= 70:
            color = self.status_colors.attention_fg
        else:
            color = self.status_colors.ok_fg

        self.score_canvas.create_rectangle(
            0,
            0,
            width,
            height,
            fill=self.cards.score_track_bg,
            outline="",
        )

        filled_width = (
            width * max(0, min(score, 100)) / 100
        )

        self.score_canvas.create_rectangle(
            0,
            0,
            filled_width,
            height,
            fill=color,
            outline="",
        )

    def _find_warning(
        self,
        warnings: list[str],
        phrase: str,
    ) -> str | None:
        """Zwraca pierwsze ostrzeżenie zawierające frazę."""

        phrase = phrase.lower()

        for warning in warnings:
            if phrase in warning.lower():
                return warning.rstrip(".")

        return None

    def _shorten_summary(self, summary: str) -> str:
        """Skraca najczęstsze komunikaty panelu."""

        risk_match = re.search(
            r"ryzyko portfela.*?\((\d+)/100\)",
            summary,
            flags=re.IGNORECASE,
        )

        if risk_match:
            return (
                f"Ryzyko portfela: "
                f"{risk_match.group(1)}/100"
            )

        return summary

    def _get_score_status(self, score: int) -> str:
        """Zwraca opis słowny wyniku 0–100."""

        if score <= 30:
            return "SYTUACJA KRYTYCZNA"
        if score <= 49:
            return "WYSOKIE RYZYKO"
        if score <= 70:
            return "OSTROŻNIE"
        if score <= 85:
            return "DOBRE WARUNKI"

        return "BARDZO DOBRE WARUNKI"

    def _build_priorities(self, recommendation) -> list[str]:
        """Buduje trzy krótkie zadania na dziś."""

        warnings = recommendation.warnings

        report_warning = (
            self._find_warning(warnings, "raport")
            or self._find_warning(warnings, "wyniki")
        )

        blocked_warning = self._find_warning(
            warnings,
            "nie zwiększaj",
        )

        orders_warning = self._find_warning(
            warnings,
            "zleceń",
        )

        risk_warning = self._find_warning(
            warnings,
            "ryzyko",
        )

        if report_warning:
            priority_1 = report_warning
        else:
            priority_1 = (
                recommendation.next_action.rstrip(".")
            )

        if blocked_warning:
            priority_2 = blocked_warning
        elif risk_warning:
            priority_2 = (
                "Sprawdź koncentrację największych pozycji"
            )
        else:
            priority_2 = (
                "Nie zwiększaj ekspozycji bez nowego sygnału"
            )

        if orders_warning:
            priority_3 = "Zweryfikuj aktywne zlecenia"
        elif recommendation.reasons:
            priority_3 = (
                recommendation.reasons[0].rstrip(".")
            )
        else:
            priority_3 = (
                "Monitoruj portfel i oczekuj na nowe sygnały"
            )

        return [
            priority_1,
            priority_2,
            priority_3,
        ]

    def _build_assistant_comment(
        self,
        recommendation,
    ) -> str:
        """Buduje komentarz z konkretnym działaniem portfelowym."""

        warnings = recommendation.warnings

        report_warning = (
            self._find_warning(warnings, "raport")
            or self._find_warning(warnings, "wyniki")
        )

        risk_warning = self._find_warning(
            warnings,
            "ryzyko",
        )

        sentences = []

        if recommendation.level == RecommendationLevel.STOP:
            sentences.append(
                "Dzisiaj nie rekomenduję nowych zakupów."
            )
        elif recommendation.level == RecommendationLevel.WAIT:
            sentences.append(
                "Dzisiaj warto zachować ostrożność "
                "i poczekać na lepszy moment."
            )
        else:
            sentences.append(
                "Warunki pozwalają rozważyć selektywne zakupy."
            )

        if recommendation.focus_action:
            sentences.append(
                f"{recommendation.focus_action.rstrip('.')}."
            )
        elif recommendation.next_action:
            sentences.append(
                f"{recommendation.next_action.rstrip('.')}."
            )

        if recommendation.portfolio_score > 0:
            sentences.append(
                "Ocena całego portfela: "
                f"{recommendation.portfolio_score}/100."
            )
        elif report_warning:
            sentences.append(
                f"Najbliższy ważny sygnał: {report_warning}."
            )
        elif risk_warning:
            sentences.append(
                f"{risk_warning}."
            )

        return " ".join(sentences[:3])

    def refresh(
        self,
        data: DashboardData | None = None,
    ) -> None:
        """
        Odświeża panel decyzji.

        Jeśli przekazano DashboardData, panel korzysta ze wspólnego
        modelu Dashboardu. Bez argumentu zachowuje dotychczasowy
        sposób pobierania rekomendacji.
        """

        if data is None:
            recommendation = central_decision_engine.build()
        else:
            recommendation = data.recommendation

        if recommendation is None:
            self._recommendation_level = None

            self.title_label.configure(
                text="ℹ Brak rekomendacji",
                foreground=self.status_colors.info_fg,
            )
            self.score_label.configure(
                text="--",
                foreground=self.status_colors.info_fg,
            )
            self.score_status_label.configure(
                text="Brak danych",
                foreground=self.status_colors.info_fg,
            )
            self.summary_caption.configure(
                text="ℹ INFORMACJA",
            )
            self.summary_label.configure(
                text="Nie udało się zbudować rekomendacji dnia.",
                foreground=self.status_colors.info_fg,
                background=self.status_colors.info_bg,
            )
            return

        self._recommendation_level = recommendation.level

        level_styles = {
            RecommendationLevel.BUY: {
                "icon": "✓",
                "color": self.status_colors.ok_fg,
                "background": self.status_colors.ok_bg,
            },
            RecommendationLevel.WAIT: {
                "icon": "⚠",
                "color": self.status_colors.attention_fg,
                "background": self.status_colors.attention_bg,
            },
            RecommendationLevel.STOP: {
                "icon": "⛔",
                "color": self.status_colors.critical_fg,
                "background": self.status_colors.critical_bg,
            },
        }

        style = level_styles.get(
            recommendation.level,
            {
                "icon": "ℹ",
                "color": self.status_colors.info_fg,
                "background": self.status_colors.info_bg,
            },
        )

        self.title_label.configure(
            text=(
                f"{style['icon']} "
                f"{recommendation.level} — "
                f"{recommendation.title}"
            ),
            foreground=style["color"],
        )

        self.score_label.configure(
            text=f"{recommendation.score}/100",
            foreground=style["color"],
        )

        self.score_status_label.configure(
            text=self._get_score_status(
                recommendation.score,
            ),
            foreground=style["color"],
        )

        focus_ticker = (
            recommendation.focus_ticker.strip()
            or "BRAK"
        )

        self.focus_ticker_label.configure(
            text=focus_ticker,
            foreground=style["color"],
        )

        focus_reason = (
            recommendation.focus_reason.strip()
            or recommendation.summary
        )

        if recommendation.focus_ticker:
            self.summary_caption.configure(
                text="🎯 DLACZEGO TO PRIORYTET",
            )
        else:
            self.summary_caption.configure(
                text="🔴 GŁÓWNY PROBLEM",
            )

        self.summary_label.configure(
            text=self._shorten_summary(
                focus_reason,
            ),
            foreground=style["color"],
            background=style["background"],
        )

        priorities = self._build_priorities(
            recommendation,
        )

        for index, priority in enumerate(
            self.priority_labels
        ):
            priority["widget"].configure(
                text=(
                    f"{priority['caption']}\n"
                    f"{priorities[index]}"
                )
            )

        self.assistant_label.configure(
            text=self._build_assistant_comment(
                recommendation,
            ),
        )

        self.after(
            20,
            lambda: self._draw_score_bar(
                recommendation.score,
            ),
        )
