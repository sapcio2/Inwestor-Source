from pathlib import Path
import unittest


class DecisionCenterRoutePrecedenceContractTests(unittest.TestCase):
    def test_source_order_prevents_composite_actions_shadowing(self):
        text = Path(
            "app/backend/routes/decision_center.py"
        ).read_text(encoding="utf-8")

        queue_pos = text.index('"/composite-actions"')
        details_pos = text.index('"/composite-actions/{market}/{ticker}"')
        ticker_pos = text.index('"/{ticker}"')

        self.assertLess(queue_pos, ticker_pos)
        self.assertLess(details_pos, ticker_pos)

    def test_routes_keep_existing_paths(self):
        text = Path(
            "app/backend/routes/decision_center.py"
        ).read_text(encoding="utf-8")

        self.assertIn('"/composite-actions"', text)
        self.assertIn('"/composite-actions/{market}/{ticker}"', text)
        self.assertIn('"/{ticker}"', text)


if __name__ == "__main__":
    unittest.main()
