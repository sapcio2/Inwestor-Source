from pathlib import Path
import unittest

from app.backend.application import create_app


class HistoricalDecisionAlignmentContractRC1170hTests(unittest.TestCase):
    def test_route_attaches_alignment_inside_historical_context(self):
        source = Path("app/backend/routes/decision_center.py").read_text(encoding="utf-8")
        self.assertIn("build_historical_decision_alignment", source)
        self.assertIn('historical_context["decision_alignment"]', source)
        self.assertEqual(source.count("build_historical_decision_alignment("), 1)

    def test_decision_confidence_remains_isolated(self):
        source = Path("app/backend/decision_confidence.py").read_text(encoding="utf-8")
        self.assertNotIn("historical_decision_alignment", source)
        self.assertNotIn("decision_alignment", source)

    def test_historical_context_contract_remains_informational(self):
        source = Path("app/services/historical_decision_context.py").read_text(encoding="utf-8")
        self.assertIn('"affects_decision": False', source)
        self.assertIn('"affects_confidence": False', source)
        self.assertIn('"affects_evidence_quality": False', source)

    def test_frontend_renders_three_alignment_states(self):
        js = Path("app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
        css = Path("app/frontend/styles.css").read_text(encoding="utf-8")
        self.assertIn("Zgodność z historią", js)
        self.assertIn("decision_alignment.label", js)
        for marker in (
            'data-historical-alignment="SUPPORTS"',
            'data-historical-alignment="NEUTRAL"',
            'data-historical-alignment="WARNS"',
        ):
            self.assertIn(marker, css)

    def test_openapi_endpoint_is_unchanged(self):
        paths = create_app(initialize_runtime=False).openapi()["paths"]
        path = "/api/v1/decision-center/composite-actions/{market}/{ticker}"
        self.assertIn(path, paths)
        self.assertIn("get", paths[path])


if __name__ == "__main__":
    unittest.main()
