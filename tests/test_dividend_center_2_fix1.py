import unittest
from app.services.gpw_dividend_provider import parse_gpw_dividend_html

class DividendCenter2Fix1Tests(unittest.TestCase):
    def test_current_short_bankier_headers(self):
        html = '''<table><tr><th>Spółka</th><th>Status</th><th>Rok</th><th>Dzień dywidendy</th><th>Dywidenda</th><th>Dzień wypłaty</th></tr>
        <tr><td><a href="/gielda/notowania/akcje/PZU">PZU SA</a></td><td>Uchwalona</td><td>2026</td><td>15.09.2026</td><td>4,80 zł</td><td>08.10.2026</td></tr></table>'''
        row = parse_gpw_dividend_html(html)[0]
        self.assertEqual(row['ticker'], 'PZU')
        self.assertEqual(row['last_buy_with_right'], '2026-09-15')
        self.assertEqual(row['payment_date'], '2026-10-08')
        self.assertEqual(row['amount_per_share'], 4.8)
        self.assertEqual(row['status'], 'UCHWALONA')
        self.assertNotIn('ex_date', row)

    def test_header_can_follow_group_row(self):
        html = '''<table><tr><th colspan="6">Kalendarium dywidend</th></tr>
        <tr><th>Spółka</th><th>Dzień dywidendy</th><th>Dywidenda na akcję</th><th>Status</th><th>Data wypłaty</th></tr>
        <tr><td><a href="/gielda/notowania/akcje/PKO">PKO BP</a></td><td>03-08-2026</td><td>6,14 PLN</td><td>Prawo nabyte</td><td>13-08-2026</td></tr></table>'''
        row = parse_gpw_dividend_html(html)[0]
        self.assertEqual(row['ticker'], 'PKO')
        self.assertEqual(row['amount_per_share'], 6.14)

if __name__ == '__main__': unittest.main()
