from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class DecisionRefreshActionIntegrationRC190DTests(unittest.TestCase):
    def test_guidance_renders_explicit_action_buttons(self):
        text = (ROOT / "app/frontend/composite_decision_details.js").read_text()
        self.assertIn('data-refresh-action="${x.code || ""}"', text)
        self.assertIn('data-refresh-action-status', text)
        self.assertIn('decision-refresh-action', text)

    def test_app_uses_existing_refresh_apis(self):
        text = (ROOT / "app/frontend/app.js").read_text()
        self.assertIn('action === "REFRESH_MARKET_DATA"', text)
        self.assertIn('await refreshMarketData(scope);', text)
        self.assertIn('action === "REFRESH_FUNDAMENTALS"', text)
        self.assertIn('await refreshFundamental(market, ticker);', text)
        self.assertIn('action === "RECALCULATE_FAIR_VALUE"', text)
        self.assertIn('await createFairValueProposal(market, ticker);', text)

    def test_success_reloads_decision_details(self):
        text = (ROOT / "app/frontend/app.js").read_text()
        self.assertIn('bindDecisionRefreshActions(root, data);', text)
        self.assertIn('await loadCompositeDecisionDetails(market, ticker);', text)
        self.assertIn('Dane odświeżone. Ponowna ocena decyzji', text)

    def test_no_automatic_refresh_is_triggered_by_render(self):
        text = (ROOT / "app/frontend/composite_decision_details.js").read_text()
        self.assertNotIn('refreshMarketData(', text)
        self.assertNotIn('refreshFundamental(', text)
        self.assertNotIn('createFairValueProposal(', text)


if __name__ == "__main__":
    unittest.main()
