import unittest

from app.backend.decision_confidence import calculate_decision_confidence


class DecisionConfidenceRC180VTests(unittest.TestCase):
    def test_high_quality_decision_can_be_very_high(self):
        result = calculate_decision_confidence(
            coverage_pct=100,
            confidence_pct=92,
            data_quality_status="HIGH",
            decision_ready=True,
            conviction_agreement_pct=90,
            valuation_confidence_pct=90,
            valuation_available=True,
        )
        self.assertGreaterEqual(result["decision_confidence_score"], 85)
        self.assertEqual(result["decision_confidence_level"], "VERY_HIGH")

    def test_insufficient_data_caps_confidence(self):
        result = calculate_decision_confidence(
            coverage_pct=40,
            confidence_pct=35,
            data_quality_status="INSUFFICIENT",
            decision_ready=False,
            conviction_agreement_pct=95,
            valuation_confidence_pct=95,
            valuation_available=True,
        )
        self.assertLessEqual(result["decision_confidence_score"], 35)
        self.assertIn(
            "niewystarczająca jakość danych",
            result["decision_confidence_limiting_factors"],
        )

    def test_low_data_quality_caps_at_50(self):
        result = calculate_decision_confidence(
            coverage_pct=70,
            confidence_pct=50,
            data_quality_status="LOW",
            decision_ready=False,
            conviction_agreement_pct=90,
            valuation_confidence_pct=90,
            valuation_available=True,
        )
        self.assertLessEqual(result["decision_confidence_score"], 50)

    def test_medium_quality_caps_at_78(self):
        result = calculate_decision_confidence(
            coverage_pct=85,
            confidence_pct=68,
            data_quality_status="MEDIUM",
            decision_ready=True,
            conviction_agreement_pct=90,
            valuation_confidence_pct=90,
            valuation_available=True,
        )
        self.assertLessEqual(result["decision_confidence_score"], 78)

    def test_missing_valuation_does_not_make_confidence_zero(self):
        result = calculate_decision_confidence(
            coverage_pct=100,
            confidence_pct=90,
            data_quality_status="HIGH",
            decision_ready=True,
            conviction_agreement_pct=90,
            valuation_confidence_pct=None,
            valuation_available=False,
        )
        self.assertGreater(result["decision_confidence_score"], 50)
        self.assertIn(
            "brak pełnego kontekstu Fair Value",
            result["decision_confidence_limiting_factors"],
        )

    def test_hard_financial_risk_does_not_artificially_reduce_evidence_quality(self):
        a = calculate_decision_confidence(
            coverage_pct=100,
            confidence_pct=90,
            data_quality_status="HIGH",
            decision_ready=True,
            conviction_agreement_pct=90,
            valuation_confidence_pct=90,
            valuation_available=True,
            hard_financial_risk=False,
        )
        b = calculate_decision_confidence(
            coverage_pct=100,
            confidence_pct=90,
            data_quality_status="HIGH",
            decision_ready=True,
            conviction_agreement_pct=90,
            valuation_confidence_pct=90,
            valuation_available=True,
            hard_financial_risk=True,
        )
        self.assertEqual(a["decision_confidence_score"], b["decision_confidence_score"])


if __name__ == "__main__":
    unittest.main()
