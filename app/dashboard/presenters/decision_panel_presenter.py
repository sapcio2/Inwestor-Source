"""
Decision Panel Presenter
========================

Warstwa prezentacji głównego panelu decyzyjnego Dashboardu.

RC1.30.0b.1:
- oddziela przygotowanie treści od kontrolek Tkintera,
- pozostaje niezależna od motywu i kolorów,
- przygotowuje kompletny model tekstowy panelu,
- zachowuje dotychczasowy wygląd i komunikaty.

RC1.30.0b.2b:
- udostępnia pola Explainability Engine dla UI,
- przekazuje podsumowanie AI, poziom pewności i poziom ryzyka,
- zachowuje zgodność z dotychczasowym API prezentera.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.core.services.recommendation_level import RecommendationLevel
from app.intelligence.central_decision_engine import DailyRecommendation


@dataclass(frozen=True, slots=True)
class DecisionPanelView:
    """Gotowe wartości tekstowe przeznaczone do wyświetlenia."""

    level: str
    style_key: str
    title_text: str
    score_text: str
    score_status: str
    focus_ticker: str
    summary_caption: str
    summary_text: str
    priorities: tuple[str, str, str]
    assistant_comment: str
    assistant_summary: str
    confidence_label: str
    risk_label: str


class DecisionPanelPresenter:
    """Buduje model widoku bez zależności od Tkintera."""

    _LEVEL_ICONS = {
        RecommendationLevel.BUY: "✓",
        RecommendationLevel.WAIT: "⚠",
        RecommendationLevel.STOP: "⛔",
    }

    def present(
        self,
        recommendation: DailyRecommendation,
    ) -> DecisionPanelView:
        """Przekształca rekomendację w kompletny model panelu."""

        level = recommendation.level
        icon = self._LEVEL_ICONS.get(level, "ℹ")
        style_key = self._style_key(level)

        focus_ticker = recommendation.focus_ticker.strip() or "BRAK"
        focus_reason = (
            recommendation.focus_reason.strip()
            or recommendation.summary
        )

        summary_caption = (
            "🎯 DLACZEGO TO PRIORYTET"
            if recommendation.focus_ticker
            else "🔴 GŁÓWNY PROBLEM"
        )

        assistant_summary = (
            recommendation.assistant_summary.strip()
            or self.build_assistant_comment(recommendation)
        )
        confidence_label = (
            recommendation.confidence_label.strip()
            or "Brak oceny"
        )
        risk_label = (
            recommendation.risk_label.strip()
            or "Brak oceny"
        )

        return DecisionPanelView(
            level=level,
            style_key=style_key,
            title_text=(
                f"{icon} {level} — {recommendation.title}"
            ),
            score_text=f"{recommendation.score}/100",
            score_status=self.get_score_status(
                recommendation.score
            ),
            focus_ticker=focus_ticker,
            summary_caption=summary_caption,
            summary_text=self.shorten_summary(focus_reason),
            priorities=tuple(self.build_priorities(recommendation)),
            assistant_comment=self.build_assistant_comment(
                recommendation
            ),
            assistant_summary=assistant_summary,
            confidence_label=confidence_label,
            risk_label=risk_label,
        )

    @staticmethod
    def _style_key(level: str) -> str:
        """Zwraca semantyczny klucz stylu dla poziomu rekomendacji."""

        if level == RecommendationLevel.BUY:
            return "ok"
        if level == RecommendationLevel.WAIT:
            return "attention"
        if level == RecommendationLevel.STOP:
            return "critical"
        return "info"

    @staticmethod
    def find_warning(
        warnings: list[str],
        phrase: str,
    ) -> str | None:
        """Zwraca pierwsze ostrzeżenie zawierające frazę."""

        normalized_phrase = phrase.lower()

        for warning in warnings:
            if normalized_phrase in warning.lower():
                return warning.rstrip(".")

        return None

    @staticmethod
    def shorten_summary(summary: str) -> str:
        """Skraca najczęstsze komunikaty panelu."""

        risk_match = re.search(
            r"ryzyko portfela.*?\((\d+)/100\)",
            summary,
            flags=re.IGNORECASE,
        )

        if risk_match:
            return f"Ryzyko portfela: {risk_match.group(1)}/100"

        return summary

    @staticmethod
    def get_score_status(score: int) -> str:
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

    def build_priorities(
        self,
        recommendation: DailyRecommendation,
    ) -> list[str]:
        """Buduje trzy krótkie zadania na dziś."""

        warnings = recommendation.warnings

        report_warning = (
            self.find_warning(warnings, "raport")
            or self.find_warning(warnings, "wyniki")
        )
        blocked_warning = self.find_warning(
            warnings,
            "nie zwiększaj",
        )
        orders_warning = self.find_warning(
            warnings,
            "zleceń",
        )
        risk_warning = self.find_warning(
            warnings,
            "ryzyko",
        )

        if report_warning:
            priority_1 = report_warning
        else:
            priority_1 = recommendation.next_action.rstrip(".")

        if blocked_warning:
            priority_2 = blocked_warning
        elif risk_warning:
            priority_2 = "Sprawdź koncentrację największych pozycji"
        else:
            priority_2 = "Nie zwiększaj ekspozycji bez nowego sygnału"

        if orders_warning:
            priority_3 = "Zweryfikuj aktywne zlecenia"
        elif recommendation.reasons:
            priority_3 = recommendation.reasons[0].rstrip(".")
        else:
            priority_3 = "Monitoruj portfel i oczekuj na nowe sygnały"

        return [priority_1, priority_2, priority_3]

    def build_assistant_comment(
        self,
        recommendation: DailyRecommendation,
    ) -> str:
        """Buduje dotychczasowy komentarz działania portfelowego."""

        warnings = recommendation.warnings
        report_warning = (
            self.find_warning(warnings, "raport")
            or self.find_warning(warnings, "wyniki")
        )
        risk_warning = self.find_warning(warnings, "ryzyko")

        sentences: list[str] = []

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
            sentences.append(f"{risk_warning}.")

        return " ".join(sentences[:3])


decision_panel_presenter = DecisionPanelPresenter()
