from pathlib import Path
import unittest

class CapitalPlanDecisionQualificationRC1180eTests(unittest.TestCase):
    def setUp(self):
        self.js = Path("app/frontend/capital_plan.js").read_text(encoding="utf-8")
        self.html = Path("app/frontend/index.html").read_text(encoding="utf-8")

    def test_ui_exposes_qualification_column(self):
        self.assertIn(">Decyzja</th>", self.html)
        self.assertIn(">Pewność</th>", self.html)
        self.assertIn(">Kwalifikacja</th>", self.html)
        self.assertNotIn(">Portfel</th>", self.html)

    def test_qualification_uses_existing_decision_and_capacity(self):
        self.assertIn("function cpDecisionQualification(", self.js)
        self.assertIn("decision?.recommendation", self.js)
        self.assertIn("decision?.confidence", self.js)
        self.assertIn("position?.max_add_capacity_pln", self.js)
        self.assertIn("decision?.decision_ready", self.js)
        self.assertIn("decision?.hard_financial_risk", self.js)
        self.assertIn("decision?.evidence_quality", self.js)

    def test_buy_requires_confidence_threshold(self):
        self.assertIn('recommendation === "BUY"', self.js)
        self.assertIn("confidence >= 70", self.js)
        self.assertIn('label:"ROZWAŻ ZWIĘKSZENIE"', self.js)

    def test_hold_watch_wait_are_not_promoted(self):
        self.assertIn('["HOLD","WATCH","WAIT"].includes(recommendation)', self.js)
        self.assertIn('label:"OBSERWUJ"', self.js)

    def test_sell_reduce_avoid_or_hard_risk_block_add(self):
        self.assertIn('["SELL","REDUCE","AVOID"].includes(recommendation)', self.js)
        self.assertIn("hardRisk", self.js)
        self.assertIn('label:"NIE ZWIĘKSZAJ"', self.js)

    def test_missing_decision_does_not_guess(self):
        self.assertIn('label:"BRAK KWALIFIKACJI"', self.js)

    def test_qualification_does_not_recalculate_amount(self):
        self.assertNotIn("planned_amount_pln =", self.js)
        self.assertNotIn("max_add_capacity_pln =", self.js)

if __name__ == "__main__":
    unittest.main()
