from __future__ import annotations

import unittest
from pathlib import Path


class TransactionsDividendsCompactLayoutRC1150aFix2Tests(unittest.TestCase):
    def setUp(self):
        self.index = Path("app/frontend/index.html").read_text(encoding="utf-8")
        self.js = Path("app/frontend/transactions.js").read_text(encoding="utf-8")
        self.css = Path("app/frontend/styles.css").read_text(encoding="utf-8")

    def test_dividends_split_ticker_and_company_columns(self):
        self.assertIn("<th>Ticker</th>", self.index)
        self.assertIn("<th>Spółka</th>", self.index)
        self.assertNotIn("<th>Ticker / spółka</th>", self.index)
        self.assertIn('colspan="8"', self.index)
        self.assertIn("dividend-ticker-cell", self.js)
        self.assertIn("dividend-company-cell", self.js)
        self.assertIn('colspan="8"', self.js)

    def test_transactions_source_column_is_compact_and_wrappable(self):
        self.assertIn(
            "#transactions-view .transactions-table td:nth-child(12)",
            self.css,
        )
        self.assertIn("overflow-wrap: anywhere", self.css)
        self.assertIn("word-break: break-word", self.css)

    def test_desktop_tables_use_available_width(self):
        self.assertIn("#transactions-view .transactions-table {", self.css)
        self.assertIn("width: 100%;", self.css)
        self.assertIn("min-width: 0;", self.css)
        self.assertIn("table-layout: fixed;", self.css)

    def test_dividend_currency_column_is_explicitly_sized(self):
        self.assertIn(
            "#transactions-dividends-panel .dividends-table th:nth-child(8)",
            self.css,
        )
        self.assertIn(
            "#transactions-dividends-panel .dividends-table td:nth-child(8)",
            self.css,
        )

    def test_small_screens_keep_scroll_safety(self):
        self.assertIn("@media (max-width: 1050px)", self.css)
        self.assertIn("min-width: 1250px", self.css)
        self.assertIn("min-width: 900px", self.css)

    def test_aggregation_and_account_type_separation_remain(self):
        api = Path("app/api/internal.py").read_text(encoding="utf-8")
        self.assertIn('"payment_count": 1', api)
        self.assertIn('str(item.get("account_type") or "").upper()', api)


if __name__ == "__main__":
    unittest.main()
