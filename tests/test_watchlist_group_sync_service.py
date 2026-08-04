import sqlite3
import unittest

from app.core.services.watchlist_group_sync_service import (
    STATUS_ADD,
    STATUS_UNCHANGED,
    STATUS_UPDATE,
    WatchlistGroupSyncService,
)
from app.data.watchlist_groups.models import (
    GroupCompany,
    GroupDefinition,
)


def create_connection():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE watchlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            name TEXT NOT NULL DEFAULT '',
            market TEXT NOT NULL DEFAULT '',
            currency TEXT NOT NULL DEFAULT '',
            group_name TEXT NOT NULL DEFAULT '',
            sector TEXT NOT NULL DEFAULT '',
            buy1 REAL,
            buy2 REAL,
            buy3 REAL,
            fair_value REAL,
            fair_value_source TEXT NOT NULL DEFAULT '',
            stop_loss REAL,
            take_profit REAL,
            target_weight REAL,
            notes TEXT NOT NULL DEFAULT '',
            enabled INTEGER NOT NULL DEFAULT 1,
            UNIQUE(market, ticker)
        )
        """
    )
    return connection


def insert_existing(connection, **overrides):
    data = {
        "ticker": "ALE",
        "name": "Allegro",
        "market": "GPW",
        "currency": "PLN",
        "group_name": "WIG20",
        "sector": "Consumer Cyclical",
    }
    data.update(overrides)

    connection.execute(
        """
        INSERT INTO watchlist(
            ticker,
            name,
            market,
            currency,
            group_name,
            sector
        )
        VALUES(
            :ticker,
            :name,
            :market,
            :currency,
            :group_name,
            :sector
        )
        """,
        data,
    )


class WatchlistGroupSyncServiceTest(unittest.TestCase):
    def setUp(self):
        self.connection = create_connection()
        self.service = WatchlistGroupSyncService(self.connection)
        self.definition = GroupDefinition(
            name="WIG20",
            companies=(
                GroupCompany("ALE", "Allegro", "GPW", "PLN"),
            ),
        )

    def tearDown(self):
        self.connection.close()

    def test_empty_watchlist_reports_all_companies_as_add(self):
        definition = GroupDefinition(
            name="WIG20",
            companies=(
                GroupCompany("ALE", "Allegro", "GPW", "PLN"),
                GroupCompany("DNP", "Dino Polska", "GPW", "PLN"),
            ),
        )

        preview = self.service.preview_definition(definition)

        self.assertEqual(preview.total, 2)
        self.assertEqual(preview.added, 2)
        self.assertEqual(preview.updated, 0)
        self.assertEqual(preview.unchanged, 0)
        self.assertEqual(
            tuple(company.ticker for company in preview.to_add),
            ("ALE", "DNP"),
        )
        self.assertTrue(
            all(
                company.status == STATUS_ADD
                for company in preview.companies
            )
        )

    def test_matching_company_is_unchanged(self):
        insert_existing(self.connection)

        preview = self.service.preview_definition(self.definition)

        self.assertEqual(preview.added, 0)
        self.assertEqual(preview.updated, 0)
        self.assertEqual(preview.unchanged, 1)
        self.assertEqual(preview.companies[0].status, STATUS_UNCHANGED)
        self.assertEqual(preview.companies[0].changed_fields, ())

    def test_different_group_is_reported_as_update(self):
        insert_existing(
            self.connection,
            group_name="Moja grupa",
        )

        preview = self.service.preview_definition(self.definition)

        self.assertEqual(preview.updated, 1)
        self.assertEqual(preview.companies[0].status, STATUS_UPDATE)
        self.assertEqual(
            preview.companies[0].changed_fields,
            ("group_name",),
        )

    def test_missing_catalog_fields_are_reported_as_update(self):
        insert_existing(
            self.connection,
            name="",
            market="",
            currency="",
            sector="",
            group_name="Inna grupa",
        )

        preview = self.service.preview_definition(self.definition)

        self.assertEqual(preview.updated, 1)
        self.assertEqual(
            preview.companies[0].changed_fields,
            ("name", "market", "currency", "sector", "group_name"),
        )

    def test_missing_sector_is_reported_as_update(self):
        insert_existing(
            self.connection,
            sector="",
        )

        preview = self.service.preview_definition(self.definition)

        self.assertEqual(preview.updated, 1)
        self.assertEqual(
            preview.companies[0].changed_fields,
            ("sector",),
        )

    def test_non_empty_custom_catalog_fields_are_preserved(self):
        insert_existing(
            self.connection,
            name="Moja nazwa",
            market="GPW",
            currency="EUR",
            sector="Mój sektor",
            group_name="WIG20",
        )

        preview = self.service.preview_definition(self.definition)

        self.assertEqual(preview.updated, 0)
        self.assertEqual(preview.unchanged, 1)
        self.assertEqual(preview.companies[0].status, STATUS_UNCHANGED)

    def test_unrelated_watchlist_rows_do_not_affect_preview(self):
        insert_existing(
            self.connection,
            ticker="XYZ",
            name="Poza grupą",
            group_name="Inna grupa",
        )

        preview = self.service.preview_definition(self.definition)

        self.assertEqual(preview.total, 1)
        self.assertEqual(preview.added, 1)
        self.assertEqual(preview.updated, 0)
        self.assertEqual(preview.unchanged, 0)

    def test_ticker_comparison_is_case_insensitive(self):
        insert_existing(
            self.connection,
            ticker="ale",
        )

        preview = self.service.preview_definition(self.definition)

        self.assertEqual(preview.added, 0)
        self.assertEqual(preview.unchanged, 1)
        self.assertEqual(preview.companies[0].ticker, "ALE")

    def test_preview_does_not_modify_database(self):
        insert_existing(
            self.connection,
            name="",
            market="",
            currency="",
            sector="",
            group_name="Stara grupa",
        )
        before = tuple(
            self.connection.execute(
                """
                SELECT ticker, name, market, currency, group_name, sector
                FROM watchlist
                ORDER BY ticker
                """
            ).fetchall()
        )

        self.service.preview_definition(self.definition)

        after = tuple(
            self.connection.execute(
                """
                SELECT ticker, name, market, currency, group_name, sector
                FROM watchlist
                ORDER BY ticker
                """
            ).fetchall()
        )

        self.assertEqual(
            [tuple(row) for row in after],
            [tuple(row) for row in before],
        )

    def test_preview_group_uses_registry_definition(self):
        preview = self.service.preview_group("wig20")

        self.assertEqual(preview.group_name, "WIG20")
        self.assertEqual(preview.total, 20)
        self.assertEqual(preview.added, 20)

    def test_result_helpers_return_status_groups(self):
        insert_existing(self.connection)

        definition = GroupDefinition(
            name="WIG20",
            companies=(
                GroupCompany("ALE", "Allegro", "GPW", "PLN"),
                GroupCompany("DNP", "Dino Polska", "GPW", "PLN"),
            ),
        )

        preview = self.service.preview_definition(definition)

        self.assertEqual(
            tuple(company.ticker for company in preview.already_present),
            ("ALE",),
        )
        self.assertEqual(
            tuple(company.ticker for company in preview.to_add),
            ("DNP",),
        )
        self.assertEqual(preview.to_update, ())

    def test_preview_uses_market_and_ticker_identity(self):
        insert_existing(
            self.connection,
            ticker="ABC",
            market="USA",
            currency="USD",
            group_name="USA",
        )
        definition = GroupDefinition(
            name="mWIG40",
            companies=(GroupCompany("ABC", "GPW ABC", "GPW", "PLN"),),
        )

        preview = self.service.preview_definition(definition)

        self.assertEqual(preview.added, 1)
        self.assertEqual(preview.updated, 0)


    def test_blank_market_legacy_row_is_reported_as_update(self):
        insert_existing(
            self.connection,
            market="",
            name="",
            currency="",
            sector="",
            group_name="Stara grupa",
        )

        preview = self.service.preview_definition(self.definition)

        self.assertEqual(preview.added, 0)
        self.assertEqual(preview.updated, 1)
        self.assertIn("market", preview.companies[0].changed_fields)
        self.assertIn("group_name", preview.companies[0].changed_fields)


if __name__ == "__main__":
    unittest.main()
