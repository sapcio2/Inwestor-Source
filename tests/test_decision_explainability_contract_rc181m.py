import unittest
from pathlib import Path


class DecisionExplainabilityContractRC181mTests(unittest.TestCase):
    def test_backend_and_schema_expose_explanation_contract(self):
        backend = Path("app/backend/composite_decision_details.py").read_text()
        schema = Path("app/backend/schemas.py").read_text()
        for token in ("decision_explanation_headline", "decision_explanation_pros", "decision_explanation_risks", "decision_explanation_fair_value", "decision_explanation_confidence"):
            self.assertIn(token, backend)
            self.assertIn(token, schema)

    def test_frontend_renders_why_decision_section(self):
        js = Path("app/frontend/composite_decision_details.js").read_text()
        self.assertIn("Dlaczego ta decyzja?", js)
        self.assertIn("Argumenty ZA", js)
        self.assertIn("Ryzyka / przeciw", js)
        self.assertIn("decision_explanation_fair_value", js)
