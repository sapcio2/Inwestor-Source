from pathlib import Path
import unittest


class DecisionCenterDataQualityContractTests(unittest.TestCase):
    def test_action_queue_guard_present(self):
        queue = Path("app/backend/composite_action_queue.py").read_text(encoding="utf-8")
        guard = Path("app/backend/decision_pipeline_guard.py").read_text(encoding="utf-8")

        self.assertIn(
            "from app.backend.decision_pipeline_guard import apply_decision_pipeline_guard",
            queue,
        )
        self.assertIn("apply_decision_pipeline_guard(", queue)
        self.assertIn('quality["data_quality_status"] == "INSUFFICIENT"', guard)
        self.assertIn('quality["data_quality_status"] == "LOW"', guard)
        self.assertIn('"MONITOR"', guard)
        self.assertIn('"REVIEW"', guard)

    def test_automatic_trading_stays_off(self):
        queue = Path("app/backend/composite_action_queue.py").read_text(encoding="utf-8")
        details = Path("app/backend/composite_decision_details.py").read_text(encoding="utf-8")
        self.assertIn('"automatic_trading": False', queue)
        self.assertIn('"automatic_trading": False', details)

    def test_details_use_shared_quality(self):
        text = Path("app/backend/composite_decision_details.py").read_text(encoding="utf-8")
        self.assertIn(
            "from app.backend.decision_pipeline_guard import apply_decision_pipeline_guard",
            text,
        )
        self.assertIn("apply_decision_pipeline_guard(", text)
        self.assertIn('"decision_ready"', text)

    def test_frontend_quality_visible(self):
        queue = Path("app/frontend/composite_action_queue.js").read_text(encoding="utf-8")
        details = Path("app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
        self.assertIn("Jakość danych", queue)
        self.assertIn("Jakość danych", details)
        self.assertIn("WYNIK WSTĘPNY", details)

    def test_schemas_expose_quality(self):
        text = Path("app/backend/schemas.py").read_text(encoding="utf-8")
        self.assertGreaterEqual(text.count("data_quality_status: str"), 3)
        self.assertGreaterEqual(text.count("decision_ready: bool"), 3)


if __name__ == "__main__":
    unittest.main()
