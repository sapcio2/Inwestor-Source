from pathlib import Path
import unittest

class DecisionCenterDataQualityContractTests(unittest.TestCase):
    def test_schemas_expose_quality(self):
        text=Path("app/backend/schemas.py").read_text(encoding="utf-8")
        self.assertGreaterEqual(text.count("data_quality_status: str"),3)
        self.assertGreaterEqual(text.count("decision_ready: bool"),3)

    def test_action_queue_guard_present(self):
        text=Path("app/backend/composite_action_queue.py").read_text(encoding="utf-8")
        self.assertIn('data_quality_status == "INSUFFICIENT"',text)
        self.assertIn('"MONITOR", 3',text)
        self.assertIn('data_quality_status == "LOW"',text)

    def test_details_use_shared_quality(self):
        text=Path("app/backend/composite_decision_details.py").read_text(encoding="utf-8")
        self.assertIn("from app.backend.composite_data_quality import composite_data_quality",text)
        self.assertIn('"decision_ready"',text)

    def test_frontend_quality_visible(self):
        q=Path("app/frontend/composite_action_queue.js").read_text(encoding="utf-8")
        d=Path("app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
        self.assertIn("Jakość danych",q)
        self.assertIn("Jakość danych",d)
        self.assertIn("WYNIK WSTĘPNY",d)

    def test_automatic_trading_stays_off(self):
        q=Path("app/backend/composite_action_queue.py").read_text(encoding="utf-8")
        d=Path("app/backend/composite_decision_details.py").read_text(encoding="utf-8")
        self.assertIn('"automatic_trading": False',q)
        self.assertIn('"automatic_trading": False',d)
