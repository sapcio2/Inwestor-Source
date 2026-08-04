import sqlite3
import unittest

from app.core.services.watchlist_group_importer import (
    WatchlistGroupImporter,
)
from app.data.watchlist_groups import (
    get_group,
    get_group_names,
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
        "group_name": "Kółka",
        "sector": "Consumer Cyclical",
        "buy1": 44.0,
        "buy2": 42.0,
        "buy3": 38.0,
        "fair_value": 48.0,
        "fair_value_source": "MANUAL",
        "stop_loss": 35.0,
        "take_profit": 50.0,
        "target_weight": 8.0,
        "notes": "Nie nadpisuj",
        "enabled": 0,
    }
    data.update(overrides)

    connection.execute(
        """
        INSERT INTO watchlist(
            ticker, name, market, currency, group_name, sector,
            buy1, buy2, buy3, fair_value, fair_value_source,
            stop_loss, take_profit, target_weight, notes, enabled
        )
        VALUES(
            :ticker, :name, :market, :currency, :group_name, :sector,
            :buy1, :buy2, :buy3, :fair_value, :fair_value_source,
            :stop_loss, :take_profit, :target_weight, :notes, :enabled
        )
        """,
        data,
    )


class WatchlistGroupRegistryTest(unittest.TestCase):
    def test_registry_contains_main_gpw_groups(self):
        self.assertEqual(
            get_group_names(),
            (
                "Dividend",
                "mWIG40",
                "NASDAQ100",
                "S&P500",
                "sWIG80",
                "Technology",
                "WIG20",
            ),
        )
        self.assertEqual(get_group("wig20").name, "WIG20")
        self.assertEqual(len(get_group("WIG20").companies), 20)
        self.assertEqual(get_group("mwig40").name, "mWIG40")
        self.assertEqual(len(get_group("MWIG40").companies), 40)
        self.assertEqual(get_group("swig80").name, "sWIG80")
        self.assertEqual(len(get_group("SWIG80").companies), 80)

    def test_registry_contains_dividend_group(self):
        definition = get_group("dividend")

        self.assertEqual(definition.name, "Dividend")
        self.assertEqual(len(definition.companies), 20)
        self.assertEqual(
            definition.companies[0],
            GroupCompany(
                "JNJ",
                "Johnson & Johnson",
                "USA",
                "USD",
            ),
        )
        self.assertTrue(
            all(
                company.market == "USA"
                and company.currency == "USD"
                for company in definition.companies
            )
        )

    def test_registry_contains_nasdaq100_group(self):
        definition = get_group("nasdaq100")
        tickers = tuple(
            company.ticker
            for company in definition.companies
        )

        self.assertEqual(definition.name, "NASDAQ100")
        self.assertEqual(len(definition.companies), 103)
        self.assertEqual(len(set(tickers)), 103)
        self.assertIn("ALAB", tickers)
        self.assertIn("CRWV", tickers)
        self.assertIn("NBIS", tickers)
        self.assertIn("RKLB", tickers)
        self.assertIn("SNDK", tickers)
        self.assertIn("SPCX", tickers)
        self.assertIn("TER", tickers)
        self.assertNotIn("CHTR", tickers)
        self.assertNotIn("CTSH", tickers)
        self.assertNotIn("INSM", tickers)
        self.assertNotIn("TEAM", tickers)
        self.assertNotIn("VRSK", tickers)
        self.assertNotIn("ZS", tickers)
        self.assertTrue(
            all(
                company.market == "USA"
                and company.currency == "USD"
                for company in definition.companies
            )
        )

    def test_registry_contains_sp500_group(self):
        definition = get_group("s&p500")
        tickers = tuple(
            company.ticker
            for company in definition.companies
        )

        self.assertEqual(definition.name, "S&P500")
        self.assertEqual(len(definition.companies), 503)
        self.assertEqual(len(set(tickers)), 503)
        self.assertIn("BRK.B", tickers)
        self.assertIn("BF.B", tickers)
        self.assertTrue(
            all(
                company.market == "USA"
                and company.currency == "USD"
                for company in definition.companies
            )
        )

    def test_registry_contains_technology_group(self):
        definition = get_group("technology")

        self.assertEqual(definition.name, "Technology")
        self.assertEqual(len(definition.companies), 20)
        self.assertEqual(
            definition.companies[0],
            GroupCompany("AAPL", "Apple", "USA", "USD"),
        )
        self.assertTrue(
            all(
                company.market == "USA"
                and company.currency == "USD"
                for company in definition.companies
            )
        )

    def test_unknown_group_raises_clear_error(self):
        with self.assertRaisesRegex(ValueError, "Nieznana grupa"):
            get_group("BRAK")


class WatchlistGroupImporterTest(unittest.TestCase):
    def setUp(self):
        self.connection = create_connection()
        self.importer = WatchlistGroupImporter(self.connection)
        self.definition = GroupDefinition(
            name="WIG20",
            companies=(
                GroupCompany("ALE", "Allegro", "GPW", "PLN"),
            ),
        )

    def tearDown(self):
        self.connection.close()

    def test_adds_missing_company(self):
        result = self.importer.import_definition(self.definition)

        row = self.connection.execute(
            "SELECT * FROM watchlist WHERE ticker = 'ALE'"
        ).fetchone()

        self.assertEqual(result.added, 1)
        self.assertEqual(result.updated, 0)
        self.assertEqual(result.skipped, 0)
        self.assertEqual(row["name"], "Allegro")
        self.assertEqual(row["market"], "GPW")
        self.assertEqual(row["currency"], "PLN")
        self.assertEqual(row["group_name"], "WIG20")
        self.assertEqual(row["sector"], "Consumer Cyclical")
        self.assertEqual(row["enabled"], 1)

    def test_imports_sector_from_company_catalog(self):
        definition = GroupDefinition(
            name="Technology",
            companies=(
                GroupCompany("AAPL", "Apple", "USA", "USD"),
            ),
        )

        result = self.importer.import_definition(definition)

        row = self.connection.execute(
            "SELECT * FROM watchlist WHERE ticker = 'AAPL'"
        ).fetchone()

        self.assertEqual(result.added, 1)
        self.assertEqual(row["sector"], "Technology")

    def test_existing_company_keeps_investor_settings(self):
        insert_existing(self.connection)

        result = self.importer.import_definition(self.definition)

        row = self.connection.execute(
            "SELECT * FROM watchlist WHERE ticker = 'ALE'"
        ).fetchone()

        self.assertEqual(result.added, 0)
        self.assertEqual(result.updated, 1)
        self.assertEqual(result.skipped, 0)
        self.assertEqual(row["group_name"], "WIG20")
        self.assertEqual(row["buy1"], 44.0)
        self.assertEqual(row["buy2"], 42.0)
        self.assertEqual(row["buy3"], 38.0)
        self.assertEqual(row["fair_value"], 48.0)
        self.assertEqual(row["fair_value_source"], "MANUAL")
        self.assertEqual(row["stop_loss"], 35.0)
        self.assertEqual(row["take_profit"], 50.0)
        self.assertEqual(row["target_weight"], 8.0)
        self.assertEqual(row["notes"], "Nie nadpisuj")
        self.assertEqual(row["enabled"], 0)

    def test_fills_only_missing_catalog_fields(self):
        insert_existing(
            self.connection,
            name="",
            market="",
            currency="",
            sector="",
        )

        self.importer.import_definition(self.definition)

        row = self.connection.execute(
            "SELECT * FROM watchlist WHERE ticker = 'ALE'"
        ).fetchone()

        self.assertEqual(row["name"], "Allegro")
        self.assertEqual(row["market"], "GPW")
        self.assertEqual(row["currency"], "PLN")
        self.assertEqual(row["sector"], "Consumer Cyclical")

    def test_does_not_replace_existing_catalog_fields(self):
        insert_existing(
            self.connection,
            name="Moja nazwa",
            market="GPW",
            currency="EUR",
            sector="Mój sektor",
        )

        self.importer.import_definition(self.definition)

        row = self.connection.execute(
            "SELECT * FROM watchlist WHERE ticker = 'ALE'"
        ).fetchone()

        self.assertEqual(row["name"], "Moja nazwa")
        self.assertEqual(row["market"], "GPW")
        self.assertEqual(row["currency"], "EUR")
        self.assertEqual(row["sector"], "Mój sektor")
        self.assertEqual(row["group_name"], "WIG20")

    def test_skips_already_matching_company(self):
        insert_existing(
            self.connection,
            group_name="WIG20",
        )

        result = self.importer.import_definition(self.definition)

        self.assertEqual(result.added, 0)
        self.assertEqual(result.updated, 0)
        self.assertEqual(result.skipped, 1)

    def test_total_contains_all_processed_companies(self):
        insert_existing(self.connection)
        insert_existing(
            self.connection,
            ticker="DNP",
            name="Dino Polska",
            group_name="WIG20",
            sector="Consumer Defensive",
        )

        definition = GroupDefinition(
            name="WIG20",
            companies=(
                GroupCompany("ALR", "Alior Bank", "GPW", "PLN"),
                GroupCompany("ALE", "Allegro", "GPW", "PLN"),
                GroupCompany("DNP", "Dino Polska", "GPW", "PLN"),
            ),
        )

        result = self.importer.import_definition(definition)

        self.assertEqual(result.total, 3)
        self.assertEqual(result.added, 1)
        self.assertEqual(result.updated, 1)
        self.assertEqual(result.skipped, 1)

    def test_importer_does_not_commit_transaction(self):
        self.importer.import_definition(self.definition)

        self.connection.rollback()

        row = self.connection.execute(
            "SELECT * FROM watchlist WHERE ticker = 'ALE'"
        ).fetchone()

        self.assertIsNone(row)

    def test_import_uses_market_and_ticker_identity(self):
        self.connection.execute(
            """
            INSERT INTO watchlist(
                ticker, name, market, currency, group_name, sector
            ) VALUES('ABC', 'USA ABC', 'USA', 'USD', 'USA', '')
            """
        )
        definition = GroupDefinition(
            name="mWIG40",
            companies=(GroupCompany("ABC", "GPW ABC", "GPW", "PLN"),),
        )

        result = self.importer.import_definition(definition)
        rows = self.connection.execute(
            """
            SELECT market, ticker FROM watchlist
            WHERE ticker = 'ABC' ORDER BY market
            """
        ).fetchall()

        self.assertEqual(result.added, 1)
        self.assertEqual([tuple(row) for row in rows],
                         [("GPW", "ABC"), ("USA", "ABC")])


    def test_blank_market_legacy_row_is_migrated_and_updated(self):
        insert_existing(
            self.connection,
            market="",
            name="",
            currency="",
            sector="",
            group_name="Stara grupa",
        )

        result = self.importer.import_definition(self.definition)

        rows = self.connection.execute(
            """
            SELECT ticker, name, market, currency, group_name, sector
            FROM watchlist
            WHERE ticker = 'ALE'
            """
        ).fetchall()

        self.assertEqual(result.updated, 1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["market"], "GPW")
        self.assertEqual(rows[0]["name"], "Allegro")
        self.assertEqual(rows[0]["currency"], "PLN")
        self.assertEqual(rows[0]["group_name"], "WIG20")


if __name__ == "__main__":
    unittest.main()
