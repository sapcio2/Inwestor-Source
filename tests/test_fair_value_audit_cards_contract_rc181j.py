from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_existing_payload_only(self):
        js=Path("app/frontend/market_intelligence.js").read_text(encoding="utf-8")
        for token in ("proposal?.warnings","proposal?.confidence_score","COMPARABLES","DCF"):
            self.assertIn(token,js)

    def test_no_ticker_specific_logic(self):
        js=Path("app/frontend/market_intelligence.js").read_text(encoding="utf-8")
        s=js.index("function fairValueAuditCardsRC181j(")
        e=js.index("export class MarketIntelligenceView",s)
        part=js[s:e]
        for ticker in ("OPM","GPP","ATG","PZU"):
            self.assertNotIn(ticker,part)
