from pathlib import Path
import unittest


class DecisionAssistantMultiMarketTests(unittest.TestCase):
    def setUp(self):
        self.source = Path(
            'app/services/decision_assistant.py'
        ).read_text(encoding='utf-8')

    def test_analyze_decision_accepts_market(self):
        self.assertIn(
            'market: str | None = None',
            self.source,
        )

    def test_instrument_lookup_can_filter_market(self):
        self.assertGreaterEqual(
            self.source.count("(? = '' OR UPPER(market) = ?)"),
            3,
        )

    def test_scanner_result_uses_market_and_ticker(self):
        self.assertIn(
            'instrument_market = str(instrument["market"] or "")',
            self.source,
        )
        self.assertIn(
            'WHERE UPPER(market)=?',
            self.source,
        )
        self.assertIn(
            'AND UPPER(ticker)=UPPER(?)',
            self.source,
        )

    def test_old_scanner_query_is_removed(self):
        old = (
            'FROM scanner_results\n'
            '        WHERE ticker=?\n'
        )
        self.assertNotIn(old, self.source)


if __name__ == '__main__':
    unittest.main()
