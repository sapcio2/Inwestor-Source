from pathlib import Path
import unittest


class ValuationAwareDecisionCenterFix1ContractTests(unittest.TestCase):
    def test_service_adds_valuation_context_to_final_return(self):
        service_path = Path(__file__).resolve().parents[1] / "app/backend/composite_rating_service.py"
        text = service_path.read_text(encoding="utf-8")

        self.assertIn(
            '"current_price": decision_valuation.get("market_price")',
            text,
        )
        self.assertIn(
            '"fair_value": decision_valuation.get("fair_value")',
            text,
        )
        self.assertIn(
            '"confidence_pct": decision_valuation.get("confidence_pct")',
            text,
        )
        self.assertIn(
            '"source": decision_valuation.get("source")',
            text,
        )
        self.assertIn(
            '"created_at": decision_valuation.get("created_at")',
            text,
        )
        self.assertIn(
            'decision_valuation["price_at_valuation"] = valuation_price',
            text,
        )
        self.assertIn(
            '"valuation_context": valuation_context',
            text,
        )
        self.assertNotIn(
            '"current_price": valuation.get("market_price")',
            text,
        )

    def test_schema_exposes_fields(self):
        text = Path("app/backend/schemas.py").read_text(encoding="utf-8")
        self.assertIn("valuation_context: dict[str, object] | None = None", text)
        self.assertIn("valuation_potential_pct: float | None = None", text)
        self.assertIn('valuation_signal: str = "UNKNOWN"', text)

    def test_frontend_has_valuation_card(self):
        text = Path("app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
        self.assertIn("decision-details__valuation", text)
        self.assertIn("Fair Value", text)
        self.assertIn("Potencjał", text)
        self.assertIn("Confidence FV", text)

    def test_no_trading_change(self):
        text = Path("app/backend/composite_decision_details.py").read_text(encoding="utf-8")
        self.assertIn('"automatic_trading": False', text)


if __name__ == "__main__":
    unittest.main()
