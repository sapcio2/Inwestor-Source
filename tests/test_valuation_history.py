from __future__ import annotations

import json
import sqlite3
import unittest

from app.database.db import init_schema
from app.decision.valuation_engine import valuation_history


class ValuationHistoryTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        init_schema(self.conn)

    def tearDown(self):
        self.conn.close()

    def _insert_snapshot(
        self,
        *,
        created_at: str,
        ticker: str = "ABC",
        source: str | None = None,
        valuation_json: str | None = None,
    ) -> None:
        if valuation_json is None:
            data = {
                "ticker": ticker,
                "name": f"{ticker} SA",
                "source": source,
            }
            if source is None:
                data.pop("source")
            valuation_json = json.dumps(data)

        self.conn.execute(
            """
            INSERT INTO valuation_snapshots(
                created_at,
                ticker,
                company_name,
                current_price,
                currency,
                conservative_value,
                base_value,
                optimistic_value,
                fair_value,
                margin_of_safety_pct,
                upside_pct,
                confidence,
                rating,
                valuation_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                created_at,
                ticker,
                f"{ticker} SA",
                20.0,
                "PLN",
                25.0,
                25.0,
                25.0,
                25.0,
                20.0,
                25.0,
                70,
                "ATRAKCYJNA WYCENA",
                valuation_json,
            ),
        )
        self.conn.commit()

    def test_reads_manual_source_from_valuation_json(self):
        self._insert_snapshot(
            created_at="2026-07-30T10:00:00",
            source="MANUAL",
        )

        rows = valuation_history(self.conn, "abc")

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["ticker"], "ABC")
        self.assertEqual(rows[0]["source"], "MANUAL")

    def test_old_snapshot_defaults_to_valuation_engine(self):
        self._insert_snapshot(
            created_at="2026-07-30T10:00:00",
            source=None,
        )

        rows = valuation_history(self.conn, "ABC")

        self.assertEqual(
            rows[0]["source"],
            "VALUATION_ENGINE",
        )

    def test_invalid_json_uses_safe_default(self):
        self._insert_snapshot(
            created_at="2026-07-30T10:00:00",
            valuation_json="{invalid",
        )

        rows = valuation_history(self.conn, "ABC")

        self.assertEqual(
            rows[0]["source"],
            "VALUATION_ENGINE",
        )

    def test_history_is_sorted_newest_first(self):
        self._insert_snapshot(created_at="2026-07-28T10:00:00")
        self._insert_snapshot(created_at="2026-07-30T10:00:00")
        self._insert_snapshot(created_at="2026-07-29T10:00:00")

        rows = valuation_history(self.conn, "ABC")

        self.assertEqual(
            [row["created_at"] for row in rows],
            [
                "2026-07-30T10:00:00",
                "2026-07-29T10:00:00",
                "2026-07-28T10:00:00",
            ],
        )

    def test_limit_is_respected(self):
        self._insert_snapshot(created_at="2026-07-28T10:00:00")
        self._insert_snapshot(created_at="2026-07-29T10:00:00")
        self._insert_snapshot(created_at="2026-07-30T10:00:00")

        rows = valuation_history(
            self.conn,
            ticker="ABC",
            limit=2,
        )

        self.assertEqual(len(rows), 2)

    def test_empty_history_returns_empty_list(self):
        self.assertEqual(
            valuation_history(self.conn, "ABC"),
            [],
        )


if __name__ == "__main__":
    unittest.main()
