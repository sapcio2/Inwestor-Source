from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]

class MarketIntelligenceUnifiedViewRC160eTests(unittest.TestCase):
    def test_single_navigation_and_unified_contract(self):
        html=(ROOT/'app/frontend/index.html').read_text()
        self.assertIn('data-view-target="market-intelligence-view">Market Intelligence',html)
        self.assertNotIn('data-view-target="fair-value-view">Fair Value',html)
        for token in ('mi-fv-missing','mi-fv-all','mi-refresh-all','mi-items-body','mi-details'):
            self.assertIn(token,html)

    def test_api_uses_request_json(self):
        api=(ROOT/'app/frontend/api.js').read_text()
        self.assertNotIn('=>request(`/api/v1/fair-value',api)
        self.assertIn('getFairValueProposals=(status="")=>requestJson(',api)

    def test_unified_view_supports_review_and_details(self):
        js=(ROOT/'app/frontend/market_intelligence.js').read_text()
        for token in ('this.api.review','showDetails','active_fair_value','proposed_fair_value','potential_pct'):
            self.assertIn(token,js)

if __name__=='__main__': unittest.main()
