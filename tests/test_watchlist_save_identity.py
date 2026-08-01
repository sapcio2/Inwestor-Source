from __future__ import annotations

import sqlite3
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from app.core.services.watchlist_service import WatchlistService
from app.database.db import init_schema


class WatchlistSaveIdentityTests(unittest.TestCase):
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
                ticker,name,market,currency,notes,enabled
            )
            VALUES('BDX','Budimex','GPW','PLN','gpw-note',1)
            """
        )
        connection.execute(
            """
            INSERT INTO watchlist(
                ticker,name,market,currency,notes,enabled
            )
            VALUES(
                'BDX','Becton Dickinson','USA','USD',
                'usa-note',1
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

    def _row(self, market, ticker="BDX"):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        try:
            return connection.execute(
                """
                SELECT *
                FROM watchlist
                WHERE market=? AND ticker=?
                """,
                (market, ticker),
            ).fetchone()
        finally:
            connection.close()

    def test_update_changes_only_exact_identity(self):
        item = self.service.save_item_by_identity(
            original_market="USA",
            original_ticker="BDX",
            ticker="BDX",
            name="Becton Dickinson updated",
            market="USA",
            currency="USD",
            notes="usa-updated",
            enabled=False,
        )

        self.assertEqual(item.market, "USA")
        self.assertEqual(item.name, "Becton Dickinson updated")

        gpw = self._row("GPW")
        usa = self._row("USA")

        self.assertEqual(gpw["name"], "Budimex")
        self.assertEqual(gpw["notes"], "gpw-note")
        self.assertEqual(usa["name"], "Becton Dickinson updated")
        self.assertEqual(usa["notes"], "usa-updated")
        self.assertEqual(usa["enabled"], 0)

    def test_insert_allows_same_ticker_on_new_market(self):
        item = self.service.save_item_by_identity(
            ticker="BDX",
            name="Example Xetra",
            market="XETRA",
            currency="EUR",
        )

        self.assertEqual(item.market, "XETRA")
        self.assertEqual(self._row("XETRA")["name"], "Example Xetra")

    def test_insert_rejects_duplicate_identity(self):
        with self.assertRaisesRegex(
            ValueError,
            "USA:BDX.*już istnieje",
        ):
            self.service.save_item_by_identity(
                ticker="BDX",
                name="Duplicate",
                market="USA",
                currency="USD",
            )

    def test_edit_can_move_identity_when_target_is_free(self):
        item = self.service.save_item_by_identity(
            original_market="USA",
            original_ticker="BDX",
            ticker="BDX",
            name="Becton Xetra",
            market="XETRA",
            currency="EUR",
        )

        self.assertEqual(item.market, "XETRA")
        self.assertIsNone(self._row("USA"))
        self.assertIsNotNone(self._row("XETRA"))

    def test_edit_rejects_move_to_existing_identity(self):
        with self.assertRaisesRegex(
            ValueError,
            "GPW:BDX.*już istnieje",
        ):
            self.service.save_item_by_identity(
                original_market="USA",
                original_ticker="BDX",
                ticker="BDX",
                name="Collision",
                market="GPW",
                currency="PLN",
            )

        self.assertEqual(
            self._row("USA")["name"],
            "Becton Dickinson",
        )

    def test_edit_missing_original_identity_is_safe(self):
        with self.assertRaisesRegex(
            RuntimeError,
            "Nie znaleziono edytowanej pozycji",
        ):
            self.service.save_item_by_identity(
                original_market="XETRA",
                original_ticker="MISSING",
                ticker="MISSING",
                name="Missing",
                market="XETRA",
                currency="EUR",
            )

    def test_validation_rejects_empty_market_and_ticker(self):
        with self.assertRaisesRegex(ValueError, "Ticker"):
            self.service.save_item_by_identity(
                ticker="",
                name="",
                market="GPW",
                currency="PLN",
            )

        with self.assertRaisesRegex(ValueError, "Rynek"):
            self.service.save_item_by_identity(
                ticker="ABC",
                name="ABC",
                market="",
                currency="PLN",
            )


if __name__ == "__main__":
    unittest.main()
