import sqlite3
import unittest
from datetime import date

from app.services.gpw_report_publication import (
    detect_gpw_report_publications,
    get_report_publication,
)

LIST_HTML = '''
<html><body>
<a href="/wiadomosc/TAURON-POLSKA-ENERGIA-S-A-Wyniki-finansowe-PSr-2026-9194567.html">
TAURON POLSKA ENERGIA S.A.: Wyniki finansowe PSr /2026
</a>
</body></html>
'''

ARTICLE_HTML = '''
<html><body>
<h1>TAURON POLSKA ENERGIA S.A.: Wyniki finansowe PSr /2026</h1>
<div>09.09.2026 17:21 publikacja</div>
</body></html>
'''


class ReportPublicationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.execute(
            '''
            CREATE TABLE calendar_events(
                id INTEGER PRIMARY KEY,
                ticker TEXT,
                company_name TEXT,
                event_type TEXT,
                event_date TEXT,
                status TEXT,
                source TEXT,
                notes TEXT
            )
            '''
        )
        self.connection.execute(
            '''
            INSERT INTO calendar_events
            VALUES(1,'TPE','Tauron','RAPORT PÓŁROCZNY','2026-09-09',
                   'PLANOWANE','Yahoo Finance','')
            '''
        )

    def tearDown(self):
        self.connection.close()

    def test_detects_same_day_publication(self):
        def fetch(url):
            if url.endswith("/komunikaty-spolek"):
                return LIST_HTML
            return ARTICLE_HTML

        result = detect_gpw_report_publications(
            self.connection,
            fetch=fetch,
            today=date(2026, 9, 9),
        )
        self.assertEqual(result["detected"], 1)

        publication = get_report_publication(
            self.connection,
            ticker="TPE",
            event_date="2026-09-09",
        )
        self.assertIsNotNone(publication)
        self.assertEqual(publication["source"], "BANKIER_ESPI")
        self.assertEqual(publication["published_at"], "2026-09-09T17:21:00")

    def test_does_not_invent_publication(self):
        result = detect_gpw_report_publications(
            self.connection,
            fetch=lambda url: "<html></html>",
            today=date(2026, 9, 9),
        )
        self.assertEqual(result["detected"], 0)
        self.assertIsNone(
            get_report_publication(
                self.connection,
                ticker="TPE",
                event_date="2026-09-09",
            )
        )


if __name__ == "__main__":
    unittest.main()
