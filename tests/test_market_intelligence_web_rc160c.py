from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class MarketIntelligenceWebTests(unittest.TestCase):
 def test_view_and_module(self):
  html=(ROOT/'app/frontend/index.html').read_text();js=(ROOT/'app/frontend/market_intelligence.js').read_text();app=(ROOT/'app/frontend/app.js').read_text()
  for token in ('RC1.6.0c','market-intelligence-view','mi-refresh-all','mi-items-body'): self.assertIn(token,html)
  self.assertIn('MarketIntelligenceView',js);self.assertIn('market_intelligence.js',app)
