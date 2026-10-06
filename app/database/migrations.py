from __future__ import annotations

from datetime import datetime
import sqlite3

TARGET_SCHEMA_VERSION = 409


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    return connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (table,),
    ).fetchone() is not None


def _columns(connection: sqlite3.Connection, table: str) -> set[str]:
    if not _table_exists(connection, table):
        return set()
    return {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}


def _bootstrap_migration_dependencies(connection: sqlite3.Connection) -> None:
    """Create only structural dependencies required by historical migrations.

    init_schema normally creates the base application schema before migrate(),
    but migration tests, recovery tools and very old installations can call the
    migrator with a partial database.  These CREATE IF NOT EXISTS statements are
    intentionally data-neutral and make that path deterministic.
    """
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS calendar_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_date TEXT NOT NULL DEFAULT '',
            ticker TEXT NOT NULL DEFAULT '',
            event_type TEXT NOT NULL DEFAULT '',
            title TEXT NOT NULL DEFAULT '',
            description TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS automation_settings (
            key TEXT PRIMARY KEY, value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS analytics_settings (
            key TEXT PRIMARY KEY, value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS valuation_settings (
            key TEXT PRIMARY KEY, value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS capital_settings (
            key TEXT PRIMARY KEY, value TEXT NOT NULL
        );
        """
    )



def _current_version(connection: sqlite3.Connection) -> int:
    connection.execute("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT ''
        )
    """)
    row = connection.execute(
        "SELECT COALESCE(MAX(version),0) AS version FROM schema_migrations"
    ).fetchone()
    return int((row["version"] if isinstance(row, sqlite3.Row) else row[0]) if row else 0)



def _ensure_multi_user_data_ownership(connection: sqlite3.Connection) -> None:
    """Idempotent ownership bootstrap compatible with empty/minimal databases."""
    if not _table_exists(connection, "auth_users"):
        return

    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS investment_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            broker TEXT NOT NULL DEFAULT 'XTB',
            account_number TEXT NOT NULL DEFAULT '',
            account_type TEXT NOT NULL DEFAULT '',
            label TEXT NOT NULL DEFAULT '',
            currency TEXT NOT NULL DEFAULT '',
            enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0,1)),
            created_at TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL DEFAULT '',
            FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE,
            UNIQUE(user_id, broker, account_number, account_type)
        );

        CREATE INDEX IF NOT EXISTS idx_investment_accounts_user
        ON investment_accounts(user_id, enabled, broker, account_number);
        """
    )

    ownership_tables = (
        ("trades", "trade_owners", "trade_id"),
        ("cash_operations", "cash_operation_owners", "cash_operation_id"),
        ("pending_orders", "pending_order_owners", "pending_order_id"),
        ("imports", "import_owners", "import_id"),
        ("alerts", "alert_owners", "alert_id"),
        ("calendar_events", "calendar_event_owners", "calendar_event_id"),
        ("purchase_plans", "purchase_plan_owners", "purchase_plan_id"),
        ("generated_reports", "generated_report_owners", "generated_report_id"),
        ("portfolio_simulations", "portfolio_simulation_owners", "portfolio_simulation_id"),
        ("decision_analyses", "decision_analysis_owners", "decision_analysis_id"),
        ("analytics_snapshots", "analytics_snapshot_owners", "analytics_snapshot_id"),
    )

    for parent_table, owner_table, owner_column in ownership_tables:
        if not _table_exists(connection, parent_table):
            continue
        connection.executescript(
            f"""
            CREATE TABLE IF NOT EXISTS {owner_table} (
                {owner_column} INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                FOREIGN KEY({owner_column}) REFERENCES {parent_table}(id) ON DELETE CASCADE,
                FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_{owner_table}_user
            ON {owner_table}(user_id, {owner_column});
            """
        )

    admin = connection.execute(
        """
        SELECT id FROM auth_users
        WHERE role='ADMIN'
        ORDER BY enabled DESC, id ASC
        LIMIT 1
        """
    ).fetchone()
    if admin is None:
        connection.commit()
        return

    admin_id = int(admin["id"] if isinstance(admin, sqlite3.Row) else admin[0])

    for parent_table, owner_table, owner_column in ownership_tables:
        if not _table_exists(connection, parent_table) or not _table_exists(connection, owner_table):
            continue
        connection.execute(
            f"INSERT OR IGNORE INTO {owner_table}({owner_column}, user_id) SELECT id, ? FROM {parent_table}",
            (admin_id,),
        )

    account_sources = [
        table
        for table in ("trades", "cash_operations", "pending_orders", "imports")
        if _table_exists(connection, table)
        and {"account_number", "account_type"}.issubset(_columns(connection, table))
    ]
    if account_sources:
        union_sql = " UNION ".join(
            f"SELECT DISTINCT account_number, account_type FROM {table}"
            for table in account_sources
        )
        connection.execute(
            f"""
            INSERT OR IGNORE INTO investment_accounts(
                user_id, broker, account_number, account_type,
                label, currency, enabled, created_at, updated_at
            )
            SELECT
                ?, 'XTB', x.account_number, x.account_type,
                CASE
                    WHEN TRIM(COALESCE(x.account_type,'')) <> '' THEN x.account_type
                    WHEN TRIM(COALESCE(x.account_number,'')) <> '' THEN x.account_number
                    ELSE 'Rachunek XTB'
                END,
                '', 1, datetime('now'), datetime('now')
            FROM ({union_sql}) x
            WHERE TRIM(COALESCE(x.account_number,'')) <> ''
               OR TRIM(COALESCE(x.account_type,'')) <> ''
            """,
            (admin_id,),
        )

    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS scanner_run_owners (
            scanner_run_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            PRIMARY KEY(scanner_run_id,user_id),
            FOREIGN KEY(scanner_run_id) REFERENCES scanner_runs(id) ON DELETE CASCADE,
            FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_scanner_run_owners_user
        ON scanner_run_owners(user_id,scanner_run_id);

        CREATE TABLE IF NOT EXISTS decision_snapshot_history_owners (
            snapshot_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
            PRIMARY KEY(snapshot_id,user_id),
            FOREIGN KEY(snapshot_id) REFERENCES decision_snapshot_history(id) ON DELETE CASCADE,
            FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_decision_snapshot_history_owners_user
        ON decision_snapshot_history_owners(user_id,snapshot_id);

        CREATE TABLE IF NOT EXISTS decision_recheck_history_owners (
            recheck_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
            PRIMARY KEY(recheck_id,user_id),
            FOREIGN KEY(recheck_id) REFERENCES decision_recheck_history(id) ON DELETE CASCADE,
            FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_decision_recheck_history_owners_user
        ON decision_recheck_history_owners(user_id,recheck_id);

        CREATE TABLE IF NOT EXISTS user_alert_settings (
            user_id INTEGER NOT NULL,
            key TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY(user_id, key),
            FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_user_alert_settings_user
        ON user_alert_settings(user_id, key);

        CREATE TABLE IF NOT EXISTS user_watchlist_settings (
            user_id INTEGER NOT NULL,
            watchlist_id INTEGER NOT NULL,
            enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0,1)),
            group_name TEXT NOT NULL DEFAULT '',
            buy1 REAL,
            buy2 REAL,
            buy3 REAL,
            fair_value REAL,
            fair_value_source TEXT NOT NULL DEFAULT '',
            stop_loss REAL,
            take_profit REAL,
            target_weight REAL,
            notes TEXT NOT NULL DEFAULT '',
            PRIMARY KEY(user_id, watchlist_id),
            FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE,
            FOREIGN KEY(watchlist_id) REFERENCES watchlist(id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_user_watchlist_settings_user
        ON user_watchlist_settings(user_id, enabled, watchlist_id);
        """
    )

    if _table_exists(connection, "watchlist"):
        connection.execute(
            """
            INSERT OR IGNORE INTO user_watchlist_settings(
                user_id, watchlist_id, enabled, group_name,
                buy1, buy2, buy3, fair_value, fair_value_source,
                stop_loss, take_profit, target_weight, notes
            )
            SELECT
                ?, id, enabled, COALESCE(group_name,''),
                buy1, buy2, buy3, fair_value, COALESCE(fair_value_source,''),
                stop_loss, take_profit, target_weight, COALESCE(notes,'')
            FROM watchlist
            """,
            (admin_id,),
        )

    if _table_exists(connection, "scanner_runs"):
        connection.execute(
            """
            INSERT OR IGNORE INTO scanner_run_owners(
                scanner_run_id,user_id
            )
            SELECT r.id,?
            FROM scanner_runs r
            WHERE NOT EXISTS (
                SELECT 1
                FROM scanner_run_owners o
                WHERE o.scanner_run_id=r.id
            )
            """,
            (admin_id,),
        )
    if _table_exists(connection, "decision_snapshot_history"):
        connection.execute(
            """
            INSERT OR IGNORE INTO decision_snapshot_history_owners(
                snapshot_id,user_id
            )
            SELECT h.id,?
            FROM decision_snapshot_history h
            WHERE NOT EXISTS (
                SELECT 1
                FROM decision_snapshot_history_owners o
                WHERE o.snapshot_id=h.id
            )
            """,
            (admin_id,),
        )
    if _table_exists(connection, "decision_recheck_history"):
        connection.execute(
            """
            INSERT OR IGNORE INTO decision_recheck_history_owners(
                recheck_id,user_id
            )
            SELECT h.id,?
            FROM decision_recheck_history h
            WHERE NOT EXISTS (
                SELECT 1
                FROM decision_recheck_history_owners o
                WHERE o.recheck_id=h.id
            )
            """,
            (admin_id,),
        )
    connection.commit()


def _ensure_buy_signal_history_tables(connection: sqlite3.Connection) -> None:
    """HA9b structural bootstrap without changing the canonical schema version."""
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS buy_signal_state (
            user_id INTEGER NOT NULL,
            market TEXT NOT NULL,
            ticker TEXT NOT NULL,
            signal TEXT NOT NULL,
            current_price REAL NOT NULL DEFAULT 0,
            quote_time TEXT NOT NULL DEFAULT '',
            observed_at TEXT NOT NULL,
            PRIMARY KEY(user_id, market, ticker),
            FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_buy_signal_state_user_signal
        ON buy_signal_state(user_id, signal, market, ticker);

        CREATE TABLE IF NOT EXISTS buy_signal_events (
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
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_buy_signal_events_user_created
        ON buy_signal_events(user_id, id DESC);
        CREATE INDEX IF NOT EXISTS idx_buy_signal_events_user_ticker
        ON buy_signal_events(user_id, market, ticker, id DESC);
        """
    )
    connection.commit()


def _ensure_system_alert_event_tables(connection: sqlite3.Connection) -> None:
    connection.executescript("""
    CREATE TABLE IF NOT EXISTS system_alert_state(user_id INTEGER PRIMARY KEY,overall TEXT NOT NULL,fingerprint TEXT NOT NULL,alerts_json TEXT NOT NULL DEFAULT '[]',observed_at TEXT NOT NULL,updated_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS system_alert_events(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,event_key TEXT NOT NULL UNIQUE,from_overall TEXT NOT NULL,to_overall TEXT NOT NULL,from_fingerprint TEXT NOT NULL,to_fingerprint TEXT NOT NULL,from_alerts_json TEXT NOT NULL DEFAULT '[]',to_alerts_json TEXT NOT NULL DEFAULT '[]',created_at TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS idx_system_alert_events_user_id ON system_alert_events(user_id,id);
    """)

def _ensure_report_notification_event_tables(connection: sqlite3.Connection) -> None:
    """HA10a structural bootstrap without changing the canonical schema version."""
    connection.executescript("""
        CREATE TABLE IF NOT EXISTS report_notification_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_key TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL,
            publication_id INTEGER NOT NULL,
            ticker TEXT NOT NULL,
            company_name TEXT NOT NULL DEFAULT '',
            event_date TEXT NOT NULL,
            published_at TEXT NOT NULL,
            title TEXT NOT NULL DEFAULT '',
            url TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_report_notification_events_user_id
        ON report_notification_events(user_id,id);
    """)
    connection.commit()


def _ensure_dividend_notification_event_tables(connection: sqlite3.Connection) -> None:
    connection.executescript("""
        CREATE TABLE IF NOT EXISTS dividend_notification_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT, event_key TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL, event_type TEXT NOT NULL, ticker TEXT NOT NULL,
            company_name TEXT NOT NULL DEFAULT '', event_date TEXT NOT NULL,
            payment_date TEXT NOT NULL DEFAULT '', amount_per_share REAL, dividend_yield REAL,
            currency TEXT NOT NULL DEFAULT '', account_type TEXT NOT NULL DEFAULT '',
            shares REAL, expected_gross REAL, days_until INTEGER NOT NULL, created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_dividend_notification_events_user_id
        ON dividend_notification_events(user_id,id);
    """)
    connection.commit()


def migrate(connection: sqlite3.Connection) -> int:
    current = _current_version(connection)
    _bootstrap_migration_dependencies(connection)

    migrations = {
        19: (
            "Centrum automatyzacji, historia zadań i kontrola jakości",
            """
            CREATE TABLE IF NOT EXISTS automation_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TEXT NOT NULL,
                finished_at TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'RUNNING',
                mode TEXT NOT NULL DEFAULT 'FULL',
                summary TEXT NOT NULL DEFAULT '',
                duration_seconds REAL NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS automation_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id INTEGER NOT NULL,
                task_name TEXT NOT NULL,
                started_at TEXT NOT NULL,
                finished_at TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'RUNNING',
                processed_count INTEGER NOT NULL DEFAULT 0,
                message TEXT NOT NULL DEFAULT '',
                error TEXT NOT NULL DEFAULT '',
                duration_seconds REAL NOT NULL DEFAULT 0,
                FOREIGN KEY(run_id) REFERENCES automation_runs(id)
            );

            CREATE TABLE IF NOT EXISTS data_quality_issues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                detected_at TEXT NOT NULL,
                issue_key TEXT NOT NULL,
                severity TEXT NOT NULL,
                category TEXT NOT NULL,
                ticker TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'OPEN',
                resolved_at TEXT NOT NULL DEFAULT '',
                UNIQUE(issue_key)
            );

            CREATE TABLE IF NOT EXISTS automation_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_automation_runs_started
            ON automation_runs(started_at);

            CREATE INDEX IF NOT EXISTS idx_automation_tasks_run
            ON automation_tasks(run_id,started_at);

            CREATE INDEX IF NOT EXISTS idx_quality_status_severity
            ON data_quality_issues(status,severity,detected_at);
            """
        ),
        20: (
            "Inwestor 2.0: ustawienia IKE i ustawienia interfejsu",
            """
            CREATE TABLE IF NOT EXISTS ike_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
,
        25: (
            "Inwestor 2.5: stan wtyczek i historia zadań rdzenia",
            """
            CREATE TABLE IF NOT EXISTS core_task_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                task_name TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                started_at TEXT NOT NULL DEFAULT '',
                finished_at TEXT NOT NULL DEFAULT '',
                error TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS plugin_settings (
                plugin_id TEXT PRIMARY KEY,
                enabled INTEGER NOT NULL DEFAULT 1,
                settings_json TEXT NOT NULL DEFAULT '{}',
                updated_at TEXT NOT NULL DEFAULT ''
            );

            CREATE INDEX IF NOT EXISTS idx_core_task_history_created
            ON core_task_history(created_at);
            """
        )
,
        31: (
            "Inwestor 3.1: silnik analityczny i historia ocen",
            """
            CREATE TABLE IF NOT EXISTS analytics_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS analytics_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                portfolio_value_pln REAL NOT NULL DEFAULT 0,
                portfolio_gain_pln REAL NOT NULL DEFAULT 0,
                portfolio_score INTEGER NOT NULL DEFAULT 0,
                confidence INTEGER NOT NULL DEFAULT 0,
                position_count INTEGER NOT NULL DEFAULT 0,
                analysis_json TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_analytics_snapshots_created
            ON analytics_snapshots(created_at);
            """
        )
,
        32: (
            "Inwestor 3.2: plan działań i historia decyzji",
            """
            CREATE TABLE IF NOT EXISTS investor_decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                ticker TEXT NOT NULL,
                company_name TEXT NOT NULL DEFAULT '',
                action TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'PLANOWANA',
                planned_shares REAL NOT NULL DEFAULT 0,
                planned_price REAL NOT NULL DEFAULT 0,
                target_price REAL NOT NULL DEFAULT 0,
                stop_price REAL NOT NULL DEFAULT 0,
                execution_price REAL NOT NULL DEFAULT 0,
                execution_shares REAL NOT NULL DEFAULT 0,
                engine_score INTEGER NOT NULL DEFAULT 0,
                confidence INTEGER NOT NULL DEFAULT 0,
                reason TEXT NOT NULL DEFAULT '',
                note TEXT NOT NULL DEFAULT '',
                closing_note TEXT NOT NULL DEFAULT ''
            );

            CREATE INDEX IF NOT EXISTS idx_investor_decisions_ticker
            ON investor_decisions(ticker,created_at);

            CREATE INDEX IF NOT EXISTS idx_investor_decisions_status
            ON investor_decisions(status,created_at);
            """
        )
,
        33: (
            "Inwestor 3.3: wyniki portfela i benchmarki",
            """
            CREATE TABLE IF NOT EXISTS portfolio_performance_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                snapshot_time TEXT NOT NULL,
                snapshot_date TEXT NOT NULL UNIQUE,
                total_value_pln REAL NOT NULL DEFAULT 0,
                total_gain_pln REAL NOT NULL DEFAULT 0,
                position_count INTEGER NOT NULL DEFAULT 0,
                accounts_json TEXT NOT NULL DEFAULT '[]'
            );

            CREATE TABLE IF NOT EXISTS user_portfolio_performance_snapshots (\n                id INTEGER PRIMARY KEY AUTOINCREMENT,\n                user_id INTEGER NOT NULL,\n                snapshot_time TEXT NOT NULL,\n                snapshot_date TEXT NOT NULL,\n                total_value_pln REAL NOT NULL DEFAULT 0,\n                total_gain_pln REAL NOT NULL DEFAULT 0,\n                position_count INTEGER NOT NULL DEFAULT 0,\n                accounts_json TEXT NOT NULL DEFAULT '[]',\n                UNIQUE(user_id, snapshot_date),\n                FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE\n            );\n\n            CREATE INDEX IF NOT EXISTS idx_user_performance_snapshot_user_date\n                ON user_portfolio_performance_snapshots(user_id, snapshot_date);\n\n            CREATE TABLE IF NOT EXISTS benchmark_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                benchmark_name TEXT NOT NULL,
                provider_ticker TEXT NOT NULL,
                price_date TEXT NOT NULL,
                close_price REAL NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(benchmark_name,price_date)
            );

            CREATE INDEX IF NOT EXISTS idx_performance_snapshot_date
            ON portfolio_performance_snapshots(snapshot_date);

            CREATE INDEX IF NOT EXISTS idx_benchmark_name_date
            ON benchmark_history(benchmark_name,price_date);
            """
        )
,
        34: (
            "Inwestor 3.4: centrum wydarzeń i historia dywidend",
            """
            CREATE TABLE IF NOT EXISTS dividend_history_external (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                company_name TEXT NOT NULL DEFAULT '',
                ex_date TEXT NOT NULL,
                payment_date TEXT NOT NULL DEFAULT '',
                amount_per_share REAL NOT NULL DEFAULT 0,
                currency TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(ticker,ex_date,source)
            );

            CREATE TABLE IF NOT EXISTS event_refresh_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TEXT NOT NULL,
                finished_at TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL,
                ticker_count INTEGER NOT NULL DEFAULT 0,
                event_count INTEGER NOT NULL DEFAULT 0,
                dividend_count INTEGER NOT NULL DEFAULT 0,
                error_text TEXT NOT NULL DEFAULT ''
            );

            CREATE INDEX IF NOT EXISTS idx_external_dividend_ticker_date
            ON dividend_history_external(ticker,ex_date);

            CREATE INDEX IF NOT EXISTS idx_calendar_event_date_ticker
            ON calendar_events(event_date,ticker);
            """
        )
,
        35: (
            "Inwestor 3.5: wycena spółek i wartość godziwa",
            """
            CREATE TABLE IF NOT EXISTS valuation_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                ticker TEXT NOT NULL,
                company_name TEXT NOT NULL DEFAULT '',
                current_price REAL NOT NULL DEFAULT 0,
                currency TEXT NOT NULL DEFAULT '',
                conservative_value REAL NOT NULL DEFAULT 0,
                base_value REAL NOT NULL DEFAULT 0,
                optimistic_value REAL NOT NULL DEFAULT 0,
                fair_value REAL NOT NULL DEFAULT 0,
                margin_of_safety_pct REAL NOT NULL DEFAULT 0,
                upside_pct REAL NOT NULL DEFAULT 0,
                confidence INTEGER NOT NULL DEFAULT 0,
                rating TEXT NOT NULL DEFAULT '',
                valuation_json TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS valuation_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_valuation_snapshots_ticker_date
            ON valuation_snapshots(ticker,created_at);
            """
        )
,
        36: (
            "Inwestor 3.6: skuteczność strategii i błędy inwestora",
            """
            CREATE TABLE IF NOT EXISTS strategy_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                decision_count INTEGER NOT NULL DEFAULT 0,
                average_return REAL NOT NULL DEFAULT 0,
                success_rate REAL NOT NULL DEFAULT 0,
                report_json TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS investor_errors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                decision_id INTEGER,
                ticker TEXT NOT NULL DEFAULT '',
                error_type TEXT NOT NULL,
                severity INTEGER NOT NULL DEFAULT 3,
                description TEXT NOT NULL DEFAULT '',
                corrective_rule TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'AKTYWNY'
            );

            CREATE INDEX IF NOT EXISTS idx_strategy_reports_created
            ON strategy_reports(created_at);

            CREATE INDEX IF NOT EXISTS idx_investor_errors_status
            ON investor_errors(status,severity,created_at);
            """
        )
,
        37: (
            "Inwestor 3.7: zarządzanie kapitałem i wielkością pozycji",
            """
            CREATE TABLE IF NOT EXISTS capital_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS capital_plan_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                available_cash REAL NOT NULL DEFAULT 0,
                reserve_pln REAL NOT NULL DEFAULT 0,
                planned_pln REAL NOT NULL DEFAULT 0,
                remaining_pln REAL NOT NULL DEFAULT 0,
                portfolio_value_pln REAL NOT NULL DEFAULT 0,
                plan_json TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_capital_plan_created
            ON capital_plan_snapshots(created_at);
            """
        )
,
        38: (
            "Inwestor 3.8: inteligentna watchlista i ranking okazji",
            """
            CREATE TABLE IF NOT EXISTS opportunity_scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                instrument_count INTEGER NOT NULL DEFAULT 0,
                opportunities_now INTEGER NOT NULL DEFAULT 0,
                near_opportunities INTEGER NOT NULL DEFAULT 0,
                risk_count INTEGER NOT NULL DEFAULT 0,
                average_confidence INTEGER NOT NULL DEFAULT 0,
                scan_json TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_opportunity_scans_created
            ON opportunity_scans(created_at);
            """
        )
,
        39: (
            "Inwestor 3.9: inteligentny portfel i priorytety działań",
            """
            CREATE TABLE IF NOT EXISTS intelligent_portfolio_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                portfolio_value_pln REAL NOT NULL DEFAULT 0,
                portfolio_score INTEGER NOT NULL DEFAULT 0,
                confidence INTEGER NOT NULL DEFAULT 0,
                available_cash REAL NOT NULL DEFAULT 0,
                reserve_pln REAL NOT NULL DEFAULT 0,
                planned_pln REAL NOT NULL DEFAULT 0,
                plan_json TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_intelligent_plans_created
            ON intelligent_portfolio_plans(created_at);
            """
        )
,
        310: (
            "Inwestor 3.10: automatyczny doradca i daily briefing",
            """
            CREATE TABLE IF NOT EXISTS daily_briefings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                day_decision TEXT NOT NULL,
                portfolio_value_pln REAL NOT NULL DEFAULT 0,
                portfolio_score INTEGER NOT NULL DEFAULT 0,
                confidence INTEGER NOT NULL DEFAULT 0,
                available_cash REAL NOT NULL DEFAULT 0,
                reserve_pln REAL NOT NULL DEFAULT 0,
                planned_pln REAL NOT NULL DEFAULT 0,
                market_score INTEGER NOT NULL DEFAULT 0,
                briefing_json TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_daily_briefings_created
            ON daily_briefings(created_at);
            """
        ),
        400: (
            "Inwestor 4.0: zlecenia oczekujące i środki zablokowane",
            """
            CREATE TABLE IF NOT EXISTS pending_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                account_number TEXT NOT NULL DEFAULT '',
                account_type TEXT NOT NULL DEFAULT '',
                ticker TEXT NOT NULL DEFAULT '',
                side TEXT NOT NULL DEFAULT 'BUY',
                quantity REAL NOT NULL DEFAULT 0,
                limit_price REAL NOT NULL DEFAULT 0,
                reserved_amount REAL NOT NULL DEFAULT 0,
                currency TEXT NOT NULL DEFAULT 'PLN',
                status TEXT NOT NULL DEFAULT 'ACTIVE',
                source TEXT NOT NULL DEFAULT 'MANUAL',
                note TEXT NOT NULL DEFAULT ''
            );

            CREATE INDEX IF NOT EXISTS idx_pending_orders_status_account
            ON pending_orders(status,account_number);
            """
        ),
        401: (
            "Inwestor 4.0: grupowanie pozycji Watchlisty",
            """
            ALTER TABLE watchlist
            ADD COLUMN group_name TEXT NOT NULL DEFAULT '';
            """
        ),
        402: (
            "Inwestor 4.0: wartość godziwa Watchlisty",
            """
            ALTER TABLE watchlist
            ADD COLUMN fair_value REAL;

            ALTER TABLE watchlist
            ADD COLUMN fair_value_source TEXT NOT NULL DEFAULT '';
            """
        ),
        403: (
            "Inwestor 4.0: notowania niezależne od instrumentów portfela",
            """
            ALTER TABLE quotes
            RENAME TO quotes_legacy_403;

            CREATE TABLE quotes (
                ticker TEXT PRIMARY KEY,
                provider_ticker TEXT NOT NULL DEFAULT '',
                quote_time TEXT NOT NULL,
                price REAL NOT NULL,
                currency TEXT NOT NULL,
                source TEXT NOT NULL
            );

            INSERT INTO quotes(
                ticker,
                provider_ticker,
                quote_time,
                price,
                currency,
                source
            )
            SELECT
                ticker,
                provider_ticker,
                quote_time,
                price,
                currency,
                source
            FROM quotes_legacy_403;

            DROP TABLE quotes_legacy_403;
            """
        ),
        404: (
            "Inwestor 4.0: sektor i indeks pozycji Watchlisty",
            """
            ALTER TABLE watchlist
            ADD COLUMN sector TEXT NOT NULL DEFAULT '';

            ALTER TABLE watchlist
            ADD COLUMN index_name TEXT NOT NULL DEFAULT '';
            """
        ),
        405: (
            "Inwestor 4.0: wielorynkowa tożsamość wyników skanera",
            """
            ALTER TABLE scanner_results RENAME TO scanner_results_legacy_405;
            CREATE TABLE scanner_results (
                ticker TEXT NOT NULL, name TEXT NOT NULL, market TEXT NOT NULL,
                currency TEXT NOT NULL, provider_ticker TEXT NOT NULL,
                scan_time TEXT NOT NULL, price REAL NOT NULL, ema20 REAL NOT NULL,
                ema50 REAL NOT NULL, ema200 REAL NOT NULL, rsi REAL NOT NULL,
                macd REAL NOT NULL, macd_signal REAL NOT NULL, atr REAL NOT NULL,
                volume_ratio REAL NOT NULL, support REAL NOT NULL,
                resistance REAL NOT NULL, distance_support_pct REAL NOT NULL,
                upside_resistance_pct REAL NOT NULL, trend TEXT NOT NULL,
                score INTEGER NOT NULL, scan_signal TEXT NOT NULL,
                PRIMARY KEY(market, ticker)
            );
            INSERT INTO scanner_results SELECT
                ticker,name,UPPER(TRIM(market)),currency,provider_ticker,scan_time,
                price,ema20,ema50,ema200,rsi,macd,macd_signal,atr,volume_ratio,
                support,resistance,distance_support_pct,upside_resistance_pct,
                trend,score,scan_signal
            FROM scanner_results_legacy_405;
            DROP TABLE scanner_results_legacy_405;
            CREATE INDEX idx_scanner_results_ticker ON scanner_results(ticker);
            CREATE INDEX idx_scanner_results_score ON scanner_results(score DESC, market, ticker);
            """
        ),
        406: (
            "Inwestor 4.0: wielorynkowa tożsamość Watchlisty",
            """
            ALTER TABLE watchlist RENAME TO watchlist_legacy_406;

            CREATE TABLE watchlist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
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
                fair_value_source TEXT NOT NULL DEFAULT '',
                sector TEXT NOT NULL DEFAULT '',
                index_name TEXT NOT NULL DEFAULT '',
                UNIQUE(market, ticker)
            );

            INSERT INTO watchlist(
                id,
                ticker,
                name,
                market,
                currency,
                buy1,
                buy2,
                buy3,
                stop_loss,
                take_profit,
                target_weight,
                notes,
                enabled,
                group_name,
                fair_value,
                fair_value_source,
                sector,
                index_name
            )
            SELECT
                id,
                UPPER(TRIM(ticker)),
                name,
                UPPER(TRIM(market)),
                UPPER(TRIM(currency)),
                buy1,
                buy2,
                buy3,
                stop_loss,
                take_profit,
                target_weight,
                notes,
                enabled,
                group_name,
                fair_value,
                fair_value_source,
                sector,
                index_name
            FROM watchlist_legacy_406;

            DROP TABLE watchlist_legacy_406;

            CREATE INDEX idx_watchlist_ticker
            ON watchlist(ticker);

            CREATE INDEX idx_watchlist_enabled_market
            ON watchlist(enabled, market, ticker);
            """
        ),
        407: (
            "Inwestor 5.0: użytkownicy i sesje",
            """
            CREATE TABLE IF NOT EXISTS auth_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                display_name TEXT NOT NULL DEFAULT '',
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'USER'
                    CHECK(role IN ('ADMIN', 'USER', 'READONLY')),
                enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0, 1)),
                must_change_password INTEGER NOT NULL DEFAULT 1 CHECK(must_change_password IN (0, 1)),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                last_login_at TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS auth_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL,
                revoked_at TEXT NOT NULL DEFAULT '',
                client_name TEXT NOT NULL DEFAULT '',
                remote_address TEXT NOT NULL DEFAULT '',
                user_agent TEXT NOT NULL DEFAULT '',
                FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_auth_users_enabled_role
            ON auth_users(enabled, role, username);
            CREATE INDEX IF NOT EXISTS idx_auth_sessions_user_active
            ON auth_sessions(user_id, revoked_at, expires_at);
            CREATE INDEX IF NOT EXISTS idx_auth_sessions_expires
            ON auth_sessions(expires_at);
            """
        ),

        408: (
            "HA4: długowieczne tokeny API",
            """
            CREATE TABLE IF NOT EXISTS auth_api_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL DEFAULT '',
                token_hash TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL,
                last_used_at TEXT NOT NULL DEFAULT '',
                expires_at TEXT NOT NULL DEFAULT '',
                revoked_at TEXT NOT NULL DEFAULT '',
                FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_auth_api_tokens_user_active
            ON auth_api_tokens(user_id, revoked_at, id);
            CREATE INDEX IF NOT EXISTS idx_auth_api_tokens_hash
            ON auth_api_tokens(token_hash);
            """
        ),


        409: (
            "Financial Health: retained earnings and diluted average shares",
            "SELECT 1;"
        ),

    }

    for version in sorted(migrations):
        if version <= current:
            continue

        description, sql = migrations[version]

        if version == 409 and _table_exists(connection, "financial_statements"):
            cols = _columns(connection, "financial_statements")
            if "retained_earnings" not in cols:
                connection.execute("ALTER TABLE financial_statements ADD COLUMN retained_earnings REAL")
            if "weighted_average_shares_diluted" not in cols:
                connection.execute("ALTER TABLE financial_statements ADD COLUMN weighted_average_shares_diluted REAL")

        if version == 401:
            if not _table_exists(connection, "watchlist"):
                connection.execute(
                    """
                    CREATE TABLE watchlist (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        ticker TEXT NOT NULL,
                        name TEXT NOT NULL DEFAULT '',
                        market TEXT NOT NULL DEFAULT '',
                        currency TEXT NOT NULL DEFAULT '',
                        buy1 REAL, buy2 REAL, buy3 REAL,
                        stop_loss REAL, take_profit REAL, target_weight REAL,
                        notes TEXT NOT NULL DEFAULT '',
                        enabled INTEGER NOT NULL DEFAULT 1,
                        group_name TEXT NOT NULL DEFAULT ''
                    )
                    """
                )
            elif "group_name" not in _columns(connection, "watchlist"):
                connection.execute(
                    "ALTER TABLE watchlist ADD COLUMN group_name TEXT NOT NULL DEFAULT ''"
                )
        elif version == 402:
            if not _table_exists(connection, "watchlist"):
                connection.execute(
                    """
                    CREATE TABLE watchlist (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        ticker TEXT NOT NULL, name TEXT NOT NULL DEFAULT '',
                        market TEXT NOT NULL DEFAULT '', currency TEXT NOT NULL DEFAULT '',
                        buy1 REAL, buy2 REAL, buy3 REAL, stop_loss REAL,
                        take_profit REAL, target_weight REAL, notes TEXT NOT NULL DEFAULT '',
                        enabled INTEGER NOT NULL DEFAULT 1, group_name TEXT NOT NULL DEFAULT '',
                        fair_value REAL, fair_value_source TEXT NOT NULL DEFAULT ''
                    )
                    """
                )
            watchlist_columns = _columns(connection, "watchlist")

            if "fair_value" not in watchlist_columns:
                connection.execute(
                    "ALTER TABLE watchlist ADD COLUMN fair_value REAL"
                )

            if "fair_value_source" not in watchlist_columns:
                connection.execute(
                    "ALTER TABLE watchlist "
                    "ADD COLUMN fair_value_source TEXT NOT NULL DEFAULT ''"
                )
        elif version == 403:
            quotes_exists = connection.execute(
                """
                SELECT 1
                FROM sqlite_master
                WHERE type='table'
                  AND name='quotes'
                """
            ).fetchone()

            if quotes_exists:
                quote_columns = {
                    row[1]
                    for row in connection.execute(
                        "PRAGMA table_info(quotes)"
                    ).fetchall()
                }

                # Migration 403 must support every historical quotes schema,
                # including minimal test/legacy tables such as
                # quotes(ticker, price).  Read only columns that actually
                # exist and provide deterministic defaults for missing data.
                expressions = {
                    "ticker": "ticker" if "ticker" in quote_columns else "''",
                    "provider_ticker": (
                        "provider_ticker"
                        if "provider_ticker" in quote_columns
                        else "''"
                    ),
                    "quote_time": (
                        "quote_time" if "quote_time" in quote_columns else "''"
                    ),
                    "price": "price" if "price" in quote_columns else "0",
                    "currency": (
                        "currency" if "currency" in quote_columns else "''"
                    ),
                    "source": (
                        "source" if "source" in quote_columns else "'MIGRATION_403'"
                    ),
                }

                connection.execute(
                    "ALTER TABLE quotes RENAME TO quotes_legacy_403"
                )
                connection.execute(
                    """
                    CREATE TABLE quotes (
                        ticker TEXT PRIMARY KEY,
                        provider_ticker TEXT NOT NULL DEFAULT '',
                        quote_time TEXT NOT NULL DEFAULT '',
                        price REAL NOT NULL DEFAULT 0,
                        currency TEXT NOT NULL DEFAULT '',
                        source TEXT NOT NULL DEFAULT ''
                    )
                    """
                )

                # Empty/missing tickers cannot be represented safely as a
                # primary key and are ignored.  Existing duplicate tickers are
                # collapsed deterministically by INSERT OR REPLACE.
                connection.execute(
                    f"""
                    INSERT OR REPLACE INTO quotes(
                        ticker,
                        provider_ticker,
                        quote_time,
                        price,
                        currency,
                        source
                    )
                    SELECT
                        {expressions['ticker']},
                        {expressions['provider_ticker']},
                        {expressions['quote_time']},
                        {expressions['price']},
                        {expressions['currency']},
                        {expressions['source']}
                    FROM quotes_legacy_403
                    WHERE TRIM(COALESCE({expressions['ticker']}, '')) <> ''
                    """
                )
                connection.execute("DROP TABLE quotes_legacy_403")
            else:
                connection.execute(
                    """
                    CREATE TABLE quotes (
                        ticker TEXT PRIMARY KEY,
                        provider_ticker TEXT NOT NULL DEFAULT '',
                        quote_time TEXT NOT NULL DEFAULT '',
                        price REAL NOT NULL DEFAULT 0,
                        currency TEXT NOT NULL DEFAULT '',
                        source TEXT NOT NULL DEFAULT ''
                    )
                    """
                )
        elif version == 404:
            if not _table_exists(connection, "watchlist"):
                connection.execute(
                    """
                    CREATE TABLE watchlist (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        ticker TEXT NOT NULL, name TEXT NOT NULL DEFAULT '',
                        market TEXT NOT NULL DEFAULT '', currency TEXT NOT NULL DEFAULT '',
                        buy1 REAL, buy2 REAL, buy3 REAL, stop_loss REAL,
                        take_profit REAL, target_weight REAL, notes TEXT NOT NULL DEFAULT '',
                        enabled INTEGER NOT NULL DEFAULT 1, group_name TEXT NOT NULL DEFAULT '',
                        fair_value REAL, fair_value_source TEXT NOT NULL DEFAULT '',
                        sector TEXT NOT NULL DEFAULT '', index_name TEXT NOT NULL DEFAULT ''
                    )
                    """
                )
            else:
                columns = _columns(connection, "watchlist")
                if "sector" not in columns:
                    connection.execute(
                        "ALTER TABLE watchlist ADD COLUMN sector TEXT NOT NULL DEFAULT ''"
                    )
                if "index_name" not in columns:
                    connection.execute(
                        "ALTER TABLE watchlist ADD COLUMN index_name TEXT NOT NULL DEFAULT ''"
                    )
        elif version == 405:
            scanner_results_exists = connection.execute(
                """
                SELECT 1
                FROM sqlite_master
                WHERE type='table'
                  AND name='scanner_results'
                """
            ).fetchone()

            if scanner_results_exists:
                connection.executescript(sql)
        elif version == 406:
            watchlist_exists = connection.execute(
                """
                SELECT 1
                FROM sqlite_master
                WHERE type='table'
                  AND name='watchlist'
                """
            ).fetchone()

            if watchlist_exists:
                watchlist_columns = {
                    row[1]
                    for row in connection.execute(
                        "PRAGMA table_info(watchlist)"
                    ).fetchall()
                }

                # Historical and test databases may contain only a subset of
                # Watchlist columns.  Rebuild the table from the columns that
                # really exist and provide deterministic defaults for every
                # missing field instead of assuming the newest legacy schema.
                expressions = {
                    "id": "id" if "id" in watchlist_columns else "NULL",
                    "ticker": (
                        "UPPER(TRIM(ticker))"
                        if "ticker" in watchlist_columns
                        else "''"
                    ),
                    "name": "COALESCE(name, '')" if "name" in watchlist_columns else "''",
                    "market": (
                        "UPPER(TRIM(COALESCE(market, '')))"
                        if "market" in watchlist_columns
                        else "''"
                    ),
                    "currency": (
                        "UPPER(TRIM(COALESCE(currency, '')))"
                        if "currency" in watchlist_columns
                        else "''"
                    ),
                    "buy1": "buy1" if "buy1" in watchlist_columns else "NULL",
                    "buy2": "buy2" if "buy2" in watchlist_columns else "NULL",
                    "buy3": "buy3" if "buy3" in watchlist_columns else "NULL",
                    "stop_loss": (
                        "stop_loss" if "stop_loss" in watchlist_columns else "NULL"
                    ),
                    "take_profit": (
                        "take_profit" if "take_profit" in watchlist_columns else "NULL"
                    ),
                    "target_weight": (
                        "target_weight" if "target_weight" in watchlist_columns else "NULL"
                    ),
                    "notes": (
                        "COALESCE(notes, '')" if "notes" in watchlist_columns else "''"
                    ),
                    "enabled": (
                        "COALESCE(enabled, 1)" if "enabled" in watchlist_columns else "1"
                    ),
                    "group_name": (
                        "COALESCE(group_name, '')"
                        if "group_name" in watchlist_columns
                        else "''"
                    ),
                    "fair_value": (
                        "fair_value" if "fair_value" in watchlist_columns else "NULL"
                    ),
                    "fair_value_source": (
                        "COALESCE(fair_value_source, '')"
                        if "fair_value_source" in watchlist_columns
                        else "''"
                    ),
                    "sector": (
                        "COALESCE(sector, '')" if "sector" in watchlist_columns else "''"
                    ),
                    "index_name": (
                        "COALESCE(index_name, '')"
                        if "index_name" in watchlist_columns
                        else "''"
                    ),
                }

                connection.execute(
                    "ALTER TABLE watchlist RENAME TO watchlist_legacy_406"
                )
                connection.execute(
                    """
                    CREATE TABLE watchlist (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        ticker TEXT NOT NULL,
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
                        fair_value_source TEXT NOT NULL DEFAULT '',
                        sector TEXT NOT NULL DEFAULT '',
                        index_name TEXT NOT NULL DEFAULT '',
                        UNIQUE(market, ticker)
                    )
                    """
                )
                connection.execute(
                    f"""
                    INSERT OR REPLACE INTO watchlist(
                        id, ticker, name, market, currency,
                        buy1, buy2, buy3, stop_loss, take_profit,
                        target_weight, notes, enabled, group_name,
                        fair_value, fair_value_source, sector, index_name
                    )
                    SELECT
                        {expressions['id']},
                        {expressions['ticker']},
                        {expressions['name']},
                        {expressions['market']},
                        {expressions['currency']},
                        {expressions['buy1']},
                        {expressions['buy2']},
                        {expressions['buy3']},
                        {expressions['stop_loss']},
                        {expressions['take_profit']},
                        {expressions['target_weight']},
                        {expressions['notes']},
                        {expressions['enabled']},
                        {expressions['group_name']},
                        {expressions['fair_value']},
                        {expressions['fair_value_source']},
                        {expressions['sector']},
                        {expressions['index_name']}
                    FROM watchlist_legacy_406
                    WHERE TRIM(COALESCE({expressions['ticker']}, '')) <> ''
                    """
                )
                connection.execute("DROP TABLE watchlist_legacy_406")
                connection.execute(
                    "CREATE INDEX idx_watchlist_ticker ON watchlist(ticker)"
                )
                connection.execute(
                    """
                    CREATE INDEX idx_watchlist_enabled_market
                    ON watchlist(enabled, market, ticker)
                    """
                )
        else:
            connection.executescript(sql)

        connection.execute(
            """
            INSERT INTO schema_migrations(version,applied_at,description)
            VALUES(?,?,?)
            """,
            (
                version,
                datetime.now().isoformat(timespec="seconds"),
                description,
            ),
        )
        connection.commit()

    # RC1.14.0b FIX1: ownership foundation jako idempotentny bootstrap
    # zgodny z pustymi/minimalnymi bazami i schema_version=407.
    _ensure_multi_user_data_ownership(connection)

    # HA9b: durable buy-signal state/history without schema-version bump.
    _ensure_buy_signal_history_tables(connection)
    _ensure_report_notification_event_tables(connection)
    _ensure_dividend_notification_event_tables(connection)
    _ensure_system_alert_event_tables(connection)

    # S8a: private list for informational Order Book Viewer.
    connection.execute("CREATE TABLE IF NOT EXISTS order_book_watch(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,market TEXT NOT NULL DEFAULT 'GPW',ticker TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE,UNIQUE(user_id,market,ticker))")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_order_book_watch_user ON order_book_watch(user_id,market,ticker)")

    # RC1.6.0f Fix3: niezależne universum Market Intelligence.
    # Utworzenie tabeli nie może zależeć od obecności tabeli instruments,
    # ponieważ migrate() obsługuje również puste i minimalne bazy testowe.
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS market_intelligence_universe (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            market TEXT NOT NULL,
            ticker TEXT NOT NULL,
            name TEXT NOT NULL DEFAULT '',
            currency TEXT NOT NULL DEFAULT '',
            provider_ticker TEXT NOT NULL DEFAULT '',
            enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0,1)),
            favorite INTEGER NOT NULL DEFAULT 0 CHECK(favorite IN (0,1)),
            source TEXT NOT NULL DEFAULT 'MANUAL',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE(market, ticker)
        );
        CREATE INDEX IF NOT EXISTS idx_mi_universe_enabled
        ON market_intelligence_universe(enabled, market, ticker);
        CREATE INDEX IF NOT EXISTS idx_mi_universe_source
        ON market_intelligence_universe(source, market, ticker);
        """
    )

    if _table_exists(connection, "instruments"):
        instrument_columns = _columns(connection, "instruments")
        if "ticker" in instrument_columns:
            market_expr = (
                "COALESCE(NULLIF(TRIM(market), ''), 'GPW')"
                if "market" in instrument_columns
                else "'GPW'"
            )
            name_expr = "COALESCE(name, '')" if "name" in instrument_columns else "''"
            currency_expr = (
                "COALESCE(currency, '')" if "currency" in instrument_columns else "''"
            )
            provider_expr = (
                "COALESCE(ticker_full, '')"
                if "ticker_full" in instrument_columns
                else "''"
            )
            connection.execute(
                f"""
                INSERT OR IGNORE INTO market_intelligence_universe(
                    market, ticker, name, currency, provider_ticker,
                    enabled, favorite, source, created_at, updated_at
                )
                SELECT {market_expr}, UPPER(TRIM(ticker)),
                       {name_expr}, {currency_expr}, {provider_expr},
                       1, 0, 'INSTRUMENTS', datetime('now'), datetime('now')
                FROM instruments
                WHERE TRIM(COALESCE(ticker, '')) <> ''
                """
            )


    # RC1.7.0a: Financial Statements Foundation.
    # Tabela jest bootstrapowana niezależnie od historycznej wersji schematu,
    # aby świeże i częściowo zmigrowane bazy zachowały kompatybilność.
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS financial_statements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            market TEXT NOT NULL,
            ticker TEXT NOT NULL,
            period_end TEXT NOT NULL,
            period_type TEXT NOT NULL CHECK(period_type IN ('ANNUAL','QUARTERLY')),
            fiscal_year INTEGER,
            fiscal_quarter INTEGER,
            currency TEXT NOT NULL DEFAULT '',
            revenue REAL,
            ebitda REAL,
            ebit REAL,
            net_income REAL,
            eps REAL,
            operating_cash_flow REAL,
            free_cash_flow REAL,
            total_assets REAL,
            total_liabilities REAL,
            equity REAL,
            source TEXT NOT NULL DEFAULT 'MANUAL',
            reported_at TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE(market, ticker, period_end, period_type)
        );
        CREATE INDEX IF NOT EXISTS idx_financial_statements_instrument
        ON financial_statements(market, ticker, period_end DESC);
        CREATE INDEX IF NOT EXISTS idx_financial_statements_period
        ON financial_statements(period_type, period_end DESC);
        CREATE TABLE IF NOT EXISTS financial_statement_sync_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            market TEXT NOT NULL,
            ticker TEXT NOT NULL,
            provider TEXT NOT NULL,
            status TEXT NOT NULL,
            fetched_count INTEGER NOT NULL DEFAULT 0,
            saved_count INTEGER NOT NULL DEFAULT 0,
            skipped_count INTEGER NOT NULL DEFAULT 0,
            error TEXT NOT NULL DEFAULT '',
            started_at TEXT NOT NULL,
            finished_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_financial_statement_sync_history_target
        ON financial_statement_sync_history(market, ticker, id DESC);
        """
    )

    # RC1.7.0d: pola wymagane przez Financial Ratios Engine.
    _financial_statement_columns = set(_columns(connection, "financial_statements"))
    for _column_name, _column_type in (
        ("current_assets", "REAL"),
        ("current_liabilities", "REAL"),
        ("total_debt", "REAL"),
        ("cash_and_cash_equivalents", "REAL"),
        ("pretax_income", "REAL"),
        ("tax_expense", "REAL"),
    ):
        if _column_name not in _financial_statement_columns:
            connection.execute(
                f"ALTER TABLE financial_statements ADD COLUMN {_column_name} {_column_type}"
            )
            _financial_statement_columns.add(_column_name)

    # RC1.7.0h.4a.1: dodatkowe pola wymagane przez klasyczny
    # 8-variable Beneish model. Bootstrap jest idempotentny i zgodny
    # z obecnym schema_version=407.
    _financial_statement_columns = set(_columns(connection, "financial_statements"))
    for _column_name, _column_type in (
        ("accounts_receivable", "REAL"),
        ("gross_profit", "REAL"),
        ("property_plant_equipment", "REAL"),
        ("depreciation", "REAL"),
        ("sga_expense", "REAL"),
        ("income_from_continuing_operations", "REAL"),
        ("retained_earnings", "REAL"),
        ("weighted_average_shares_diluted", "REAL"),
    ):
        if _column_name not in _financial_statement_columns:
            connection.execute(
                f"ALTER TABLE financial_statements ADD COLUMN {_column_name} {_column_type}"
            )
            _financial_statement_columns.add(_column_name)

    # Bootstrap tabel ustawień także dla historycznych/minimalnych schematów,
    # w których schema_migrations może wskazywać nowszą wersję mimo braku tabel.
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS automation_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS analytics_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS valuation_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS capital_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        """
    )

    defaults = {
        "auto_import_xtb": "1",
        "auto_backup": "1",
        "auto_quotes": "1",
        "auto_scanner": "1",
        "auto_fundamentals": "0",
        "auto_combined_scores": "1",
        "auto_alerts": "1",
        "auto_report": "1",
        "auto_events": "0",
        "auto_quality_check": "1",
        "quote_stale_hours": "36",
        "fundamentals_stale_days": "30",
    }
    for key, value in defaults.items():
        connection.execute(
            """
            INSERT OR IGNORE INTO automation_settings(key,value)
            VALUES(?,?)
            """,
            (key, value),
        )
    analytics_defaults = {
        "max_position_pct": "12",
        "quality_weight": "25",
        "valuation_weight": "20",
        "technical_weight": "20",
        "risk_weight": "20",
        "strategy_weight": "15",
    }
    for key, value in analytics_defaults.items():
        connection.execute(
            """
            INSERT OR IGNORE INTO analytics_settings(key,value)
            VALUES(?,?)
            """,
            (key, value),
        )
    valuation_defaults = {
        "default_target_pe": "15",
        "default_target_ev_ebitda": "9",
        "default_target_pb": "2",
        "default_target_dividend_yield": "4",
        "minimum_margin_of_safety_pct": "15",
    }
    for key, value in valuation_defaults.items():
        connection.execute(
            """
            INSERT OR IGNORE INTO valuation_settings(key,value)
            VALUES(?,?)
            """,
            (key, value),
        )
    capital_defaults = {
        "portfolio_risk_pct": "1.0",
        "max_position_pct": "12.0",
        "min_cash_reserve_pct": "10.0",
        "safe_kelly_multiplier": "0.25",
        "default_stop_pct": "12.0",
        "max_single_tranche_pct": "35.0",
        "ike_max_share_pct": "45.0",
    }
    for key, value in capital_defaults.items():
        connection.execute(
            """
            INSERT OR IGNORE INTO capital_settings(key,value)
            VALUES(?,?)
            """,
            (key, value),
        )

    # RC1.7.0h.4c.6 FIX2:
    # previous builds bootstrapped min_cash_reserve_pct at 25%.
    # Migrate that legacy bootstrap value once to the new 10% default.
    migration_key = "cash_reserve_default_v2_applied"
    migrated = connection.execute(
        "SELECT value FROM capital_settings WHERE key=?",
        (migration_key,),
    ).fetchone()
    if migrated is None:
        reserve_row = connection.execute(
            "SELECT value FROM capital_settings WHERE key='min_cash_reserve_pct'"
        ).fetchone()
        try:
            reserve_value = float(reserve_row["value"]) if reserve_row else 10.0
        except (TypeError, ValueError):
            reserve_value = 10.0
        if abs(reserve_value - 25.0) < 1e-9:
            connection.execute(
                """
                UPDATE capital_settings
                SET value='10.0'
                WHERE key='min_cash_reserve_pct'
                """
            )
        connection.execute(
            """
            INSERT OR REPLACE INTO capital_settings(key,value)
            VALUES(?, '1')
            """,
            (migration_key,),
        )
    connection.commit()
    return _current_version(connection)
