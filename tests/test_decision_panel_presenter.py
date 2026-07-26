from __future__ import annotations

import unittest

from app.core.services.recommendation_level import RecommendationLevel
from app.dashboard.presenters.decision_panel_presenter import (
    DecisionPanelPresenter,
)
from app.intelligence.central_decision_engine import DailyRecommendation


class DecisionPanelPresenterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.presenter = DecisionPanelPresenter()

    @staticmethod
    def _recommendation(**overrides) -> DailyRecommendation:
        values = {
            "level": RecommendationLevel.BUY,
            "score": 82,
            "title": "Możliwe selektywne zakupy",
            "summary": "Warunki są korzystne.",
            "reasons": ["Dostępna gotówka."],
            "warnings": [],
            "next_action": "Obserwuj poziom wejścia.",
            "focus_ticker": "ABC",
            "focus_reason": "ABC ma najwyższą siłę zakupu.",
            "focus_action": "Rozważ pierwszą transzę.",
            "portfolio_score": 74,
        }
        values.update(overrides)
        return DailyRecommendation(**values)

    def test_present_builds_complete_buy_view(self) -> None:
        view = self.presenter.present(self._recommendation())

        self.assertEqual(view.style_key, "ok")
        self.assertEqual(
            view.title_text,
            "✓ BUY — Możliwe selektywne zakupy",
        )
        self.assertEqual(view.score_text, "82/100")
        self.assertEqual(view.score_status, "DOBRE WARUNKI")
        self.assertEqual(view.focus_ticker, "ABC")
        self.assertEqual(
            view.summary_caption,
            "🎯 DLACZEGO TO PRIORYTET",
        )
        self.assertEqual(
            view.summary_text,
            "ABC ma najwyższą siłę zakupu.",
        )

    def test_present_uses_problem_caption_without_focus(self) -> None:
        view = self.presenter.present(
            self._recommendation(
                level=RecommendationLevel.STOP,
                score=25,
                title="Wstrzymaj zakupy",
                focus_ticker="",
                focus_reason="",
                summary="Ryzyko portfela jest wysokie (28/100).",
            )
        )

        self.assertEqual(view.style_key, "critical")
        self.assertEqual(view.focus_ticker, "BRAK")
        self.assertEqual(view.summary_caption, "🔴 GŁÓWNY PROBLEM")
        self.assertEqual(view.summary_text, "Ryzyko portfela: 28/100")
        self.assertEqual(view.score_status, "SYTUACJA KRYTYCZNA")

    def test_priorities_preserve_existing_order(self) -> None:
        recommendation = self._recommendation(
            warnings=[
                "Raport ABC już jutro.",
                "Nie zwiększaj ekspozycji.",
                "Masz kilka aktywnych zleceń.",
            ]
        )

        self.assertEqual(
            self.presenter.build_priorities(recommendation),
            [
                "Raport ABC już jutro",
                "Nie zwiększaj ekspozycji",
                "Zweryfikuj aktywne zlecenia",
            ],
        )

    def test_assistant_comment_matches_previous_panel_logic(self) -> None:
        recommendation = self._recommendation()

        self.assertEqual(
            self.presenter.build_assistant_comment(recommendation),
            "Warunki pozwalają rozważyć selektywne zakupy. "
            "Rozważ pierwszą transzę. "
            "Ocena całego portfela: 74/100.",
        )

    def test_score_status_boundaries_are_stable(self) -> None:
        cases = {
            30: "SYTUACJA KRYTYCZNA",
            31: "WYSOKIE RYZYKO",
            49: "WYSOKIE RYZYKO",
            50: "OSTROŻNIE",
            70: "OSTROŻNIE",
            71: "DOBRE WARUNKI",
            85: "DOBRE WARUNKI",
            86: "BARDZO DOBRE WARUNKI",
        }

        for score, expected in cases.items():
            with self.subTest(score=score):
                self.assertEqual(
                    self.presenter.get_score_status(score),
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
