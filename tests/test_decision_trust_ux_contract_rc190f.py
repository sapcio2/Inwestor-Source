from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DecisionTrustUXContractRC190FTests(unittest.TestCase):
    def test_trust_guard_uses_decision_specific_language(self):
        text = (ROOT / "app/backend/decision_trust_guard.py").read_text()
        self.assertIn('label = "DECYZJA AKTUALNA"', text)
        self.assertIn('label = "AKTUALNA Z OSTROŻNOŚCIĄ"', text)
        self.assertIn('label = "ODŚWIEŻ DANE PRZED OCENĄ"', text)
        self.assertNotIn('label = "DANE AKTUALNE"', text)

    def test_frontend_does_not_confuse_trust_with_trade_action(self):
        text = (ROOT / "app/frontend/composite_decision_details.js").read_text()
        self.assertIn("function decisionTrustReadinessLabel", text)
        self.assertIn('return "DECYZJA AKTUALNA";', text)
        self.assertIn('return "AKTUALNA Z OSTROŻNOŚCIĄ";', text)
        self.assertIn('return "ODŚWIEŻ DANE PRZED OCENĄ";', text)
        self.assertNotIn("MOŻNA UŻYĆ DO DZIAŁANIA", text)

    def test_refresh_feedback_describes_data_trust_not_transaction_readiness(self):
        text = (ROOT / "app/frontend/app.js").read_text()
        self.assertIn('"decyzja oparta na aktualnych danych"', text)
        self.assertIn('"decyzja nadal wymaga weryfikacji świeżości"', text)
        self.assertNotIn('"decyzja gotowa do działania"', text)


if __name__ == "__main__":
    unittest.main()
