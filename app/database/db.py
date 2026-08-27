
import sqlite3
from app.database.migrations import migrate
from app.config import DB_PATH

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(
        DB_PATH,
        timeout=5.0,
        check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row

    # RC1.13.0c FIX3 — canonical SQLite runtime concurrency profile.
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_schema(conn):
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS imports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_file TEXT NOT NULL,
        imported_at TEXT NOT NULL,
        imported_trades INTEGER NOT NULL DEFAULT 0,
        imported_cash_operations INTEGER NOT NULL DEFAULT 0,
        account_number TEXT NOT NULL DEFAULT '',
        account_type TEXT NOT NULL DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS instruments (
        ticker TEXT PRIMARY KEY,
        ticker_full TEXT NOT NULL,
        name TEXT NOT NULL,
        market TEXT NOT NULL,
        currency TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS trades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        xtb_id TEXT NOT NULL UNIQUE,
        trade_time TEXT NOT NULL,
        side TEXT NOT NULL,
        ticker TEXT NOT NULL,
        quantity REAL NOT NULL,
        price REAL NOT NULL,
        amount REAL NOT NULL DEFAULT 0,
        fee REAL NOT NULL DEFAULT 0,
        account_number TEXT NOT NULL DEFAULT '',
        account_type TEXT NOT NULL DEFAULT '',
        source_file TEXT NOT NULL,
        comment TEXT NOT NULL DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS cash_operations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        xtb_id TEXT NOT NULL UNIQUE,
        operation_time TEXT NOT NULL,
        operation_type TEXT NOT NULL,
        ticker TEXT,
        instrument TEXT,
        amount REAL NOT NULL,
        currency TEXT NOT NULL,
        account_number TEXT NOT NULL DEFAULT '',
        account_type TEXT NOT NULL DEFAULT '',
        comment TEXT NOT NULL DEFAULT '',
        source_file TEXT NOT NULL
    );
    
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

    CREATE TABLE IF NOT EXISTS home_assistant_data_grants (
        reader_user_id INTEGER PRIMARY KEY,
        source_user_id INTEGER NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY(reader_user_id) REFERENCES auth_users(id) ON DELETE CASCADE,
        FOREIGN KEY(source_user_id) REFERENCES auth_users(id) ON DELETE CASCADE,
        CHECK(reader_user_id <> source_user_id)
    );

    CREATE INDEX IF NOT EXISTS idx_home_assistant_data_grants_source
    ON home_assistant_data_grants(source_user_id);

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

    CREATE TABLE IF NOT EXISTS quotes (
        ticker TEXT PRIMARY KEY,
        provider_ticker TEXT NOT NULL DEFAULT '',
        quote_time TEXT NOT NULL,
        price REAL NOT NULL,
        currency TEXT NOT NULL,
        source TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS fx_rates (
        pair TEXT PRIMARY KEY,
        quote_time TEXT NOT NULL,
        rate REAL NOT NULL,
        source TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS watchlist (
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
        UNIQUE(market, ticker)
    );

    CREATE TABLE IF NOT EXISTS company_notes (
        ticker TEXT PRIMARY KEY,
        notes TEXT NOT NULL DEFAULT '',
        updated_at TEXT NOT NULL DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS company_metadata (
        ticker TEXT PRIMARY KEY,
        sector TEXT NOT NULL DEFAULT 'Nieprzypisany',
        liquidity_risk TEXT NOT NULL DEFAULT 'NORMALNE',
        notes TEXT NOT NULL DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS risk_settings (
        key TEXT PRIMARY KEY,
        value REAL NOT NULL
    );

    CREATE TABLE IF NOT EXISTS portfolio_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        snapshot_time TEXT NOT NULL,
        account_type TEXT NOT NULL,
        account_number TEXT NOT NULL DEFAULT '',
        total_value_pln REAL NOT NULL,
        unrealized_pln REAL NOT NULL
    );

    CREATE TABLE IF NOT EXISTS purchase_plans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL,
        available_cash REAL NOT NULL,
        reserve_pct REAL NOT NULL,
        max_position_pct REAL NOT NULL,
        plan_json TEXT NOT NULL
    );








    CREATE TABLE IF NOT EXISTS generated_reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL,
        report_date TEXT NOT NULL,
        total_value_pln REAL NOT NULL DEFAULT 0,
        total_gain_pln REAL NOT NULL DEFAULT 0,
        risk_score INTEGER NOT NULL DEFAULT 0,
        active_alerts INTEGER NOT NULL DEFAULT 0,
        upcoming_events INTEGER NOT NULL DEFAULT 0,
        html_path TEXT NOT NULL DEFAULT '',
        text_path TEXT NOT NULL DEFAULT ''
    );

    CREATE INDEX IF NOT EXISTS idx_reports_created
    ON generated_reports(created_at);

    CREATE TABLE IF NOT EXISTS backtest_runs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL,
        ticker TEXT NOT NULL,
        company_name TEXT NOT NULL,
        strategy TEXT NOT NULL,
        period TEXT NOT NULL,
        initial_capital REAL NOT NULL DEFAULT 0,
        final_value REAL NOT NULL DEFAULT 0,
        total_return_pct REAL NOT NULL DEFAULT 0,
        buy_hold_pct REAL NOT NULL DEFAULT 0,
        excess_return_pct REAL NOT NULL DEFAULT 0,
        trade_count INTEGER NOT NULL DEFAULT 0,
        win_rate_pct REAL NOT NULL DEFAULT 0,
        max_drawdown_pct REAL NOT NULL DEFAULT 0,
        sharpe_ratio REAL NOT NULL DEFAULT 0,
        result_json TEXT NOT NULL
    );

    CREATE INDEX IF NOT EXISTS idx_backtest_ticker_created
    ON backtest_runs(ticker,created_at);

    CREATE TABLE IF NOT EXISTS portfolio_simulations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL,
        name TEXT NOT NULL,
        starting_cash_pln REAL NOT NULL DEFAULT 0,
        cash_after_pln REAL NOT NULL DEFAULT 0,
        projected_total_pln REAL NOT NULL DEFAULT 0,
        realized_pln REAL NOT NULL DEFAULT 0,
        top3_pct REAL NOT NULL DEFAULT 0,
        top5_pct REAL NOT NULL DEFAULT 0,
        scenario_json TEXT NOT NULL
    );

    CREATE INDEX IF NOT EXISTS idx_simulations_created
    ON portfolio_simulations(created_at);

    CREATE TABLE IF NOT EXISTS decision_analyses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL,
        ticker TEXT NOT NULL,
        company_name TEXT NOT NULL,
        planned_shares INTEGER NOT NULL DEFAULT 0,
        available_cash REAL NOT NULL DEFAULT 0,
        purchase_amount_pln REAL NOT NULL DEFAULT 0,
        current_weight_pct REAL NOT NULL DEFAULT 0,
        projected_weight_pct REAL NOT NULL DEFAULT 0,
        technical_score REAL NOT NULL DEFAULT 0,
        fundamental_score REAL NOT NULL DEFAULT 0,
        combined_score REAL NOT NULL DEFAULT 0,
        watch_signal TEXT NOT NULL DEFAULT '',
        decision TEXT NOT NULL,
        confidence INTEGER NOT NULL DEFAULT 0,
        analysis_json TEXT NOT NULL
    );

    CREATE INDEX IF NOT EXISTS idx_decision_ticker_created
    ON decision_analyses(ticker,created_at);

    CREATE TABLE IF NOT EXISTS alert_settings (
        key TEXT PRIMARY KEY,
        value REAL NOT NULL
    );

    CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        alert_key TEXT NOT NULL UNIQUE,
        ticker TEXT NOT NULL DEFAULT '',
        company_name TEXT NOT NULL DEFAULT '',
        category TEXT NOT NULL,
        priority INTEGER NOT NULL DEFAULT 5,
        title TEXT NOT NULL,
        reason TEXT NOT NULL DEFAULT '',
        current_value REAL,
        threshold_value REAL,
        event_date TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'NOWY',
        first_seen TEXT NOT NULL,
        last_seen TEXT NOT NULL,
        acknowledged_at TEXT NOT NULL DEFAULT '',
        closed_at TEXT NOT NULL DEFAULT '',
        source TEXT NOT NULL DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS alert_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        alert_key TEXT NOT NULL,
        event_time TEXT NOT NULL,
        event_type TEXT NOT NULL,
        details TEXT NOT NULL DEFAULT ''
    );

    CREATE INDEX IF NOT EXISTS idx_alerts_status_priority
    ON alerts(status,priority,last_seen);

    CREATE INDEX IF NOT EXISTS idx_alert_history_key_time
    ON alert_history(alert_key,event_time);

    CREATE TABLE IF NOT EXISTS fundamentals (
        ticker TEXT NOT NULL,
        name TEXT NOT NULL,
        market TEXT NOT NULL,
        currency TEXT NOT NULL DEFAULT '',
        provider_ticker TEXT NOT NULL DEFAULT '',
        updated_at TEXT NOT NULL,
        pe REAL,
        pb REAL,
        ev_ebitda REAL,
        roe REAL,
        roa REAL,
        gross_margin REAL,
        operating_margin REAL,
        net_margin REAL,
        revenue_growth REAL,
        earnings_growth REAL,
        debt_to_equity REAL,
        current_ratio REAL,
        dividend_yield REAL,
        payout_ratio REAL,
        market_cap REAL,
        enterprise_value REAL,
        free_cash_flow REAL,
        operating_cash_flow REAL,
        total_revenue REAL,
        net_income REAL,
        beta REAL,
        sector TEXT NOT NULL DEFAULT '',
        industry TEXT NOT NULL DEFAULT '',
        fundamental_score INTEGER NOT NULL DEFAULT 0,
        fundamental_rating TEXT NOT NULL DEFAULT '',
        source TEXT NOT NULL DEFAULT '',
        PRIMARY KEY(market, ticker)
    );

    CREATE TABLE IF NOT EXISTS combined_scores (
        ticker TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        market TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        technical_score REAL NOT NULL DEFAULT 0,
        fundamental_score REAL NOT NULL DEFAULT 0,
        combined_score REAL NOT NULL DEFAULT 0,
        combined_rating TEXT NOT NULL DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS scanner_results (
        ticker TEXT NOT NULL,
        name TEXT NOT NULL,
        market TEXT NOT NULL,
        currency TEXT NOT NULL,
        provider_ticker TEXT NOT NULL,
        scan_time TEXT NOT NULL,
        price REAL NOT NULL,
        ema20 REAL NOT NULL,
        ema50 REAL NOT NULL,
        ema200 REAL NOT NULL,
        rsi REAL NOT NULL,
        macd REAL NOT NULL,
        macd_signal REAL NOT NULL,
        atr REAL NOT NULL,
        volume_ratio REAL NOT NULL,
        support REAL NOT NULL,
        resistance REAL NOT NULL,
        distance_support_pct REAL NOT NULL,
        upside_resistance_pct REAL NOT NULL,
        trend TEXT NOT NULL,
        score INTEGER NOT NULL,
        scan_signal TEXT NOT NULL,
        PRIMARY KEY(market, ticker)
    );

    CREATE INDEX IF NOT EXISTS idx_scanner_results_ticker
    ON scanner_results(ticker);

    CREATE INDEX IF NOT EXISTS idx_scanner_results_score
    ON scanner_results(score DESC, market, ticker);

    CREATE TABLE IF NOT EXISTS scanner_runs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        scan_time TEXT NOT NULL,
        period TEXT NOT NULL,
        instrument_count INTEGER NOT NULL,
        success_count INTEGER NOT NULL,
        failed_count INTEGER NOT NULL
    );

    CREATE TABLE IF NOT EXISTS calendar_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticker TEXT NOT NULL DEFAULT '',
        company_name TEXT NOT NULL DEFAULT '',
        event_type TEXT NOT NULL,
        event_date TEXT NOT NULL,
        payment_date TEXT NOT NULL DEFAULT '',
        amount_per_share REAL,
        currency TEXT NOT NULL DEFAULT '',
        reminder_days INTEGER NOT NULL DEFAULT 3,
        status TEXT NOT NULL DEFAULT 'PLANOWANE',
        source TEXT NOT NULL DEFAULT 'RĘCZNIE',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    """)

    defaults = {
        "max_position_pct": 12.0,
        "max_sector_pct": 30.0,
        "max_market_pct": 80.0,
        "max_currency_pct": 80.0,
        "top3_warning_pct": 45.0,
        "top5_warning_pct": 65.0,
    }
    for key, value in defaults.items():
        conn.execute(
            "INSERT OR IGNORE INTO risk_settings(key,value) VALUES(?,?)",
            (key, value)
        )

    conn.commit()
    migrate(conn)
