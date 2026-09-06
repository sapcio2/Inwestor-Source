import unittest
from pathlib import Path


class GPWDividendSyncContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = Path("app/services/events_center.py").read_text(encoding="utf-8")

    def test_provider_is_imported(self):
        self.assertIn("gpw_dividend_provider", self.text)
        self.assertIn("fetch_gpw_dividend_calendar", self.text)

    def test_full_refresh_runs_dividend_sync(self):
        self.assertIn("sync_gpw_dividend_calendar(connection, tracked)", self.text)
        self.assertIn('"gpw_dividends": gpw_dividends', self.text)

    def test_explicit_right_and_payment_events_are_saved(self):
        self.assertIn('event_type="DYWIDENDA — PRAWO"', self.text)
        self.assertIn('event_type="DYWIDENDA — WYPŁATA"', self.text)
        self.assertIn('last_buy_with_right', self.text)
        self.assertIn('amount_per_share', self.text)


if __name__ == "__main__":
    unittest.main()
