from __future__ import annotations

import unittest
from dataclasses import replace

from app.dashboard.presenters.decision_panel_presenter import (
    DecisionPanelPresenter,
)
from app.intelligence.central_decision_engine import DailyRecommendation


class DecisionPanelExplainabilityViewTests(unittest.TestCase):
    """Testy pól explainability przekazywanych do UI."""

    def setUp(self):
        self.presenter = DecisionPanelPresenter()
        self.recommendation = DailyRecommendation(
            level="KUP",
            title="Selektywne zakupy",
            summary="Warunki pozostają korzystne.",
            score=82,
            reasons=["Portfel ma dobrą jakość."],
            warnings=[],
            next_action="Przeanalizuj najlepszy sygnał",
            focus_ticker="OPM",
            focus_reason="Najlepsza relacja potencjału do ryzyka.",
            focus_action="Rozważ zakup pierwszej transzy",
            portfolio_score=78,
            assistant_summary=(
                "Największą uwagę poświęć dziś spółce OPM."
            ),
            confidence_label="Wysoka",
            risk_label="Umiarkowane",
        )

    def test_present_exposes_explainability_fields(self):
        view = self.presenter.present(self.recommendation)

        self.assertEqual(
            view.assistant_summary,
            "Największą uwagę poświęć dziś spółce OPM.",
        )
        self.assertEqual(view.confidence_label, "Wysoka")
        self.assertEqual(view.risk_label, "Umiarkowane")

    def test_empty_assistant_summary_uses_existing_comment(self):
        recommendation = replace(
            self.recommendation,
            assistant_summary="",
        )

        view = self.presenter.present(recommendation)

        self.assertEqual(
            view.assistant_summary,
            view.assistant_comment,
        )

    def test_empty_labels_use_safe_fallback(self):
        recommendation = replace(
            self.recommendation,
            confidence_label="",
            risk_label="",
        )

        view = self.presenter.present(recommendation)

        self.assertEqual(view.confidence_label, "Brak oceny")
        self.assertEqual(view.risk_label, "Brak oceny")


if __name__ == "__main__":
    unittest.main()
