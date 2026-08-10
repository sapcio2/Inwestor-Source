import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_market_price_helper_exists(self):
        self.assertIn("function dailyActionWorkflowMarketPrice(item)", JS)
        for token in ("current_price", "currentPrice", "market_price", "marketPrice", "last_price", "lastPrice"):
            self.assertIn(token, JS)

    def test_target_distance_helper_exists(self):
        self.assertIn("function dailyActionWorkflowTargetDistance(item, context)", JS)
        for status in ("NO_TARGET", "NO_MARKET_PRICE", "AT_TARGET", "ABOVE", "BELOW"):
            self.assertIn(f'"{status}"', JS)

    def test_renderer_calculates_distance(self):
        self.assertIn("const targetDistance = dailyActionWorkflowTargetDistance(firstItem, context);", JS)

    def test_distance_is_rendered(self):
        self.assertIn("data-workflow-target-distance", JS)
        self.assertIn('data-target-distance-status="${targetDistance.status}"', JS)
        self.assertIn("${targetDistance.label}", JS)
        self.assertIn("${dailyActionWorkflowTargetDistanceText(targetDistance)}", JS)

    def test_styles_exist(self):
        self.assertIn(".daily-action-workflow-target-distance {", CSS)
        self.assertIn('[data-target-distance-status="ABOVE"]', CSS)

if __name__ == "__main__":
    unittest.main()
