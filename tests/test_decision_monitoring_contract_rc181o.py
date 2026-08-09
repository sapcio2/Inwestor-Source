import unittest
from pathlib import Path

from app.backend.schemas import CompositeDecisionDetailsResponse


class DecisionMonitoringContractRC181oTests(unittest.TestCase):
    def test_schema_exposes_monitoring_fields(self):
        fields = CompositeDecisionDetailsResponse.model_fields
        for name in (
            "decision_monitoring_status", "decision_monitoring_urgency",
            "decision_monitoring_summary", "decision_change_triggers",
            "decision_recheck_required",
        ):
            self.assertIn(name, fields)

    def test_composite_builder_wires_monitoring(self):
        text = Path("app/backend/composite_decision_details.py").read_text()
        self.assertIn("build_decision_monitoring", text)
        self.assertIn('"decision_change_triggers"', text)

    def test_frontend_renders_change_triggers(self):
        text = Path("app/frontend/composite_decision_details.js").read_text()
        self.assertIn("Monitoring decyzji / Change Triggers", text)
        self.assertIn("decision_change_triggers", text)
