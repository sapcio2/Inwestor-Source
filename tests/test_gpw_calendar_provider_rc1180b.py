import unittest
from app.services.gpw_calendar_provider import parse_gpw_calendar_html

SAMPLE = '''<html><body><table>
<tr><th>Nazwa skrócona Sortuj malejąco</th><th>Ticker</th><th>Pełna nazwa</th><th>Data publikacji</th><th>Raport</th></tr>
<tr><td>GRUPRACUJ</td><td>GPP</td><td>Grupa Pracuj SA</td><td>27-08-2026</td><td>Raport półroczny</td></tr>
<tr><td>PZU</td><td>PZU</td><td>PZU SA</td><td>20-08-2026</td><td>Raport półroczny</td></tr>
<tr><td>ATAL</td><td>1AT</td><td>Atal SA</td><td>10-09-2026</td><td>Raport półroczny</td></tr>
</table></body></html>'''

class GPWCalendarProviderRC1180bTests(unittest.TestCase):
    def test_parser(self):
        rows = parse_gpw_calendar_html(SAMPLE)
        by = {row["ticker"]: row for row in rows}
        self.assertEqual(by["GPP"]["event_date"], "2026-08-27")
        self.assertEqual(by["GPP"]["source"], "STREFA_INWESTOROW")
    def test_numeric_ticker(self):
        row = next(r for r in parse_gpw_calendar_html(SAMPLE) if r["ticker"] == "1AT")
        self.assertEqual(row["event_date"], "2026-09-10")
    def test_reject_unrelated_html(self):
        with self.assertRaises(ValueError):
            parse_gpw_calendar_html("<html><table><tr><td>x</td></tr></table></html>")

if __name__ == "__main__": unittest.main()
