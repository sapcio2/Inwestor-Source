from __future__ import annotations

import unittest
from types import SimpleNamespace

from app.core.services.portfolio_priority import PortfolioPriority
from app.core.services.recommendation_level import RecommendationLevel
from app.intelligence.central_decision_engine import CentralDecisionEngine


class CentralDecisionExplainabilityTests(unittest.TestCase):
    def setUp(self):
        self.engine = CentralDecisionEngine()
        self.engine.rules = []

    def test_build_adds_explainability_fields_for_buy_priority(self):
        best_buy = SimpleNamespace(
            ticker="ABC",
            buy_strength=82,
            confidence=91,
        )
        ranking = SimpleNamespace(
            portfolio_score=78,
            highest_risk=None,
            weakest_stock=None,
            best_buy=best_buy,
        )

        result = self.engine.build(
            positions=[object()],
            ranking=ranking,
        )

        self.assertEqual(result.priority_type, PortfolioPriority.BUY)
        self.assertEqual(result.confidence_label, "Bardzo wysoka")
        self.assertEqual(result.risk_label, "Umiarkowane")
        self.assertIn("ABC", result.assistant_summary)
        self.assertIn("pewność analizy", result.assistant_summary.lower())
        self.assertIn(result.next_action, result.assistant_summary)

    def test_confidence_label_uses_stable_ranges(self):
        cases = (
            (100, "Bardzo wysoka"),
            (90, "Bardzo wysoka"),
            (89, "Wysoka"),
            (75, "Wysoka"),
            (74, "Średnia"),
            (55, "Średnia"),
            (54, "Niska"),
            (35, "Niska"),
            (34, "Bardzo niska"),
            (-10, "Bardzo niska"),
        )

        for confidence, expected in cases:
            with self.subTest(confidence=confidence):
                self.assertEqual(
                    self.engine._build_confidence_label(confidence),
                    expected,
                )

    def test_risk_label_prioritizes_risk_and_stop_signals(self):
        self.assertEqual(
            self.engine._build_risk_label(
                level=RecommendationLevel.WAIT,
                priority_type=PortfolioPriority.RISK,
                warnings=[],
            ),
            "Wysokie",
        )
        self.assertEqual(
            self.engine._build_risk_label(
                level=RecommendationLevel.STOP,
                priority_type=PortfolioPriority.GENERAL,
                warnings=[],
            ),
            "Wysokie",
        )
        self.assertEqual(
            self.engine._build_risk_label(
                level=RecommendationLevel.WAIT,
                priority_type=PortfolioPriority.REDUCE,
                warnings=[],
            ),
            "Podwyższone",
        )

    def test_assistant_summary_works_without_focus_ticker(self):
        summary = self.engine._build_assistant_summary(
            level=RecommendationLevel.WAIT,
            focus_ticker="",
            focus_reason="",
            next_action="Zachowaj gotówkę.",
            confidence_label="Bardzo niska",
            risk_label="Umiarkowane",
        )

        self.assertIn("cierpliwości", summary)
        self.assertIn("Zachowaj gotówkę.", summary)
        self.assertIn("bardzo niska", summary)


if __name__ == "__main__":
    unittest.main()
