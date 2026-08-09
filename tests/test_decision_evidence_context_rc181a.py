import unittest

from app.backend.decision_evidence import (
    build_decision_evidence_context,
)


class DecisionEvidenceContextTests(unittest.TestCase):
    def test_builds_transparent_evidence_without_recommendation_override(self):
        result = build_decision_evidence_context(
            market="gpw",
            ticker="gpp",
            composite={
                "rating": "HOLD",
                "score": 72,
                "confidence_pct": 81,
            },
            valuation={
                "score": 78,
                "confidence_pct": 75,
                "reason": "Cena poniżej Fair Value.",
            },
            financial_health={
                "score": 69,
                "confidence_pct": 88,
            },
            growth={
                "score": 58,
                "confidence_pct": 72,
            },
            quality={
                "score": 35,
                "confidence_pct": 70,
            },
            market_context={
                "market_phase": "BULLISH",
                "breadth": {"state": "BROAD_STRENGTH"},
            },
            portfolio_context={
                "portfolio_constraint": "OVERWEIGHT",
                "portfolio_constraint_reason": "Pozycja przekracza limit.",
            },
        )

        self.assertEqual(result.market, "GPW")
        self.assertEqual(result.ticker, "GPP")
        self.assertEqual(result.rating, "HOLD")
        self.assertEqual(result.score, 72.0)
        self.assertEqual(result.portfolio_constraint, "OVERWEIGHT")
        self.assertEqual(result.market_state, "BULLISH")
        self.assertEqual(result.market_breadth_state, "BROAD_STRENGTH")

        self.assertEqual(
            [item.code for item in result.positive_evidence],
            ["VALUATION", "FINANCIAL_HEALTH"],
        )
        self.assertEqual(
            [item.code for item in result.negative_evidence],
            ["QUALITY"],
        )
        self.assertEqual(
            [item.code for item in result.neutral_evidence],
            ["GROWTH"],
        )

    def test_missing_data_is_explicit_not_fabricated(self):
        result = build_decision_evidence_context(
            market="GPW",
            ticker="PZU",
        )

        self.assertEqual(result.rating, "INCOMPLETE")
        self.assertIsNone(result.score)
        self.assertEqual(result.evidence_quality, "INSUFFICIENT")
        self.assertEqual(
            {item.code for item in result.missing_evidence},
            {"VALUATION", "FINANCIAL_HEALTH", "GROWTH", "QUALITY"},
        )
        self.assertTrue(
            all(item.value is None for item in result.missing_evidence)
        )

    def test_component_thresholds_are_stable(self):
        result = build_decision_evidence_context(
            market="GPW",
            ticker="TEST",
            valuation={"score": 65},
            financial_health={"score": 40},
            growth={"score": 64.9},
            quality={"score": 40.1},
        )

        self.assertEqual(
            [item.code for item in result.positive_evidence],
            ["VALUATION"],
        )
        self.assertEqual(
            [item.code for item in result.negative_evidence],
            ["FINANCIAL_HEALTH"],
        )
        self.assertEqual(
            [item.code for item in result.neutral_evidence],
            ["GROWTH", "QUALITY"],
        )

    def test_to_dict_is_serializable_shape(self):
        result = build_decision_evidence_context(
            market="GPW",
            ticker="DNP",
            composite={"rating": "BUY", "score": 80},
            valuation={"score": 80, "confidence_pct": 90},
        )
        payload = result.to_dict()

        self.assertEqual(payload["market"], "GPW")
        self.assertEqual(payload["ticker"], "DNP")
        self.assertIsInstance(payload["positive_evidence"], tuple)
        self.assertEqual(
            payload["positive_evidence"][0]["code"],
            "VALUATION",
        )


if __name__ == "__main__":
    unittest.main()
