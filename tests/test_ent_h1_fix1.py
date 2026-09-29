import sqlite3
import unittest

from app.services.gpw_report_metrics import _half_year_title
from app.services.report_center import _official_report_period_type


class EnterAirPSHalfYearFix1Tests(unittest.TestCase):
    def test_ps_form_is_half_year_title(self):
        self.assertTrue(_half_year_title("ENTER AIR S.A.: Wyniki finansowe PS /2026"))

    def test_psr_stays_half_year_title(self):
        self.assertTrue(_half_year_title("JSW S.A.: Wyniki finansowe PSr /2026"))

    def test_unrelated_ps_text_is_not_half_year_title(self):
        self.assertFalse(_half_year_title("SPÓŁKA S.A.: komunikat PS dotyczący działalności"))

    def test_report_center_classifies_strict_ps_form_as_half_year(self):
        con = sqlite3.connect(":memory:")
        con.execute("""CREATE TABLE report_publications(
            id INTEGER PRIMARY KEY, ticker TEXT, event_date TEXT, title TEXT
        )""")
        con.execute(
            "INSERT INTO report_publications(ticker,event_date,title) VALUES(?,?,?)",
            ("ENT", "2026-09-29", "ENTER AIR S.A.: Wyniki finansowe PS /2026"),
        )
        self.assertEqual(
            _official_report_period_type(con, ticker="ENT", event_date="2026-09-29"),
            "HALF_YEAR",
        )

    def test_report_center_does_not_treat_loose_ps_as_half_year(self):
        con = sqlite3.connect(":memory:")
        con.execute("""CREATE TABLE report_publications(
            id INTEGER PRIMARY KEY, ticker TEXT, event_date TEXT, title TEXT
        )""")
        con.execute(
            "INSERT INTO report_publications(ticker,event_date,title) VALUES(?,?,?)",
            ("XYZ", "2026-09-29", "XYZ S.A.: komunikat PS dotyczący działalności"),
        )
        self.assertNotEqual(
            _official_report_period_type(con, ticker="XYZ", event_date="2026-09-29"),
            "HALF_YEAR",
        )


if __name__ == "__main__":
    unittest.main()
