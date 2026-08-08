from pathlib import Path
import unittest

class FairValueDetailsUIContractTests(unittest.TestCase):
    def test_market_intelligence_contract_is_preserved(self):
        text = Path("app/frontend/market_intelligence.js").read_text(encoding="utf-8")
        for marker in (
            'class MarketIntelligenceView',
            '.mi-details',
            'this.showDetails',
            'this.api.listFairValue()',
            'this.api.review',
            'this.api.createFairValue',
            'mi-inline-details-row',
            'insertAdjacentElement("afterend",detailsRow)',
        ):
            self.assertIn(marker, text)

    def test_fix_does_not_add_manual_trading_or_auto_approval(self):
        text = Path("app/frontend/market_intelligence.js").read_text(encoding="utf-8")
        self.assertNotIn('AUTO_APPROVE', text)
        self.assertNotIn('placeOrder(', text)

if __name__ == "__main__":
    unittest.main()
