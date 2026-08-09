import unittest
from pathlib import Path

from app.backend.schemas import CompositeDecisionDetailsResponse


ROOT = Path(__file__).resolve().parents[1]


class DecisionFreshnessContractRC190ATests(unittest.TestCase):
    def test_schema_exposes_freshness_contract(self):
        fields = CompositeDecisionDetailsResponse.model_fields
        for name in (
            "decision_freshness_status",
            "decision_freshness_label",
            "decision_freshness_summary",
            "decision_freshness_recheck_required",
            "decision_freshness_sources",
        ):
            self.assertIn(name, fields)

    def test_details_builder_wires_freshness(self):
        text = (ROOT / "app/backend/composite_decision_details.py").read_text()
        self.assertIn("evaluate_decision_freshness(", text)
        self.assertIn('"decision_freshness_status"', text)
        self.assertIn('"decision_freshness_sources"', text)

    def test_composite_service_exposes_source_timestamps(self):
        text = (ROOT / "app/backend/composite_rating_service.py").read_text()
        self.assertIn('"recency_context": recency_context', text)
        self.assertIn('"quote_time"', text)
        self.assertIn('"fundamentals_updated_at"', text)
        self.assertIn('"fair_value_created_at"', text)

    def test_frontend_renders_freshness_without_changing_decision(self):
        text = (ROOT / "app/frontend/composite_decision_details.js").read_text()
        self.assertIn('data-signal="freshness"', text)
        self.assertIn('data-decision-freshness=', text)
        self.assertIn("decision_freshness_sources", text)
