from pathlib import Path
import unittest

class DecisionScannerMultiMarketTests(unittest.TestCase):
    def test_opportunity_scanner_uses_market_and_ticker(self):
        source = Path('app/decision/opportunity_scanner.py').read_text(encoding='utf-8')
        self.assertIn('instrument["market"]', source)
        self.assertIn('UPPER(market)=UPPER(?)', source)
        self.assertNotIn('SELECT * FROM scanner_results WHERE ticker=?', source)

    def test_analytics_engine_uses_position_market(self):
        source = Path('app/decision/analytics_engine.py').read_text(encoding='utf-8')
        self.assertIn('position["market"]', source)
        self.assertIn('UPPER(market)=?', source)
        self.assertNotIn('SELECT * FROM scanner_results WHERE ticker=?', source)

if __name__ == '__main__':
    unittest.main()
