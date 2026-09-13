from __future__ import annotations
import unittest
from types import SimpleNamespace
from fastapi import HTTPException
from app.backend.routes.home_assistant import home_assistant_buy_signal_events

class FakeAPI:
    def __init__(self, source_user_id=2):
        self.source_user_id = source_user_id
        self.calls = []
    def home_assistant_source_user_id(self, reader_user_id):
        self.calls.append(("grant", reader_user_id))
        return self.source_user_id
    def buy_signal_events_after_id(self, *, user_id, after_id=0, limit=100):
        self.calls.append(("events_after", user_id, after_id, limit))
        rows = [
            {"id":13,"event_key":"k13","user_id":user_id,"market":"GPW","ticker":"AAA","name":"AAA SA","currency":"PLN","from_signal":"KUP 2","to_signal":"KUP 3","current_price":80.0,"quote_time":"2026-09-13T12:15:00","created_at":"2026-09-13T12:15:01"},
            {"id":12,"event_key":"k12","user_id":user_id,"market":"GPW","ticker":"AAA","name":"AAA SA","currency":"PLN","from_signal":"KUP 1","to_signal":"KUP 2","current_price":90.0,"quote_time":"2026-09-13T12:10:00","created_at":"2026-09-13T12:10:01"},
            {"id":11,"event_key":"k11","user_id":user_id,"market":"GPW","ticker":"AAA","name":"AAA SA","currency":"PLN","from_signal":"CZEKAJ","to_signal":"KUP 1","current_price":100.0,"quote_time":"2026-09-13T12:05:00","created_at":"2026-09-13T12:05:01"},
        ]
        rows = [row for row in rows if int(row["id"]) > int(after_id)]
        rows.sort(key=lambda row: int(row["id"]))
        return rows[:max(1, min(int(limit), 500))]

class HA9d1BuySignalEventsAPITests(unittest.TestCase):
    def test_incremental_feed_is_chronological_and_scoped(self):
        api=FakeAPI()
        r=home_assistant_buy_signal_events(identity=SimpleNamespace(user={"id":4}),api=api,after_id=11,limit=100)
        self.assertEqual(r["foundation"],"HA9d.1")
        self.assertTrue(r["read_only"])
        self.assertEqual((r["reader_user_id"],r["source_user_id"]),(4,2))
        self.assertEqual([x["id"] for x in r["events"]],[12,13])
        self.assertEqual(r["latest_event_id"],13)
        self.assertEqual(api.calls,[("grant",4),("events_after",2,11,100)])

    def test_after_id_prevents_replay(self):
        r=home_assistant_buy_signal_events(identity=SimpleNamespace(user={"id":4}),api=FakeAPI(),after_id=13,limit=100)
        self.assertEqual(r["events"],[])
        self.assertEqual(r["latest_event_id"],13)

    def test_limit(self):
        r=home_assistant_buy_signal_events(identity=SimpleNamespace(user={"id":4}),api=FakeAPI(),after_id=10,limit=1)
        self.assertEqual([x["id"] for x in r["events"]],[11])

    def test_missing_grant_is_forbidden(self):
        with self.assertRaises(HTTPException) as ctx:
            home_assistant_buy_signal_events(identity=SimpleNamespace(user={"id":4}),api=FakeAPI(None),after_id=0,limit=100)
        self.assertEqual(ctx.exception.status_code,403)

    def test_private_fields_not_projected(self):
        r=home_assistant_buy_signal_events(identity=SimpleNamespace(user={"id":4}),api=FakeAPI(),after_id=11,limit=100)
        forbidden={"user_id","buy1","buy2","buy3","stop_loss","take_profit","fair_value","target_weight","notes"}
        for event in r["events"]:
            self.assertFalse(forbidden.intersection(event))


    def test_service_sql_paging_handles_backlog_larger_than_500(self):
        import sqlite3
        from app.backend.buy_signal_history import list_buy_signal_events_after_id

        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        c.execute("""
            CREATE TABLE buy_signal_events(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_key TEXT NOT NULL UNIQUE,
                user_id INTEGER NOT NULL,
                market TEXT NOT NULL,
                ticker TEXT NOT NULL,
                name TEXT NOT NULL DEFAULT '',
                currency TEXT NOT NULL DEFAULT '',
                from_signal TEXT NOT NULL,
                to_signal TEXT NOT NULL,
                current_price REAL NOT NULL DEFAULT 0,
                quote_time TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
        for i in range(1, 701):
            c.execute(
                """INSERT INTO buy_signal_events(
                    id,event_key,user_id,market,ticker,name,currency,
                    from_signal,to_signal,current_price,quote_time,created_at
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                (i, f"k{i}", 2, "GPW", "AAA", "AAA SA", "PLN",
                 "KUP 1", "KUP 2", 90.0, f"q{i}", f"c{i}")
            )
        c.commit()

        rows = list_buy_signal_events_after_id(c, user_id=2, after_id=100, limit=100)
        self.assertEqual(len(rows), 100)
        self.assertEqual(rows[0]["id"], 101)
        self.assertEqual(rows[-1]["id"], 200)


if __name__ == "__main__":
    unittest.main()
