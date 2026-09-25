from __future__ import annotations
import sqlite3
import unittest
from datetime import date

from app.services.gpw_report_publication import (
    BANKIER_COMMUNICATIONS_URL,
    _extract_strict_half_year_p_links,
    detect_gpw_report_publications,
    get_report_publication,
)

class OpmEahFix3Tests(unittest.TestCase):
    def test_strict_p_form_recovery_is_narrow(self):
        html = '''
        <a href="/opm">OPTEAM S.A.: P /2026: formularz raportu półrocznego</a>
        <a href="/noise">ABC: P /2026: inne zdarzenie</a>
        '''
        got = _extract_strict_half_year_p_links(html)
        self.assertEqual(len(got), 1)
        self.assertIn("/opm", got[0]["url"])

    def test_calendar_opm_strict_p_is_detected(self):
        con = sqlite3.connect(":memory:")
        try:
            con.executescript("""
                CREATE TABLE calendar_events(
                    id INTEGER PRIMARY KEY,
                    ticker TEXT,
                    company_name TEXT,
                    event_type TEXT,
                    event_date TEXT
                );
                INSERT INTO calendar_events VALUES(
                    1,'OPM','OPTeam SA','RAPORT — WYNIKI','2026-09-24'
                );
            """)
            article = '''
            <h1>OPTEAM S.A.: P /2026: formularz raportu półrocznego</h1>
            <div>24.09.2026 19:46 publikacja</div>
            '''
            def fetch(url):
                if url == BANKIER_COMMUNICATIONS_URL:
                    return '''
                    <div>24.09.2026 19:46</div>
                    <a href="/wiadomosc/opm">
                    OPTEAM S.A.: P /2026: formularz raportu półrocznego
                    </a>
                    '''
                if url.endswith("/wiadomosc/opm"):
                    return article
                raise AssertionError(url)
            result = detect_gpw_report_publications(
                con, fetch=fetch, today=date(2026, 9, 25), lookback_days=3
            )
            self.assertEqual(result["detected"], 1)
            row = get_report_publication(con, ticker="OPM", event_date="2026-09-24")
            self.assertIsNotNone(row)
            self.assertEqual(row["published_at"], "2026-09-24T19:46:00")
        finally:
            con.close()

if __name__ == "__main__":
    unittest.main()
