from pathlib import Path
import unittest
from app.backend.application import create_app

class HistoricalEvidenceDecisionCenterContractRC1170gTests(unittest.TestCase):
    def test_composite_details_schema_exposes_historical_context(self):
        source = Path("app/backend/schemas.py").read_text(encoding="utf-8")
        start = source.index("class CompositeDecisionDetailsResponse")
        self.assertIn("historical_context:", source[start:start+12000])

    def test_only_composite_details_route_builds_historical_context(self):
        source = Path("app/backend/routes/decision_center.py").read_text(encoding="utf-8")
        self.assertEqual(source.count("build_historical_decision_context("), 1)
        self.assertIn('payload["historical_context"]', source)

    def test_decision_confidence_module_is_untouched(self):
        source = Path("app/backend/decision_confidence.py").read_text(encoding="utf-8")
        self.assertNotIn("historical_context", source)
        self.assertNotIn("historical_scenario", source)

    def test_openapi_keeps_existing_composite_details_endpoint(self):
        paths = create_app(initialize_runtime=False).openapi()["paths"]
        path = "/api/v1/decision-center/composite-actions/{market}/{ticker}"
        self.assertIn(path, paths)
        self.assertIn("get", paths[path])

    def test_frontend_labels_context_as_informational(self):
        source = Path("app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
        self.assertIn("Kontekst historyczny", source)
        self.assertIn("INFORMACYJNIE", source)
        self.assertIn('data-informational-only="true"', source)
        self.assertIn("nie wpływa na aktualną decyzję", source)

if __name__ == "__main__":
    unittest.main()
