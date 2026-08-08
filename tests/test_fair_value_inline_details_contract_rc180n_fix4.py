from pathlib import Path
import unittest

class InlineFairValueDetailsContractTests(unittest.TestCase):
    def test_market_intelligence_contract_preserved(self):
        text = Path("app/frontend/market_intelligence.js").read_text(encoding="utf-8")
        for marker in (
            'class MarketIntelligenceView',
            'this.api.listFairValue()',
            'this.api.review',
            'this.api.createFairValue',
            'Fair Value aktywne',
            'Propozycja AUTO',
            'Confidence:',
            'fv-model-grid',
        ):
            self.assertIn(marker, text)

    def test_no_trading_or_auto_approval_added(self):
        text = Path("app/frontend/market_intelligence.js").read_text(encoding="utf-8")
        self.assertNotIn("placeOrder(", text)
        self.assertNotIn("AUTO_APPROVE", text)

if __name__ == "__main__":
    unittest.main()
