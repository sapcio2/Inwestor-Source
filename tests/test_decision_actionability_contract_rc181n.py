import unittest
from pathlib import Path


class DecisionActionabilityContractRC181nTests(unittest.TestCase):
    def test_backend_and_schema_expose_actionability_contract(self):
        backend = Path("app/backend/composite_decision_details.py").read_text()
        schema = Path("app/backend/schemas.py").read_text()
        for token in (
            "decision_actionability_status",
            "decision_next_action",
            "decision_watch_for",
            "decision_upgrade_triggers",
            "decision_downgrade_triggers",
        ):
            self.assertIn(token, backend)
            self.assertIn(token, schema)

    def test_frontend_renders_next_action_and_triggers(self):
        js = Path("app/frontend/composite_decision_details.js").read_text()
        self.assertIn("Co teraz zrobić?", js)
        self.assertIn("Na co czekać / co obserwować", js)
        self.assertIn("Co poprawi decyzję", js)
        self.assertIn("Co pogorszy decyzję", js)
        self.assertIn("decision_next_action", js)
