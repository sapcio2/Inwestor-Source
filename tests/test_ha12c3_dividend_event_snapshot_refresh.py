from __future__ import annotations

from datetime import date
import sqlite3
import unittest

from app.services.dividend_notification_events import (
    list_dividend_notification_events_after_id,
    reconcile_dividend_notification_events,
)


class HA12c3DividendEventSnapshotRefreshTests(unittest.TestCase):
    def db(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        c.executescript(
            """
            CREATE TABLE calendar_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                company_name TEXT,
                event_type TEXT NOT NULL,
                event_date TEXT NOT NULL,
                payment_date TEXT,
                amount_per_share REAL,
                currency TEXT,
                status TEXT,
                source TEXT,
                notes TEXT
            );
            CREATE TABLE dividend_notification_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_key TEXT NOT NULL UNIQUE,
                user_id INTEGER NOT NULL,
                event_type TEXT NOT NULL,
                ticker TEXT NOT NULL,
                company_name TEXT NOT NULL DEFAULT '',
                event_date TEXT NOT NULL,
                payment_date TEXT NOT NULL DEFAULT '',
                amount_per_share REAL,
                dividend_yield REAL,
                currency TEXT NOT NULL DEFAULT '',
                account_type TEXT NOT NULL DEFAULT '',
                shares REAL,
                expected_gross REAL,
                days_until INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );
            INSERT INTO calendar_events(
                ticker,company_name,event_type,event_date,payment_date,
                amount_per_share,currency,status,source,notes
            ) VALUES(
                'EAH','Esotiq Henderson','DYWIDENDA — PRAWO','2026-09-25','2026-12-17',
                3.0,'PLN','PLANOWANE','BANKIER','HA12c.3 regression'
            );
            """
        )
        return c

    @staticmethod
    def positions(shares):
        return [
            {
                "ticker": "EAH",
                "name": "Esotiq Henderson",
                "market": "GPW",
                "account_number": "54695441",
                "account_type": "ZWYKŁY",
                "shares": float(shares),
            }
        ]

    def test_existing_event_refreshes_shares_and_gross_without_new_id(self):
        c = self.db()
        first = reconcile_dividend_notification_events(
            c, user_id=1, today=date(2026, 9, 20), positions=self.positions(880)
        )
        before = list_dividend_notification_events_after_id(c, user_id=1)
        self.assertEqual(first["events_created"], 1)
        self.assertEqual(len(before), 1)
        self.assertEqual(before[0]["shares"], 880.0)
        self.assertEqual(before[0]["expected_gross"], 2640.0)
        event_id = before[0]["id"]
        event_key = before[0]["event_key"]
        created_at = before[0]["created_at"]

        second = reconcile_dividend_notification_events(
            c, user_id=1, today=date(2026, 9, 21), positions=self.positions(450)
        )
        after = list_dividend_notification_events_after_id(c, user_id=1)

        self.assertEqual(second["events_created"], 0)
        self.assertEqual(len(after), 1)
        self.assertEqual(after[0]["id"], event_id)
        self.assertEqual(after[0]["event_key"], event_key)
        self.assertEqual(after[0]["created_at"], created_at)
        self.assertEqual(after[0]["shares"], 450.0)
        self.assertEqual(after[0]["expected_gross"], 1350.0)
        self.assertEqual(after[0]["days_until"], 4)


if __name__ == "__main__":
    unittest.main()
