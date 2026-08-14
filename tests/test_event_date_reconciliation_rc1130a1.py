from __future__ import annotations

from datetime import date, timedelta
import sqlite3
import unittest

from app.services.events_center import (
    reconcile_yfinance_earnings_duplicates,
    upsert_event,
)


def _iso(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


class EventDateReconciliationRC1130a1Tests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript(
            """
            CREATE TABLE calendar_events(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL DEFAULT '',
                company_name TEXT NOT NULL DEFAULT '',
                event_type TEXT NOT NULL,
                event_date TEXT NOT NULL,
                payment_date TEXT NOT NULL DEFAULT '',
                amount_per_share REAL,
                currency TEXT NOT NULL DEFAULT '',
                reminder_days INTEGER NOT NULL DEFAULT 3,
                status TEXT NOT NULL DEFAULT 'PLANOWANE',
                source TEXT NOT NULL DEFAULT 'RĘCZNIE',
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )

    def tearDown(self):
        self.db.close()

    def rows(self, ticker: str):
        return self.db.execute(
            "SELECT * FROM calendar_events WHERE ticker=? ORDER BY event_date,id",
            (ticker,),
        ).fetchall()

    def test_yfinance_shift_updates_existing(self):
        first_id = upsert_event(
            self.db,
            ticker="ENA",
            company_name="Enea",
            event_type="RAPORT — WYNIKI",
            event_date=_iso(24),
            source="YFINANCE",
        )
        second_id = upsert_event(
            self.db,
            ticker="ENA",
            company_name="Enea",
            event_type="RAPORT — WYNIKI",
            event_date=_iso(26),
            source="YFINANCE",
        )
        self.assertEqual(first_id, second_id)
        self.assertEqual(len(self.rows("ENA")), 1)
        self.assertEqual(self.rows("ENA")[0]["event_date"], _iso(26))

    def test_separate_quarters_not_merged(self):
        first_id = upsert_event(
            self.db,
            ticker="PKO",
            company_name="PKO BP",
            event_type="RAPORT — WYNIKI",
            event_date=_iso(20),
            source="YFINANCE",
        )
        second_id = upsert_event(
            self.db,
            ticker="PKO",
            company_name="PKO BP",
            event_type="RAPORT — WYNIKI",
            event_date=_iso(104),
            source="YFINANCE",
        )
        self.assertNotEqual(first_id, second_id)
        self.assertEqual(len(self.rows("PKO")), 2)

    def test_manual_event_is_not_reconciled(self):
        manual_id = upsert_event(
            self.db,
            ticker="ENA",
            company_name="Enea",
            event_type="RAPORT — WYNIKI",
            event_date=_iso(24),
            source="RĘCZNIE",
        )
        yf_id = upsert_event(
            self.db,
            ticker="ENA",
            company_name="Enea",
            event_type="RAPORT — WYNIKI",
            event_date=_iso(26),
            source="YFINANCE",
        )
        self.assertNotEqual(manual_id, yf_id)
        self.assertEqual(len(self.rows("ENA")), 2)

    def test_cleanup_collapses_existing_close_duplicates_only(self):
        rows = [
            ("ENA", "Enea", _iso(24), "2026-08-14T18:00:00", "old"),
            ("ENA", "Enea", _iso(26), "2026-08-14T18:05:00", "new"),
            ("PKO", "PKO BP", _iso(20), "2026-08-14T18:00:00", "q1"),
            ("PKO", "PKO BP", _iso(104), "2026-08-14T18:05:00", "q2"),
        ]
        for ticker, name, event_date, timestamp, note in rows:
            self.db.execute(
                """
                INSERT INTO calendar_events(
                    ticker,company_name,event_type,event_date,status,source,
                    notes,created_at,updated_at
                ) VALUES(?,?,?,?,?,?,?,?,?)
                """,
                (
                    ticker,
                    name,
                    "RAPORT — WYNIKI",
                    event_date,
                    "PLANOWANE",
                    "YFINANCE",
                    note,
                    timestamp,
                    timestamp,
                ),
            )
        self.db.commit()

        result = reconcile_yfinance_earnings_duplicates(self.db)
        self.assertEqual(result["reconciled"], 1)
        self.assertEqual(len(self.rows("ENA")), 1)
        self.assertEqual(self.rows("ENA")[0]["event_date"], _iso(26))
        self.assertEqual(len(self.rows("PKO")), 2)


if __name__ == "__main__":
    unittest.main()
