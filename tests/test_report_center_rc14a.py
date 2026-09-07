from __future__ import annotations

import unittest

from app.services.report_center import _financial_statement_assessment


class ReportCenterRC14aTests(unittest.TestCase):
    def statement(self, *, yoy=None, qoq=None, margins=None):
        yoy = yoy or {}
        qoq = qoq or {}
        fields = ("revenue", "ebitda", "ebit", "net_income", "eps", "free_cash_flow")
        return {
            "comparison": {
                "metrics": {
                    field: {
                        "yoy_pct": yoy.get(field),
                        "qoq_pct": qoq.get(field),
                    }
                    for field in fields
                },
                "margins": margins or {},
            }
        }

    def test_strong_report_scores_high_and_explains_strengths(self):
        result = _financial_statement_assessment(
            self.statement(
                yoy={
                    "revenue": 12,
                    "ebitda": 15,
                    "ebit": 11,
                    "net_income": 18,
                    "free_cash_flow": 20,
                },
                qoq={
                    "revenue": 5,
                    "ebitda": 4,
                    "ebit": 3,
                    "net_income": 2,
                    "free_cash_flow": 1,
                },
                margins={
                    "ebitda_pct": 20,
                    "ebit_pct": 15,
                    "net_income_pct": 10,
                },
            )
        )
        self.assertEqual(result["score"], 10.0)
        self.assertEqual(result["rating"], "BARDZO DOBRY")
        self.assertEqual(result["coverage_pct"], 100.0)
        self.assertTrue(result["strengths"])
        self.assertFalse(result["weaknesses"])

    def test_polish_wording_for_revenue_is_grammatically_correct(self):
        result = _financial_statement_assessment(
            self.statement(yoy={"revenue": 12})
        )
        self.assertIn("Przychody rosną dwucyfrowo r/r.", result["strengths"])
        self.assertNotIn("Przychody rośnie dwucyfrowo r/r.", result["strengths"])

    def test_weak_report_scores_low_and_explains_weaknesses(self):
        result = _financial_statement_assessment(
            self.statement(
                yoy={
                    "revenue": -20,
                    "ebitda": -25,
                    "ebit": -18,
                    "net_income": -30,
                    "free_cash_flow": -40,
                },
                qoq={
                    "revenue": -1,
                    "ebitda": -2,
                    "ebit": -3,
                    "net_income": -4,
                    "free_cash_flow": -5,
                },
                margins={
                    "ebitda_pct": -2,
                    "ebit_pct": -3,
                    "net_income_pct": -4,
                },
            )
        )
        self.assertEqual(result["score"], 0.0)
        self.assertEqual(result["rating"], "BARDZO SŁABY")
        self.assertTrue(result["weaknesses"])

    def test_missing_evidence_reduces_coverage_instead_of_scoring_zero(self):
        result = _financial_statement_assessment(
            self.statement(yoy={"revenue": 12})
        )
        self.assertEqual(result["score"], 10.0)
        self.assertEqual(result["max_score"], 2.0)
        self.assertEqual(result["coverage_pct"], 20.0)
        self.assertEqual(len(result["evidence"]), 1)

    def test_no_comparison_evidence_does_not_invent_score(self):
        result = _financial_statement_assessment(self.statement())
        self.assertIsNone(result["score"])
        self.assertEqual(result["rating"], "BRAK DANYCH")
        self.assertEqual(result["coverage_pct"], 0.0)
        self.assertEqual(result["strengths"], [])
        self.assertEqual(result["weaknesses"], [])

    def test_assessment_is_deterministic_and_not_predictive(self):
        result = _financial_statement_assessment(
            self.statement(
                yoy={"revenue": 5, "net_income": -7},
                margins={"net_income_pct": 4},
            )
        )
        self.assertEqual(result["method"], "ACTUAL_FINANCIALS")
        self.assertIn("rzeczywistych", result["disclaimer"])
        self.assertIn("nie jest prognozą", result["disclaimer"])
        self.assertNotIn("forecast", str(result).lower())
        self.assertNotIn("estimated", str(result).lower())


if __name__ == "__main__":
    unittest.main()
