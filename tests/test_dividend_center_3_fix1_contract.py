from pathlib import Path
import unittest


class DividendCenter3Fix2ContractTests(unittest.TestCase):
    def test_frontend_renders_all_gpw_and_owned_context(self):
        js = Path("app/frontend/dividend_center.js").read_text(encoding="utf-8")
        self.assertIn("this.forecast.items", js)
        self.assertIn("poza portfelem", js)
        self.assertIn("i.owned", js)
        self.assertIn("expected_gross", js)

    def test_dividend_sync_is_not_limited_to_tracked_portfolio(self):
        text = Path("app/services/events_center.py").read_text(encoding="utf-8")
        start = text.index("def sync_gpw_dividend_calendar(")
        end = text.index("\ndef sync_gpw_financial_calendar(", start)
        function = text[start:end]

        self.assertIn('"all_gpw": True', function)
        self.assertIn("for row in rows:", function)
        self.assertNotIn("if ticker not in gpw_items:", function)
        self.assertNotIn("continue\n        event_date", function)

    def test_provider_alias_esotiq_to_eah(self):
        text = Path("app/services/gpw_dividend_provider.py").read_text(encoding="utf-8")
        self.assertIn("ESOTIQ", text)
        self.assertIn("EAH", text)


if __name__ == "__main__":
    unittest.main()
