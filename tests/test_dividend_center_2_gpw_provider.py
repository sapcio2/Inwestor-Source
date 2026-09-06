import unittest

from app.services.gpw_dividend_provider import SOURCE, parse_gpw_dividend_html


class GPWDividendProviderTests(unittest.TestCase):
    def test_parses_bankier_dividend_table(self):
        html = """
        <table><tr><th>Spółka</th><th>Dzień dywidendy</th><th>Kwota dywidendy</th><th>Stopa dywidendy</th><th>Status</th><th>Dzień wypłaty</th></tr>
        <tr><td>PZU</td><td>2026-09-15</td><td>4,80 zł</td><td>6,57%</td><td>uchwalona</td><td>2026-10-08</td></tr></table>
        """
        rows = parse_gpw_dividend_html(html)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["ticker"], "PZU")
        self.assertEqual(row["last_buy_with_right"], "2026-09-15")
        self.assertEqual(row["payment_date"], "2026-10-08")
        self.assertEqual(row["amount_per_share"], 4.80)
        self.assertEqual(row["status"], "UCHWALONA")
        self.assertEqual(row["source"], SOURCE)

    def test_does_not_invent_ex_date(self):
        html = """<table><tr><th>Spółka</th><th>Dzień dywidendy</th><th>Kwota dywidendy</th><th>Status</th><th>Dzień wypłaty</th></tr>
        <tr><td>PKOBP</td><td>2026-08-03</td><td>6,14 zł</td><td>prawo nabyte</td><td>2026-08-13</td></tr></table>"""
        row = parse_gpw_dividend_html(html)[0]
        self.assertNotIn("ex_date", row)
        self.assertEqual(row["last_buy_with_right"], "2026-08-03")

    def test_rejects_unrelated_table(self):
        with self.assertRaises(ValueError):
            parse_gpw_dividend_html("<table><tr><th>A</th></tr><tr><td>B</td></tr></table>")


if __name__ == "__main__":
    unittest.main()
