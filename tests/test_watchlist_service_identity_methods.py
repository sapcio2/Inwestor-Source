from __future__ import annotations

import sqlite3
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from app.core.services.watchlist_service import WatchlistService
from app.database.db import init_schema


class WatchlistServiceIdentityMethodsTests(unittest.TestCase):
    def setUp(self):
        handle = tempfile.NamedTemporaryFile(
            suffix=".db",
            delete=False,
        )
        handle.close()

        self.db_path = Path(handle.name)
        self.addCleanup(self.db_path.unlink, missing_ok=True)

        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        init_schema(connection)

        connection.execute(
            """
            INSERT INTO watchlist(
                ticker,
                name,
                market,
                currency,
                enabled
            ) VALUES('BDX', 'Budimex', 'GPW', 'PLN', 1)
            """
        )
        connection.execute(
            """
            INSERT INTO watchlist(
                ticker,
                name,
                market,
                currency,
                enabled
            ) VALUES(
                'BDX',
                'Becton Dickinson',
                'USA',
                'USD',
                1
            )
            """
        )
        connection.commit()
        connection.close()

        def fresh_connection():
            current = sqlite3.connect(self.db_path)
            current.row_factory = sqlite3.Row
            return current

        patcher = patch(
            "app.core.services.watchlist_service.connect",
            side_effect=fresh_connection,
        )
        patcher.start()
        self.addCleanup(patcher.stop)

        self.service = WatchlistService()

    def _rows(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        try:
            return connection.execute(
                """
                SELECT market, ticker, name, enabled
                FROM watchlist
                WHERE ticker='BDX'
                ORDER BY market
                """
            ).fetchall()
        finally:
            connection.close()

    def test_get_item_by_identity_returns_gpw_company(self):
        item = self.service.get_item_by_identity(
            market="gpw",
            ticker=" bdx ",
        )

        self.assertIsNotNone(item)
        self.assertEqual(item.market, "GPW")
        self.assertEqual(item.name, "Budimex")

    def test_get_item_by_identity_returns_usa_company(self):
        item = self.service.get_item_by_identity(
            market="USA",
            ticker="BDX",
        )

        self.assertIsNotNone(item)
        self.assertEqual(item.market, "USA")
        self.assertEqual(item.name, "Becton Dickinson")

    def test_get_item_by_identity_returns_none_for_missing_identity(self):
        self.assertIsNone(
            self.service.get_item_by_identity(
                market="XETRA",
                ticker="BDX",
            )
        )

    def test_get_item_by_identity_rejects_empty_identity(self):
        self.assertIsNone(
            self.service.get_item_by_identity(
                market="",
                ticker="BDX",
            )
        )
        self.assertIsNone(
            self.service.get_item_by_identity(
                market="GPW",
                ticker="",
            )
        )

    def test_disable_by_identity_changes_only_selected_market(self):
        self.assertTrue(
            self.service.disable_by_identity(
                market="USA",
                ticker="BDX",
            )
        )

        rows = {
            row["market"]: row["enabled"]
            for row in self._rows()
        }

        self.assertEqual(
            rows,
            {
                "GPW": 1,
                "USA": 0,
            },
        )

    def test_enable_by_identity_changes_only_selected_market(self):
        self.service.disable_by_identity(
            market="GPW",
            ticker="BDX",
        )

        self.assertTrue(
            self.service.enable_by_identity(
                market="GPW",
                ticker="BDX",
            )
        )

        rows = {
            row["market"]: row["enabled"]
            for row in self._rows()
        }

        self.assertEqual(
            rows,
            {
                "GPW": 1,
                "USA": 1,
            },
        )

    def test_delete_by_identity_removes_only_selected_market(self):
        self.assertTrue(
            self.service.delete_by_identity(
                market="GPW",
                ticker="BDX",
            )
        )

        rows = self._rows()

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["market"], "USA")

    def test_identity_mutations_return_false_for_missing_row(self):
        self.assertFalse(
            self.service.enable_by_identity(
                market="XETRA",
                ticker="BDX",
            )
        )
        self.assertFalse(
            self.service.disable_by_identity(
                market="XETRA",
                ticker="BDX",
            )
        )
        self.assertFalse(
            self.service.delete_by_identity(
                market="XETRA",
                ticker="BDX",
            )
        )

    def test_legacy_service_methods_remain_present(self):
        self.assertTrue(callable(self.service.get_item))
        self.assertTrue(callable(self.service.enable))
        self.assertTrue(callable(self.service.disable))
        self.assertTrue(callable(self.service.delete))


if __name__ == "__main__":
    unittest.main()
