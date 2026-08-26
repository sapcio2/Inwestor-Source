import sqlite3
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

from app.core.services.watchlist_service import WatchlistService
from app.database.migrations import migrate, TARGET_SCHEMA_VERSION


class WatchlistServiceTest(unittest.TestCase):

    def test_get_item_maps_watchlist_row(self):
        service = WatchlistService()

        row = {
            "id": 1,
            "ticker": "ABC",
            "name": "ABC SA",
            "market": "GPW",
            "currency": "PLN",
            "group_name": "WIG20",
            "sector": "Handel",
            "index_name": "WIG20",
            "current_price": 101.25,
            "quote_time": "2026-07-26T12:00:00",
            "buy1": 95.0,
            "buy2": 90.0,
            "buy3": 85.0,
            "fair_value": 120.0,
            "fair_value_source": "valuation_engine",
            "margin_of_safety_pct": 18.75,
            "upside_pct": 22.50,
            "valuation_confidence": 82,
            "valuation_rating": "ATRAKCYJNA",
            "valuation_created_at": "2026-07-26T10:30:00",
            "stop_loss": 80.0,
            "take_profit": 140.0,
            "target_weight": 5.0,
            "notes": "test",
            "enabled": 1,
        }

        with patch(
            "app.core.services.watchlist_service.signal",
            return_value="KUP1",
        ):
            item = service._row_to_item(row)

        self.assertEqual(item.ticker, "ABC")
        self.assertEqual(item.current_price, 101.25)
        self.assertEqual(item.signal, "KUP1")
        self.assertEqual(
            item.fair_value_source,
            "VALUATION_ENGINE",
        )
        self.assertEqual(
            item.margin_of_safety_pct,
            18.75,
        )
        self.assertEqual(item.upside_pct, 22.50)
        self.assertEqual(
            item.valuation_confidence,
            82,
        )
        self.assertEqual(
            item.valuation_rating,
            "ATRAKCYJNA",
        )
        self.assertEqual(
            item.valuation_created_at,
            "2026-07-26T10:30:00",
        )

        self.assertEqual(item.sector, "Handel")
        self.assertEqual(item.index_name, "WIG20")

    def test_latest_snapshot_overrides_watchlist_fair_value(self):
        service = WatchlistService()

        row = {
            "id": 1,
            "ticker": "ABC",
            "name": "ABC SA",
            "market": "GPW",
            "currency": "PLN",
            "group_name": "",
            "sector": "",
            "index_name": "",
            "current_price": 100.0,
            "quote_time": "",
            "buy1": None,
            "buy2": None,
            "buy3": None,
            "fair_value": 50.0,
            "fair_value_source": "MANUAL",
            "valuation_fair_value": 120.0,
            "valuation_json": (
                '{"source":"VALUATION_ENGINE"}'
            ),
            "margin_of_safety_pct": 16.67,
            "upside_pct": 20.0,
            "valuation_confidence": 82,
            "valuation_rating": "ATRAKCYJNA",
            "valuation_created_at": "2026-08-02T12:00:00",
            "stop_loss": None,
            "take_profit": None,
            "target_weight": None,
            "notes": "",
            "enabled": 1,
        }

        with patch(
            "app.core.services.watchlist_service.signal",
            return_value="CZEKAJ",
        ):
            item = service._row_to_item(row)

        self.assertEqual(item.fair_value, 120.0)
        self.assertEqual(
            item.fair_value_source,
            "VALUATION_ENGINE",
        )
        self.assertEqual(
            item.margin_of_safety_pct,
            16.67,
        )
        self.assertEqual(
            item.valuation_confidence,
            82,
        )

    def test_manual_snapshot_source_is_read_from_json(self):
        service = WatchlistService()

        row = {
            "id": 1,
            "ticker": "1AT",
            "name": "Atal",
            "market": "GPW",
            "currency": "PLN",
            "group_name": "",
            "sector": "",
            "index_name": "",
            "current_price": 56.0,
            "quote_time": "",
            "buy1": None,
            "buy2": None,
            "buy3": None,
            "fair_value": None,
            "fair_value_source": "",
            "valuation_fair_value": 71.71,
            "valuation_json": '{"source":"MANUAL"}',
            "margin_of_safety_pct": 21.91,
            "upside_pct": 28.05,
            "valuation_confidence": 70,
            "valuation_rating": "ATRAKCYJNA WYCENA",
            "valuation_created_at": "2026-07-31T21:00:38",
            "stop_loss": None,
            "take_profit": None,
            "target_weight": None,
            "notes": "",
            "enabled": 1,
        }

        with patch(
            "app.core.services.watchlist_service.signal",
            return_value="CZEKAJ",
        ):
            item = service._row_to_item(row)

        self.assertEqual(item.fair_value, 71.71)
        self.assertEqual(
            item.fair_value_source,
            "MANUAL",
        )

    def test_get_items_respects_enabled_only(self):
        service = WatchlistService()

        connection = MagicMock()

        row = {
            "id": 1,
            "ticker": "ABC",
            "name": "ABC SA",
            "market": "GPW",
            "currency": "PLN",
            "group_name": "",
            "sector": "",
            "index_name": "",
            "current_price": 100.0,
            "quote_time": "",
            "buy1": None,
            "buy2": None,
            "buy3": None,
            "fair_value": None,
            "fair_value_source": "",
            "margin_of_safety_pct": None,
            "upside_pct": None,
            "valuation_confidence": None,
            "valuation_rating": "",
            "valuation_created_at": "",
            "stop_loss": None,
            "take_profit": None,
            "target_weight": None,
            "notes": "",
            "enabled": 1,
        }

        connection.execute.return_value.fetchall.return_value = [row]

        with (
            patch(
                "app.core.services.watchlist_service.connect",
                return_value=connection,
            ),
            patch(
                "app.core.services.watchlist_service.signal",
                return_value="CZEKAJ",
            ),
        ):
            enabled_items = service.get_items()
            all_items = service.get_items(enabled_only=False)

        self.assertEqual(len(enabled_items), 1)
        self.assertEqual(len(all_items), 1)

        sql_enabled = connection.execute.call_args_list[0][0][0]
        sql_all = connection.execute.call_args_list[1][0][0]

        self.assertIn("WHERE w.enabled = 1", sql_enabled)
        self.assertNotIn("WHERE w.enabled = 1", sql_all)

        connection.close.assert_called()


    def test_get_item_uses_latest_valuation_snapshot(self):
        service = WatchlistService()

        connection = MagicMock()
        connection.execute.return_value.fetchone.return_value = None

        with patch(
            "app.core.services.watchlist_service.connect",
            return_value=connection,
        ):
            result = service.get_item(" abc ")

        self.assertIsNone(result)

        sql = connection.execute.call_args[0][0]
        parameters = connection.execute.call_args[0][1]

        self.assertIn(
            "LEFT JOIN valuation_snapshots v",
            sql,
        )
        self.assertIn(
            "v.fair_value AS valuation_fair_value",
            sql,
        )
        self.assertIn(
            "v.valuation_json AS valuation_json",
            sql,
        )
        self.assertIn(
            "ORDER BY vv.created_at DESC, vv.id DESC",
            sql,
        )
        self.assertIn("LIMIT 1", sql)
        self.assertEqual(parameters, ("ABC",))
        connection.close.assert_called_once_with()


    def test_get_intelligence_uses_active_items_by_default(self):
        service = WatchlistService()
        items = [
            SimpleNamespace(ticker="AAA"),
            SimpleNamespace(ticker="BBB"),
        ]
        expected_ranking = SimpleNamespace(
            insights=[],
            best_opportunity=None,
        )

        with (
            patch.object(
                service,
                "get_items",
                return_value=items,
            ) as get_items,
            patch(
                "app.core.services.watchlist_service."
                "watchlist_intelligence.rank_items",
                return_value=expected_ranking,
            ) as rank_items,
        ):
            result = service.get_intelligence()

        self.assertIs(result, expected_ranking)
        get_items.assert_called_once_with(
            enabled_only=True,
        )
        rank_items.assert_called_once_with(items)

    def test_get_intelligence_can_include_disabled_items(self):
        service = WatchlistService()
        items = [
            SimpleNamespace(ticker="AAA"),
        ]
        expected_ranking = SimpleNamespace(
            insights=[],
            best_opportunity=None,
        )

        with (
            patch.object(
                service,
                "get_items",
                return_value=items,
            ) as get_items,
            patch(
                "app.core.services.watchlist_service."
                "watchlist_intelligence.rank_items",
                return_value=expected_ranking,
            ) as rank_items,
        ):
            result = service.get_intelligence(
                enabled_only=False,
            )

        self.assertIs(result, expected_ranking)
        get_items.assert_called_once_with(
            enabled_only=False,
        )
        rank_items.assert_called_once_with(items)

    def test_get_intelligence_handles_empty_watchlist(self):
        service = WatchlistService()
        expected_ranking = SimpleNamespace(
            insights=[],
            best_opportunity=None,
            strongest_signal=None,
            average_score=0,
        )

        with (
            patch.object(
                service,
                "get_items",
                return_value=[],
            ),
            patch(
                "app.core.services.watchlist_service."
                "watchlist_intelligence.rank_items",
                return_value=expected_ranking,
            ) as rank_items,
        ):
            result = service.get_intelligence()

        self.assertIs(result, expected_ranking)
        rank_items.assert_called_once_with([])

    def test_get_best_opportunities_orders_items(self):
        service = WatchlistService()

        items = [
            SimpleNamespace(
                ticker="BBB",
                margin_of_safety_pct=20.0,
                valuation_confidence=70,
            ),
            SimpleNamespace(
                ticker="CCC",
                margin_of_safety_pct=35.0,
                valuation_confidence=60,
            ),
            SimpleNamespace(
                ticker="AAA",
                margin_of_safety_pct=20.0,
                valuation_confidence=90,
            ),
            SimpleNamespace(
                ticker="DDD",
                margin_of_safety_pct=20.0,
                valuation_confidence=90,
            ),
        ]

        with patch.object(
            service,
            "get_items",
            return_value=items,
        ) as get_items:
            result = service.get_best_opportunities(limit=3)

        self.assertEqual(
            [item.ticker for item in result],
            ["CCC", "AAA", "DDD"],
        )
        get_items.assert_called_once_with(enabled_only=True)

    def test_get_best_opportunities_skips_missing_valuations(self):
        service = WatchlistService()

        items = [
            SimpleNamespace(
                ticker="AAA",
                margin_of_safety_pct=None,
                valuation_confidence=95,
            ),
            SimpleNamespace(
                ticker="BBB",
                margin_of_safety_pct=12.5,
                valuation_confidence=None,
            ),
            SimpleNamespace(
                ticker="CCC",
                margin_of_safety_pct=8.0,
                valuation_confidence=80,
            ),
        ]

        with patch.object(
            service,
            "get_items",
            return_value=items,
        ) as get_items:
            result = service.get_best_opportunities()

        self.assertEqual(
            [item.ticker for item in result],
            ["BBB", "CCC"],
        )
        get_items.assert_called_once_with(enabled_only=True)

    def test_get_markets(self):
        service = WatchlistService()

        connection = MagicMock()
        connection.execute.return_value.fetchall.return_value = [
            {"market": "GPW"},
            {"market": "USA"},
            {"market": "XETRA"},
        ]

        with patch(
            "app.core.services.watchlist_service.connect",
            return_value=connection,
        ):
            result = service.get_markets()

        self.assertEqual(
            result,
            ["GPW", "USA", "XETRA"],
        )
        connection.execute.assert_called_once()
        connection.close.assert_called_once()

    def test_count_actionable_signals(self):
        service = WatchlistService()

        items = [
            SimpleNamespace(signal="KUP1"),
            SimpleNamespace(signal="KUP2"),
            SimpleNamespace(signal="CZEKAJ"),
            SimpleNamespace(signal="BRAK KURSU"),
            SimpleNamespace(signal="SPRZEDAJ"),
        ]

        with patch.object(
            service,
            "get_items",
            return_value=items,
        ) as get_items:
            result = service.count_actionable_signals()

        self.assertEqual(result, 3)
        get_items.assert_called_once_with(enabled_only=True)


    def test_get_currencies(self):
        service = WatchlistService()

        connection = MagicMock()
        connection.execute.return_value.fetchall.return_value = [
            {"currency": "PLN"},
            {"currency": "USD"},
        ]

        with patch(
            "app.core.services.watchlist_service.connect",
            return_value=connection,
        ):
            result = service.get_currencies()

        self.assertEqual(result, ["PLN", "USD"])
        connection.execute.assert_called_once()
        connection.close.assert_called_once()

    def test_available_groups(self):
        service = WatchlistService()

        with patch(
            "app.core.services.watchlist_service.get_group_names",
            return_value=("WIG20", "mWIG40"),
        ) as get_group_names:
            result = service.available_groups()

        self.assertEqual(result, ["WIG20", "mWIG40"])
        get_group_names.assert_called_once_with()

    def test_preview_group_sync_uses_sync_service(self):
        service = WatchlistService()
        connection = Mock()
        sync_service = Mock()
        expected_preview = Mock()

        sync_service.preview_group.return_value = expected_preview

        with (
            patch(
                "app.core.services.watchlist_service.connect",
                return_value=connection,
            ),
            patch(
                "app.core.services.watchlist_service."
                "WatchlistGroupSyncService",
                return_value=sync_service,
            ) as sync_service_class,
        ):
            result = service.preview_group_sync("WIG20")

        self.assertIs(result, expected_preview)
        sync_service_class.assert_called_once_with(connection)
        sync_service.preview_group.assert_called_once_with("WIG20")
        connection.close.assert_called_once_with()
        connection.commit.assert_not_called()
        connection.rollback.assert_not_called()

    def test_preview_group_sync_closes_connection_on_error(self):
        service = WatchlistService()
        connection = Mock()
        sync_service = Mock()

        sync_service.preview_group.side_effect = RuntimeError(
            "Błąd podglądu synchronizacji"
        )

        with (
            patch(
                "app.core.services.watchlist_service.connect",
                return_value=connection,
            ),
            patch(
                "app.core.services.watchlist_service."
                "WatchlistGroupSyncService",
                return_value=sync_service,
            ),
        ):
            with self.assertRaisesRegex(
                RuntimeError,
                "Błąd podglądu synchronizacji",
            ):
                service.preview_group_sync("WIG20")

        connection.close.assert_called_once_with()
        connection.commit.assert_not_called()
        connection.rollback.assert_not_called()

    def test_import_group_uses_one_transaction(self):
        service = WatchlistService()
        connection = MagicMock()
        expected_result = SimpleNamespace(
            group_name="WIG20",
            added=20,
            updated=0,
            skipped=0,
        )
        importer = MagicMock()
        importer.import_group.return_value = expected_result

        with (
            patch(
                "app.core.services.watchlist_service.connect",
                return_value=connection,
            ) as connect_mock,
            patch(
                "app.core.services.watchlist_service."
                "WatchlistGroupImporter",
                return_value=importer,
            ) as importer_class,
        ):
            result = service.import_group("WIG20")

        self.assertIs(result, expected_result)
        connect_mock.assert_called_once_with()
        importer_class.assert_called_once_with(connection)
        importer.import_group.assert_called_once_with("WIG20")
        connection.commit.assert_called_once_with()
        connection.rollback.assert_not_called()
        connection.close.assert_called_once_with()

    def test_import_group_rolls_back_on_error(self):
        service = WatchlistService()
        connection = MagicMock()
        importer = MagicMock()
        importer.import_group.side_effect = RuntimeError("Błąd importu")

        with (
            patch(
                "app.core.services.watchlist_service.connect",
                return_value=connection,
            ),
            patch(
                "app.core.services.watchlist_service."
                "WatchlistGroupImporter",
                return_value=importer,
            ),
        ):
            with self.assertRaisesRegex(
                RuntimeError,
                "Błąd importu",
            ):
                service.import_group("WIG20")

        connection.commit.assert_not_called()
        connection.rollback.assert_called_once_with()
        connection.close.assert_called_once_with()

    def test_get_available_filters(self):
        service = WatchlistService()

        with (
            patch.object(
                service,
                "get_markets",
                return_value=["GPW", "USA"],
            ),
            patch.object(
                service,
                "get_groups",
                return_value=["Dywidendowe", "Wzrostowe"],
            ),
            patch.object(
                service,
                "get_currencies",
                return_value=["PLN", "USD"],
            ),
            patch.object(
                service,
                "get_sectors",
                return_value=["Banki", "Handel"],
            ),
            patch.object(
                service,
                "get_indexes",
                return_value=["MWIG40", "WIG20"],
            ),
        ):
            result = service.get_available_filters()

        self.assertEqual(
            result,
            {
                "markets": ["GPW", "USA"],
                "groups": ["Dywidendowe", "Wzrostowe"],
                "currencies": ["PLN", "USD"],
                "sectors": ["Banki", "Handel"],
                "indexes": ["MWIG40", "WIG20"],
            },
        )


    def test_get_sectors(self):
        service = WatchlistService()

        connection = MagicMock()
        connection.execute.return_value.fetchall.return_value = [
            {"sector": "Banki"},
            {"sector": "Handel"},
        ]

        with patch(
            "app.core.services.watchlist_service.connect",
            return_value=connection,
        ):
            result = service.get_sectors()

        self.assertEqual(
            result,
            ["Banki", "Handel"],
        )
        connection.execute.assert_called_once()
        connection.close.assert_called_once()

    def test_get_indexes(self):
        service = WatchlistService()

        connection = MagicMock()
        connection.execute.return_value.fetchall.return_value = [
            {"index_name": "MWIG40"},
            {"index_name": "WIG20"},
        ]

        with patch(
            "app.core.services.watchlist_service.connect",
            return_value=connection,
        ):
            result = service.get_indexes()

        self.assertEqual(
            result,
            ["MWIG40", "WIG20"],
        )
        connection.execute.assert_called_once()
        connection.close.assert_called_once()

    def test_get_groups(self):
        service = WatchlistService()

        connection = MagicMock()
        connection.execute.return_value.fetchall.return_value = [
            {"group_name": "Dywidendowe"},
            {"group_name": "Wzrostowe"},
        ]

        with patch(
            "app.core.services.watchlist_service.connect",
            return_value=connection,
        ):
            result = service.get_groups()

        self.assertEqual(
            result,
            ["Dywidendowe", "Wzrostowe"],
        )
        connection.execute.assert_called_once()
        connection.close.assert_called_once()

    def test_migration_401_adds_watchlist_group_name(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row

        connection.executescript(
            """
            CREATE TABLE schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT ''
            );

            INSERT INTO schema_migrations(
                version,
                applied_at,
                description
            )
            VALUES(
                400,
                '2026-01-01T00:00:00',
                'Stan przed migracją 401'
            );

            CREATE TABLE watchlist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL DEFAULT '',
                market TEXT NOT NULL DEFAULT '',
                currency TEXT NOT NULL DEFAULT '',
                buy1 REAL,
                buy2 REAL,
                buy3 REAL,
                stop_loss REAL,
                take_profit REAL,
                target_weight REAL,
                notes TEXT NOT NULL DEFAULT '',
                enabled INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE automation_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE analytics_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE valuation_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE capital_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )

        try:
            result = migrate(connection)

            columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(watchlist)"
                ).fetchall()
            }

            version = connection.execute(
                """
                SELECT MAX(version) AS version
                FROM schema_migrations
                """
            ).fetchone()["version"]

            self.assertEqual(result, TARGET_SCHEMA_VERSION)
            self.assertEqual(version, TARGET_SCHEMA_VERSION)
            self.assertIn("group_name", columns)
        finally:
            connection.close()

    def test_migration_402_adds_fair_value_columns(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row

        connection.executescript(
            """
            CREATE TABLE schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT ''
            );

            INSERT INTO schema_migrations(
                version,
                applied_at,
                description
            )
            VALUES(
                401,
                '2026-01-01T00:00:00',
                'Stan przed migracją 402'
            );

            CREATE TABLE watchlist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL DEFAULT '',
                market TEXT NOT NULL DEFAULT '',
                currency TEXT NOT NULL DEFAULT '',
                buy1 REAL,
                buy2 REAL,
                buy3 REAL,
                stop_loss REAL,
                take_profit REAL,
                target_weight REAL,
                notes TEXT NOT NULL DEFAULT '',
                enabled INTEGER NOT NULL DEFAULT 1,
                group_name TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE automation_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE analytics_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE valuation_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE capital_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )

        try:
            result = migrate(connection)

            columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(watchlist)"
                ).fetchall()
            }

            self.assertEqual(result, TARGET_SCHEMA_VERSION)
            self.assertIn("fair_value", columns)
            self.assertIn("fair_value_source", columns)

        finally:
            connection.close()


    def test_migration_404_adds_watchlist_sector_and_index(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row

        connection.executescript(
            """
            CREATE TABLE schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT ''
            );

            INSERT INTO schema_migrations(
                version,
                applied_at,
                description
            )
            VALUES(
                403,
                '2026-01-01T00:00:00',
                'Stan przed migracją 404'
            );

            CREATE TABLE watchlist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL DEFAULT '',
                market TEXT NOT NULL DEFAULT '',
                currency TEXT NOT NULL DEFAULT '',
                buy1 REAL,
                buy2 REAL,
                buy3 REAL,
                stop_loss REAL,
                take_profit REAL,
                target_weight REAL,
                notes TEXT NOT NULL DEFAULT '',
                enabled INTEGER NOT NULL DEFAULT 1,
                group_name TEXT NOT NULL DEFAULT '',
                fair_value REAL,
                fair_value_source TEXT NOT NULL DEFAULT ''
            );

            INSERT INTO watchlist(
                ticker,
                name,
                market,
                currency
            )
            VALUES(
                'DNP',
                'Dino',
                'GPW',
                'PLN'
            );

            CREATE TABLE automation_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE analytics_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE valuation_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE capital_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )

        try:
            result = migrate(connection)

            columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(watchlist)"
                ).fetchall()
            }

            row = connection.execute(
                """
                SELECT sector, index_name
                FROM watchlist
                WHERE ticker = 'DNP'
                """
            ).fetchone()

            version = connection.execute(
                """
                SELECT MAX(version) AS version
                FROM schema_migrations
                """
            ).fetchone()["version"]

            self.assertEqual(result, TARGET_SCHEMA_VERSION)
            self.assertEqual(version, TARGET_SCHEMA_VERSION)
            self.assertEqual(TARGET_SCHEMA_VERSION, 408)

            self.assertIn("sector", columns)
            self.assertIn("index_name", columns)

            self.assertIsNotNone(row)
            self.assertEqual(row["sector"], "")
            self.assertEqual(row["index_name"], "")

        finally:
            connection.close()


    def test_migration_403_removes_quotes_instrument_foreign_key(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")

        connection.executescript(
            """
            CREATE TABLE schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT ''
            );

            INSERT INTO schema_migrations(
                version,
                applied_at,
                description
            )
            VALUES(
                402,
                '2026-01-01T00:00:00',
                'Stan przed migracją 403'
            );

            CREATE TABLE instruments (
                ticker TEXT PRIMARY KEY,
                ticker_full TEXT NOT NULL,
                name TEXT NOT NULL,
                market TEXT NOT NULL,
                currency TEXT NOT NULL
            );

            CREATE TABLE quotes (
                ticker TEXT PRIMARY KEY,
                quote_time TEXT NOT NULL,
                price REAL NOT NULL,
                currency TEXT NOT NULL,
                source TEXT NOT NULL,
                provider_ticker TEXT NOT NULL DEFAULT '',
                FOREIGN KEY(ticker) REFERENCES instruments(ticker)
            );

            CREATE TABLE watchlist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL DEFAULT '',
                market TEXT NOT NULL DEFAULT '',
                currency TEXT NOT NULL DEFAULT '',
                buy1 REAL,
                buy2 REAL,
                buy3 REAL,
                stop_loss REAL,
                take_profit REAL,
                target_weight REAL,
                notes TEXT NOT NULL DEFAULT '',
                enabled INTEGER NOT NULL DEFAULT 1,
                group_name TEXT NOT NULL DEFAULT '',
                fair_value REAL,
                fair_value_source TEXT NOT NULL DEFAULT ''
            );

            INSERT INTO instruments(
                ticker,
                ticker_full,
                name,
                market,
                currency
            )
            VALUES(
                'DNP',
                'DNP.PL',
                'Dino',
                'GPW',
                'PLN'
            );

            INSERT INTO quotes(
                ticker,
                provider_ticker,
                quote_time,
                price,
                currency,
                source
            )
            VALUES(
                'DNP',
                'DNP.WA',
                '2026-07-25T12:00:00',
                30.50,
                'PLN',
                'Test'
            );

            CREATE TABLE automation_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE analytics_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE valuation_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE capital_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )

        try:
            result = migrate(connection)

            foreign_keys = connection.execute(
                "PRAGMA foreign_key_list(quotes)"
            ).fetchall()

            preserved = connection.execute(
                """
                SELECT
                    ticker,
                    provider_ticker,
                    price,
                    currency,
                    source
                FROM quotes
                WHERE ticker = 'DNP'
                """
            ).fetchone()

            connection.execute(
                """
                INSERT INTO quotes(
                    ticker,
                    provider_ticker,
                    quote_time,
                    price,
                    currency,
                    source
                )
                VALUES(
                    'KGH',
                    'KGH.WA',
                    '2026-07-25T13:00:00',
                    100.0,
                    'PLN',
                    'Test Watchlist'
                )
                """
            )

            watchlist_quote = connection.execute(
                """
                SELECT ticker, provider_ticker, price
                FROM quotes
                WHERE ticker = 'KGH'
                """
            ).fetchone()

            self.assertEqual(result, TARGET_SCHEMA_VERSION)
            self.assertEqual(foreign_keys, [])

            self.assertIsNotNone(preserved)
            self.assertEqual(preserved["ticker"], "DNP")
            self.assertEqual(preserved["provider_ticker"], "DNP.WA")
            self.assertEqual(preserved["price"], 30.50)
            self.assertEqual(preserved["currency"], "PLN")
            self.assertEqual(preserved["source"], "Test")

            self.assertIsNotNone(watchlist_quote)
            self.assertEqual(watchlist_quote["ticker"], "KGH")
            self.assertEqual(
                watchlist_quote["provider_ticker"],
                "KGH.WA",
            )
            self.assertEqual(watchlist_quote["price"], 100.0)

        finally:
            connection.close()


    def test_row_to_item_defaults_missing_dividend_data(self):
        service = WatchlistService()

        row = {
            "id": 1,
            "ticker": "ABC",
            "name": "ABC SA",
            "market": "GPW",
            "currency": "PLN",
            "group_name": "",
            "sector": "",
            "index_name": "",
            "current_price": 100.0,
            "quote_time": "",
            "buy1": None,
            "buy2": None,
            "buy3": None,
            "fair_value": None,
            "fair_value_source": "",
            "margin_of_safety_pct": None,
            "upside_pct": None,
            "valuation_confidence": None,
            "valuation_rating": "",
            "valuation_created_at": "",
            "stop_loss": None,
            "take_profit": None,
            "target_weight": None,
            "notes": "",
            "enabled": 1,
        }

        with patch(
            "app.core.services.watchlist_service.signal",
            return_value="CZEKAJ",
        ):
            item = service._row_to_item(row)

        self.assertIsNone(item.dividend_yield)
        self.assertEqual(item.next_dividend_ex_date, "")
        self.assertEqual(item.next_dividend_payment_date, "")


if __name__ == "__main__":
    unittest.main()
