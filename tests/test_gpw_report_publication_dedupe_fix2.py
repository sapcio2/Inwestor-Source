import sqlite3
import unittest
from pathlib import Path

from app.services.gpw_report_publication import _find_existing_publication_document


class GPWReportPublicationDedupeFix2Tests(unittest.TestCase):
    def _db(self):
        c = sqlite3.connect(":memory:")
        c.execute("""
            CREATE TABLE report_publications(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                company_name TEXT NOT NULL DEFAULT '',
                event_date TEXT NOT NULL,
                published_at TEXT NOT NULL,
                title TEXT NOT NULL DEFAULT '',
                url TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT 'BANKIER_ESPI',
                detected_at TEXT NOT NULL,
                UNIQUE(ticker,event_date,source)
            )
        """)
        return c

    def test_same_bankier_url_is_found_independently_of_calendar_date(self):
        c = self._db()
        url = "https://www.bankier.pl/wiadomosc/PGE-report-9197552.html"
        c.execute(
            """INSERT INTO report_publications(
                ticker,company_name,event_date,published_at,title,url,source,detected_at
            ) VALUES(?,?,?,?,?,?,?,?)""",
            ("PGE","PGE","2026-09-15","2026-09-15T19:00:00",
             "PGE: Wyniki finansowe PSr /2026",url,"BANKIER_ESPI",
             "2026-09-16T18:34:51+00:00"),
        )
        row = _find_existing_publication_document(c, ticker="pge", source="BANKIER_ESPI", url=url)
        self.assertIsNotNone(row)
        self.assertEqual(row[0], 1)
        self.assertEqual(row[1], "2026-09-15")
        self.assertEqual(row[6], "2026-09-16T18:34:51+00:00")

    def test_different_url_is_not_deduplicated(self):
        c = self._db()
        c.execute(
            """INSERT INTO report_publications(
                ticker,company_name,event_date,published_at,title,url,source,detected_at
            ) VALUES(?,?,?,?,?,?,?,?)""",
            ("PGE","PGE","2026-09-15","2026-09-15T19:00:00","old",
             "https://example.invalid/old","BANKIER_ESPI","FIRST"),
        )
        row = _find_existing_publication_document(
            c, ticker="PGE", source="BANKIER_ESPI", url="https://example.invalid/new"
        )
        self.assertIsNone(row)

    def test_empty_url_is_not_used_as_document_identity(self):
        c = self._db()
        self.assertIsNone(_find_existing_publication_document(c, ticker="PGE", source="BANKIER_ESPI", url=""))

    def test_detector_calls_document_guard_before_insert(self):
        source = (Path(__file__).parents[1] / "app/services/gpw_report_publication.py").read_text(encoding="utf-8")
        guard = source.index("existing_document = _find_existing_publication_document(")
        publication = source.index("publication = ReportPublication(", guard)
        insert = source.index("INSERT INTO report_publications(", publication)
        self.assertLess(guard, publication)
        self.assertLess(publication, insert)

    def test_redetection_does_not_overwrite_detected_at(self):
        source = (Path(__file__).parents[1] / "app/services/gpw_report_publication.py").read_text(encoding="utf-8")
        self.assertNotIn("detected_at=excluded.detected_at", source)


if __name__ == "__main__":
    unittest.main()
