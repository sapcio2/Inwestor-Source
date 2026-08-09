import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DecisionHistoryTimelineContractRC181RTests(unittest.TestCase):
    def test_route_exposes_history_endpoint(self):
        text = (ROOT / "app/backend/routes/decision_center.py").read_text()
        self.assertIn('/composite-actions/{market}/{ticker}/history', text)
        self.assertIn('DecisionHistoryTimelineResponse', text)

    def test_internal_api_exposes_timeline(self):
        text = (ROOT / "app/api/internal.py").read_text()
        self.assertIn('composite_rating_decision_history', text)
        self.assertIn('build_decision_history_timeline', text)

    def test_frontend_fetches_and_renders_timeline(self):
        api = (ROOT / "app/frontend/api.js").read_text()
        app = (ROOT / "app/frontend/app.js").read_text()
        view = (ROOT / "app/frontend/composite_decision_details.js").read_text()
        self.assertIn('getCompositeDecisionHistory', api)
        self.assertIn('getCompositeDecisionHistory(market, ticker, 20)', app)
        self.assertIn('Historia decyzji i rechecków', view)
        self.assertIn('decision-history-timeline', view)


if __name__ == "__main__":
    unittest.main()
