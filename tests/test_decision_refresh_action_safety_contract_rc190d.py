from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class DecisionRefreshActionSafetyContractRC190DTests(unittest.TestCase):
    def test_market_refresh_is_scoped_safely(self):
        text = (ROOT / "app/frontend/app.js").read_text()
        self.assertIn('const scope = market === "GPW" || market === "USA" ? market : "ALL";', text)

    def test_actions_require_explicit_click(self):
        text = (ROOT / "app/frontend/app.js").read_text()
        self.assertIn('button.addEventListener("click", async () => {', text)
        self.assertIn('buttons.forEach((item) => { item.disabled = true; });', text)

    def test_no_order_or_trading_api_is_called(self):
        block = (ROOT / "app/frontend/app.js").read_text().split('function bindDecisionRefreshActions', 1)[1].split('async function loadCompositeDecisionDetails', 1)[0]
        for forbidden in ('createOrder(', 'executeOrder(', 'placeOrder(', 'submitOrder('):
            self.assertNotIn(forbidden, block)


if __name__ == "__main__":
    unittest.main()
