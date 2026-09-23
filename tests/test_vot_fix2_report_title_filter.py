import unittest
from app.services.gpw_report_publication import _extract_links

class VOTFix2ReportTitleFilterTests(unittest.TestCase):
    def test_dividend_year_r_is_not_report(self):
        html = '<a href="/x">VOTUM S.A.: Decyzja Zarządu Votum S.A. o zamiarze wypłaty zaliczki na poczet dywidendy za 2026 r.</a>'
        self.assertEqual(_extract_links(html), [])

    def test_psr_is_report(self):
        html = '<a href="/y">VOTUM S.A.: Wyniki finansowe PSr /2026</a>'
        self.assertEqual(len(_extract_links(html)), 1)

    def test_annual_results_r_still_report(self):
        html = '<a href="/z">XYZ S.A.: Wyniki finansowe R /2026</a>'
        self.assertEqual(len(_extract_links(html)), 1)

if __name__ == "__main__":
    unittest.main()
