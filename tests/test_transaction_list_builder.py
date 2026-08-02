from __future__ import annotations

import sqlite3
import unittest

from app.api.internal import InwestorAPI
from app.database.db import init_schema


class TransactionListBuilderTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        init_schema(self.connection)
        self.connection.execute(
            "INSERT INTO instruments(ticker,ticker_full,name,market,currency) VALUES('ABC','ABC.PL','ABC SA','GPW','PLN')"
        )
        self.connection.executemany(
            """
            INSERT INTO trades(
                xtb_id,trade_time,side,ticker,quantity,price,
                amount,fee,account_number,account_type,source_file,comment
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            [
                ("T1", "2026-01-01T10:00:00", "BUY", "ABC", 10.0, 100.0, -1000.0, 2.0, "ACC-1", "ZWYKŁY", "report.csv", ""),
                ("T2", "2026-02-01T10:00:00", "SELL", "ABC", 5.0, 130.0, 650.0, 1.5, "ACC-1", "ZWYKŁY", "report.csv", "częściowa sprzedaż"),
                ("T3", "2026-03-01T10:00:00", "BUY", "XYZ", 4.0, 50.0, -200.0, 0.5, "ACC-2", "IKE", "report2.csv", ""),
            ],
        )
        self.connection.commit()

    def tearDown(self):
        self.connection.close()

    def test_builds_summary_and_enriched_items(self):
        report = InwestorAPI(connection=self.connection).transaction_list()
        self.assertEqual(report["total"], 3)
        self.assertEqual(report["summary"]["buy_count"], 2)
        self.assertEqual(report["summary"]["sell_count"], 1)
        self.assertEqual(report["summary"]["quantity_total"], 19.0)
        self.assertEqual(report["summary"]["turnover_total"], 1850.0)
        self.assertEqual(report["summary"]["fees_total"], 4.0)
        self.assertEqual(report["items"][0]["xtb_id"], "T3")
        self.assertEqual(report["items"][1]["name"], "ABC SA")
        self.assertEqual(report["items"][1]["currency"], "PLN")

    def test_filters_and_paginates(self):
        api = InwestorAPI(connection=self.connection)
        filtered = api.transaction_list(
            account_number="ACC-1",
            ticker="abc",
            side="BUY",
            date_from="2026-01-01",
            date_to="2026-01-31T23:59:59",
            limit=10,
            offset=0,
        )
        paged = api.transaction_list(limit=1, offset=1)
        self.assertEqual(filtered["total"], 1)
        self.assertEqual(filtered["items"][0]["xtb_id"], "T1")
        self.assertEqual(paged["total"], 3)
        self.assertEqual(len(paged["items"]), 1)
        self.assertEqual(paged["items"][0]["xtb_id"], "T2")

    def test_empty_history(self):
        empty = sqlite3.connect(":memory:")
        empty.row_factory = sqlite3.Row
        init_schema(empty)
        try:
            report = InwestorAPI(connection=empty).transaction_list()
        finally:
            empty.close()
        self.assertEqual(report["total"], 0)
        self.assertEqual(report["summary"]["buy_count"], 0)
        self.assertEqual(report["items"], [])
