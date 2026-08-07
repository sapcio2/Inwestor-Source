from pathlib import Path
import unittest
class MarketIntelligenceUniverseWebRC160fTests(unittest.TestCase):
 def test_ui_and_api_contract(self):
  root=Path(__file__).resolve().parents[1]; html=(root/'app/frontend/index.html').read_text(); js=(root/'app/frontend/market_intelligence.js').read_text(); api=(root/'app/frontend/api.js').read_text(); app=(root/'app/frontend/app.js').read_text()
  for token in ('RC1.7.0g','mi-universe-form','mi-universe-list','data-mi-import'): self.assertIn(token,html)
  for token in ('addUniverse','importUniverse','renderUniverse','deleteUniverse'): self.assertIn(token,js)
  self.assertIn('/api/v1/market-intelligence/universe',api); self.assertIn('version: "RC1.7.0g"',app)
