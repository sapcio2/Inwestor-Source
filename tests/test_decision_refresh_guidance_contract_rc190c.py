import unittest
from pathlib import Path

from app.backend.schemas import CompositeDecisionDetailsResponse


class DecisionRefreshGuidanceContractRC190CTests(unittest.TestCase):
    def test_schema_exposes_refresh_guidance(self):
        fields = CompositeDecisionDetailsResponse.model_fields
        for name in (
            "decision_refresh_status",
            "decision_refresh_label",
            "decision_refresh_summary",
            "decision_refresh_actions",
            "decision_refresh_recheck_after_updates",
        ):
            self.assertIn(name, fields)

    def test_details_builder_wires_refresh_guidance(self):
        text = Path("app/backend/composite_decision_details.py").read_text()
        self.assertIn("build_decision_refresh_guidance", text)
        self.assertIn('"decision_refresh_actions"', text)

    def test_frontend_renders_concrete_guidance(self):
        text = Path("app/frontend/composite_decision_details.js").read_text()
        self.assertIn("decision-refresh-guidance", text)
        self.assertIn("decision_refresh_actions", text)
        self.assertIn("Po odświeżeniu uruchom ponowną ocenę decyzji", text)


if __name__ == "__main__":
    unittest.main()
