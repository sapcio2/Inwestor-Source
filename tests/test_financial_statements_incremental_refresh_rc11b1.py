import sqlite3
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from app.backend.financial_statements import refresh_financial_statements_incremental


class ReportCenterFinancialIncrementalRefreshRC11B1Tests(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.row_factory = sqlite3.Row
        self.c.executescript(
            """
            CREATE TABLE calendar_events(
                id INTEGER PRIMARY KEY,
                ticker TEXT,
                event_date TEXT,
                event_type TEXT
            );
            CREATE TABLE market_intelligence_universe(
                id INTEGER PRIMARY KEY,
                market TEXT,
                ticker TEXT,
                name TEXT,
                provider_ticker TEXT,
                currency TEXT,
                enabled INTEGER DEFAULT 1,
                favorite INTEGER DEFAULT 0
            );
            CREATE TABLE financial_statement_sync_history(
                id INTEGER PRIMARY KEY,
                market TEXT,
                ticker TEXT,
                provider TEXT,
                status TEXT,
                fetched_count INTEGER,
                saved_count INTEGER,
                skipped_count INTEGER,
                error TEXT,
                started_at TEXT,
                finished_at TEXT
            );
            """
        )
        self.c.execute(
            """
            INSERT INTO market_intelligence_universe(
                market,ticker,name,provider_ticker,currency,enabled,favorite
            ) VALUES('GPW','DNP','Dino','DNP.PL','PLN',1,1)
            """
        )
        self.c.commit()

    def tearDown(self):
        self.c.close()

    def add_recent_report(self):
        self.c.execute(
            """
            INSERT INTO calendar_events(ticker,event_date,event_type)
            VALUES('DNP',date('now','-2 days'),'RAPORT — WYNIKI')
            """
        )
        self.c.commit()

    def test_recent_report_is_refreshed_even_when_coverage_is_not_missing(self):
        self.add_recent_report()
        result_item = {
            "market": "GPW", "ticker": "DNP", "provider": "FAKE",
            "fetched_count": 10, "saved_count": 1, "skipped_count": 9,
            "status": "OK", "error": "",
        }
        with patch(
            "app.backend.financial_statements.import_financial_statements_for_target",
            return_value=result_item,
        ) as mocked:
            result = refresh_financial_statements_incremental(
                self.c, provider=object(), lookback_days=21, skip_recent_hours=20,
            )
        self.assertEqual(result["processed"], 1)
        self.assertEqual(result["saved_count"], 1)
        mocked.assert_called_once()
        self.assertEqual(mocked.call_args.kwargs["ticker"], "DNP")

    def test_old_report_is_not_refreshed(self):
        self.c.execute(
            """
            INSERT INTO calendar_events(ticker,event_date,event_type)
            VALUES('DNP',date('now','-40 days'),'RAPORT — WYNIKI')
            """
        )
        self.c.commit()
        with patch(
            "app.backend.financial_statements.import_financial_statements_for_target"
        ) as mocked:
            result = refresh_financial_statements_incremental(
                self.c, provider=object(), lookback_days=21,
            )
        self.assertEqual(result["eligible_targets"], 0)
        self.assertEqual(result["processed"], 0)
        mocked.assert_not_called()

    def test_recent_successful_check_obeys_cooldown(self):
        self.add_recent_report()
        now = datetime.now(timezone.utc).isoformat()
        self.c.execute(
            """
            INSERT INTO financial_statement_sync_history(
                market,ticker,provider,status,fetched_count,saved_count,
                skipped_count,error,started_at,finished_at
            ) VALUES('GPW','DNP','FAKE','OK',10,0,10,'',?,?)
            """,
            (now, now),
        )
        self.c.commit()
        with patch(
            "app.backend.financial_statements.import_financial_statements_for_target"
        ) as mocked:
            result = refresh_financial_statements_incremental(
                self.c, provider=object(), skip_recent_hours=20,
            )
        self.assertEqual(result["recently_checked"], 1)
        self.assertEqual(result["processed"], 0)
        mocked.assert_not_called()

    def test_non_report_calendar_event_is_ignored(self):
        self.c.execute(
            """
            INSERT INTO calendar_events(ticker,event_date,event_type)
            VALUES('DNP',date('now','-1 day'),'DYWIDENDA')
            """
        )
        self.c.commit()
        with patch(
            "app.backend.financial_statements.import_financial_statements_for_target"
        ) as mocked:
            result = refresh_financial_statements_incremental(
                self.c, provider=object(),
            )
        self.assertEqual(result["eligible_targets"], 0)
        mocked.assert_not_called()


if __name__ == "__main__":
    unittest.main()
