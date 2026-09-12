from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json
import sqlite3
import time
from typing import Any, Callable

from app.config import XTB_DIR, REPORTS_DIR
from app.database.backup import backup_database
from app.importers.xtb import import_file
from app.core.services.order_matching import match_pending_orders
from app.market.quotes import refresh_all as refresh_quotes
from app.services.scanner import run_scan
from app.services.fundamentals import (
    refresh_all_fundamentals,
    update_combined_scores,
)
from app.services.alerts import generate_alerts
from app.services.events_center import refresh_all_events
from app.services.daily_reports import (
    build_daily_report,
    create_report_files,
    save_report_snapshot,
)
from app.services.logging_service import log_exception
from app.services.performance import update_benchmarks_incremental


TASKS = [
    "BACKUP",
    "IMPORT_XTB",
    "NOTOWANIA",
    "SKANER",
    "FUNDAMENTY",
    "RANKING_ŁĄCZNY",
    "ALERTY",
    "KONTROLA_DANYCH",
    "WYDARZENIA",
    "RAPORT",
]

# RC1.13.0b — Web full update intentionally excludes filesystem XTB import.
# Desktop/legacy callers keep TASKS and the default include_xtb=True behavior.
WEB_TASKS = [task for task in TASKS if task != "IMPORT_XTB"]


def get_settings(connection: sqlite3.Connection) -> dict[str, str]:
    return {
        row["key"]: row["value"]
        for row in connection.execute(
            "SELECT key,value FROM automation_settings"
        ).fetchall()
    }


def set_setting(
    connection: sqlite3.Connection,
    key: str,
    value: str,
) -> None:
    connection.execute(
        """
        INSERT INTO automation_settings(key,value)
        VALUES(?,?)
        ON CONFLICT(key) DO UPDATE SET value=excluded.value
        """,
        (key, value),
    )
    connection.commit()


def _enabled(settings: dict[str, str], key: str) -> bool:
    return settings.get(key, "0").strip().lower() in {"1", "true", "yes", "tak"}


def _start_run(connection: sqlite3.Connection, mode: str) -> int:
    cursor = connection.execute(
        """
        INSERT INTO automation_runs(started_at,status,mode)
        VALUES(?,'RUNNING',?)
        """,
        (datetime.now().isoformat(timespec="seconds"), mode),
    )
    connection.commit()
    return int(cursor.lastrowid)


def _start_task(
    connection: sqlite3.Connection,
    run_id: int,
    task_name: str,
) -> int:
    cursor = connection.execute(
        """
        INSERT INTO automation_tasks(run_id,task_name,started_at,status)
        VALUES(?,?,?,'RUNNING')
        """,
        (
            run_id,
            task_name,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    connection.commit()
    return int(cursor.lastrowid)


def _finish_task(
    connection: sqlite3.Connection,
    task_id: int,
    status: str,
    processed_count: int = 0,
    message: str = "",
    error: str = "",
    duration_seconds: float = 0.0,
) -> None:
    connection.execute(
        """
        UPDATE automation_tasks
        SET finished_at=?,status=?,processed_count=?,message=?,error=?,
            duration_seconds=?
        WHERE id=?
        """,
        (
            datetime.now().isoformat(timespec="seconds"),
            status,
            processed_count,
            message,
            error,
            duration_seconds,
            task_id,
        ),
    )
    connection.commit()


def _finish_run(
    connection: sqlite3.Connection,
    run_id: int,
    status: str,
    summary: str,
    duration_seconds: float,
) -> None:
    connection.execute(
        """
        UPDATE automation_runs
        SET finished_at=?,status=?,summary=?,duration_seconds=?
        WHERE id=?
        """,
        (
            datetime.now().isoformat(timespec="seconds"),
            status,
            summary,
            duration_seconds,
            run_id,
        ),
    )
    connection.commit()


def import_new_xtb_files(connection: sqlite3.Connection) -> dict[str, Any]:
    XTB_DIR.mkdir(parents=True, exist_ok=True)
    imported_names = {
        row["source_file"]
        for row in connection.execute(
            "SELECT DISTINCT source_file FROM imports"
        ).fetchall()
    }
    files = sorted(
        [
            path for path in XTB_DIR.iterdir()
            if path.is_file() and path.suffix.lower() in {".csv", ".txt"}
        ]
    )
    new_files = [path for path in files if path.name not in imported_names]

    trades = 0
    cash = 0
    details = []
    failed = []

    for path in new_files:
        try:
            result = import_file(connection, path)
            trades += int(result["trades"])
            cash += int(result["cash"])
            details.append(
                f"{path.name}: {result['trades']} trans., {result['cash']} oper."
            )
        except Exception as exc:
            failed.append(f"{path.name}: {exc}")
            log_exception(f"Automatyczny import {path.name}", exc)

    matching = {
        "matched_count": 0,
        "ambiguous_count": 0,
    }

    try:
        matching = match_pending_orders(connection)
    except Exception as exc:
        failed.append(
            f"Automatyczne dopasowanie zleceń: {exc}"
        )
        log_exception(
            "Automatyczne dopasowanie zleceń po imporcie XTB",
            exc,
        )

    matched_count = int(
        matching.get("matched_count", 0)
    )
    ambiguous_count = int(
        matching.get("ambiguous_count", 0)
    )

    if matched_count:
        details.append(
            "Automatycznie zrealizowane zlecenia: "
            f"{matched_count}"
        )

    if ambiguous_count:
        details.append(
            "Niejednoznaczne dopasowania zleceń: "
            f"{ambiguous_count}"
        )

    return {
        "files_found": len(files),
        "new_files": len(new_files),
        "trades": trades,
        "cash": cash,
        "matched_orders": matched_count,
        "ambiguous_orders": ambiguous_count,
        "details": details,
        "failed": failed,
    }


def _upsert_quality_issue(
    connection: sqlite3.Connection,
    issue_key: str,
    severity: str,
    category: str,
    description: str,
    ticker: str = "",
) -> None:
    now = datetime.now().isoformat(timespec="seconds")
    connection.execute(
        """
        INSERT INTO data_quality_issues(
            detected_at,issue_key,severity,category,ticker,description,status
        ) VALUES(?,?,?,?,?,?,'OPEN')
        ON CONFLICT(issue_key) DO UPDATE SET
            detected_at=excluded.detected_at,
            severity=excluded.severity,
            category=excluded.category,
            ticker=excluded.ticker,
            description=excluded.description,
            status='OPEN',
            resolved_at=''
        """,
        (now, issue_key, severity, category, ticker, description),
    )


def run_quality_checks(
    connection: sqlite3.Connection,
    quote_stale_hours: float = 36,
    fundamentals_stale_days: float = 30,
) -> dict[str, Any]:
    now = datetime.now()
    active_keys: set[str] = set()
    created = 0

    positions = connection.execute(
        """
        SELECT t.ticker,
               SUM(CASE WHEN t.side='BUY' THEN t.quantity ELSE -t.quantity END) net_qty
        FROM trades t
        GROUP BY t.ticker
        """
    ).fetchall()

    open_tickers = {
        row["ticker"]
        for row in positions
        if float(row["net_qty"] or 0) > 0.000001
    }

    quotes = {
        row["ticker"]: row
        for row in connection.execute(
            "SELECT ticker,quote_time,price FROM quotes"
        ).fetchall()
    }

    for ticker in sorted(open_tickers):
        if ticker not in quotes:
            key = f"MISSING_QUOTE:{ticker}"
            active_keys.add(key)
            _upsert_quality_issue(
                connection,
                key,
                "HIGH",
                "NOTOWANIA",
                "Otwarta pozycja nie ma zapisanego kursu.",
                ticker,
            )
            created += 1
            continue

        row = quotes[ticker]
        try:
            quote_time = datetime.fromisoformat(row["quote_time"])
            age_hours = (now - quote_time).total_seconds() / 3600
            if age_hours > quote_stale_hours:
                key = f"STALE_QUOTE:{ticker}"
                active_keys.add(key)
                _upsert_quality_issue(
                    connection,
                    key,
                    "MEDIUM",
                    "NOTOWANIA",
                    f"Kurs ma {age_hours:.1f} godzin; próg {quote_stale_hours:.1f}.",
                    ticker,
                )
                created += 1
        except Exception:
            key = f"INVALID_QUOTE_DATE:{ticker}"
            active_keys.add(key)
            _upsert_quality_issue(
                connection,
                key,
                "MEDIUM",
                "NOTOWANIA",
                "Nieprawidłowy format daty kursu.",
                ticker,
            )
            created += 1

        if float(row["price"] or 0) <= 0:
            key = f"INVALID_QUOTE:{ticker}"
            active_keys.add(key)
            _upsert_quality_issue(
                connection,
                key,
                "HIGH",
                "NOTOWANIA",
                "Kurs jest równy zero lub ujemny.",
                ticker,
            )
            created += 1

    for currency, pair in (("USD", "USDPLN"), ("EUR", "EURPLN")):
        used = connection.execute(
            """
            SELECT COUNT(*) AS count
            FROM instruments i
            JOIN trades t ON t.ticker=i.ticker
            WHERE i.currency=?
            """,
            (currency,),
        ).fetchone()["count"]
        if used:
            row = connection.execute(
                "SELECT rate FROM fx_rates WHERE pair=?",
                (pair,),
            ).fetchone()
            if row is None or float(row["rate"] or 0) <= 0:
                key = f"MISSING_FX:{pair}"
                active_keys.add(key)
                _upsert_quality_issue(
                    connection,
                    key,
                    "HIGH",
                    "WALUTY",
                    f"Brak poprawnego kursu {pair}.",
                )
                created += 1

    negative_positions = [
        row for row in positions if float(row["net_qty"] or 0) < -0.000001
    ]
    for row in negative_positions:
        ticker = row["ticker"]
        key = f"NEGATIVE_POSITION:{ticker}"
        active_keys.add(key)
        _upsert_quality_issue(
            connection,
            key,
            "HIGH",
            "TRANSAKCJE",
            f"Ujemna liczba akcji: {float(row['net_qty']):.4f}.",
            ticker,
        )
        created += 1

    fundamentals = {
        row["ticker"]: row
        for row in connection.execute(
            "SELECT ticker,updated_at FROM fundamentals"
        ).fetchall()
    }
    scan_tickers = {
        row["ticker"]
        for row in connection.execute(
            "SELECT ticker FROM scanner_results"
        ).fetchall()
    }
    for ticker in sorted(scan_tickers):
        row = fundamentals.get(ticker)
        if row is None:
            key = f"MISSING_FUNDAMENTALS:{ticker}"
            active_keys.add(key)
            _upsert_quality_issue(
                connection,
                key,
                "LOW",
                "FUNDAMENTY",
                "Brak danych fundamentalnych.",
                ticker,
            )
            created += 1
            continue
        try:
            updated = datetime.fromisoformat(row["updated_at"])
            age_days = (now - updated).total_seconds() / 86400
            if age_days > fundamentals_stale_days:
                key = f"STALE_FUNDAMENTALS:{ticker}"
                active_keys.add(key)
                _upsert_quality_issue(
                    connection,
                    key,
                    "LOW",
                    "FUNDAMENTY",
                    f"Dane fundamentalne mają {age_days:.0f} dni.",
                    ticker,
                )
                created += 1
        except Exception:
            pass

    duplicate_imports = connection.execute(
        """
        SELECT source_file,COUNT(*) AS count
        FROM imports
        GROUP BY source_file
        HAVING COUNT(*) > 1
        """
    ).fetchall()
    for row in duplicate_imports:
        key = f"DUPLICATE_IMPORT:{row['source_file']}"
        active_keys.add(key)
        _upsert_quality_issue(
            connection,
            key,
            "LOW",
            "IMPORT",
            f"Plik występuje w historii importu {row['count']} razy: {row['source_file']}.",
        )
        created += 1

    open_rows = connection.execute(
        "SELECT issue_key FROM data_quality_issues WHERE status='OPEN'"
    ).fetchall()
    resolved = 0
    for row in open_rows:
        if row["issue_key"] in active_keys:
            continue
        connection.execute(
            """
            UPDATE data_quality_issues
            SET status='RESOLVED',resolved_at=?
            WHERE issue_key=?
            """,
            (
                datetime.now().isoformat(timespec="seconds"),
                row["issue_key"],
            ),
        )
        resolved += 1

    connection.commit()

    counts = {
        row["severity"]: row["count"]
        for row in connection.execute(
            """
            SELECT severity,COUNT(*) AS count
            FROM data_quality_issues
            WHERE status='OPEN'
            GROUP BY severity
            """
        ).fetchall()
    }
    return {
        "open": sum(counts.values()),
        "high": counts.get("HIGH", 0),
        "medium": counts.get("MEDIUM", 0),
        "low": counts.get("LOW", 0),
        "resolved": resolved,
        "detected": created,
    }


def _run_full_update_without_benchmarks(
    connection: sqlite3.Connection,
    progress_callback: Callable[[str, str], None] | None = None,
    *,
    include_xtb: bool = True,
) -> dict[str, Any]:
    settings = get_settings(connection)
    run_id = _start_run(connection, "FULL")
    run_started = time.time()
    results: dict[str, Any] = {}
    failures: list[str] = []

    def notify(task: str, status: str) -> None:
        if progress_callback:
            progress_callback(task, status)

    def execute(
        task_name: str,
        enabled: bool,
        function: Callable[[], dict[str, Any] | Any],
    ) -> None:
        if not enabled:
            results[task_name] = {"status": "SKIPPED"}
            notify(task_name, "POMINIĘTO")
            return

        notify(task_name, "URUCHOMIONO")
        task_id = _start_task(connection, run_id, task_name)
        started = time.time()
        try:
            result = function()
            duration = time.time() - started
            if isinstance(result, dict):
                processed = int(
                    result.get("updated")
                    or result.get("success")
                    or result.get("active_count")
                    or result.get("new_files")
                    or result.get("open")
                    or 0
                )
                message = json.dumps(result, ensure_ascii=False, default=str)[:4000]
            else:
                processed = int(result or 0) if isinstance(result, (int, float)) else 0
                message = str(result)
            _finish_task(
                connection,
                task_id,
                "SUCCESS",
                processed,
                message,
                "",
                duration,
            )
            results[task_name] = {
                "status": "SUCCESS",
                "result": result,
                "duration": duration,
            }
            notify(task_name, "SUKCES")
        except Exception as exc:
            duration = time.time() - started
            error = str(exc)
            _finish_task(
                connection,
                task_id,
                "FAILED",
                0,
                "",
                error,
                duration,
            )
            results[task_name] = {
                "status": "FAILED",
                "error": error,
                "duration": duration,
            }
            failures.append(f"{task_name}: {error}")
            log_exception(f"Automatyzacja — {task_name}", exc)
            notify(task_name, "BŁĄD")

    execute(
        "BACKUP",
        _enabled(settings, "auto_backup"),
        lambda: {"backup": str(backup_database() or "")},
    )
    execute(
        "IMPORT_XTB",
        include_xtb and _enabled(settings, "auto_import_xtb"),
        lambda: import_new_xtb_files(connection),
    )
    execute(
        "NOTOWANIA",
        _enabled(settings, "auto_quotes"),
        lambda: refresh_quotes(connection),
    )
    execute(
        "SKANER",
        _enabled(settings, "auto_scanner"),
        lambda: run_scan(connection),
    )
    execute(
        "FUNDAMENTY",
        _enabled(settings, "auto_fundamentals"),
        lambda: refresh_all_fundamentals(connection),
    )
    execute(
        "RANKING_ŁĄCZNY",
        _enabled(settings, "auto_combined_scores"),
        lambda: (
            update_combined_scores(connection)
            or {"updated": connection.execute(
                "SELECT COUNT(*) AS count FROM combined_scores"
            ).fetchone()["count"]}
        ),
    )
    execute(
        "ALERTY",
        _enabled(settings, "auto_alerts"),
        lambda: generate_alerts(connection),
    )
    execute(
        "KONTROLA_DANYCH",
        _enabled(settings, "auto_quality_check"),
        lambda: run_quality_checks(
            connection,
            quote_stale_hours=float(settings.get("quote_stale_hours", "36")),
            fundamentals_stale_days=float(
                settings.get("fundamentals_stale_days", "30")
            ),
        ),
    )

    def report_task():
        report = build_daily_report(connection)
        folder = REPORTS_DIR / report["report_date"]
        files = create_report_files(report, folder)
        report_id = save_report_snapshot(
            connection,
            report,
            html_path=str(files["html"]),
            text_path=str(files["text"]),
        )
        return {
            "report_id": report_id,
            "html": str(files["html"]),
            "text": str(files["text"]),
            "csv": str(files["csv"]),
        }

    execute(
        "WYDARZENIA",
        _enabled(settings, "auto_events"),
        lambda: refresh_all_events(connection),
    )
    execute(
        "RAPORT",
        _enabled(settings, "auto_report"),
        report_task,
    )

    duration = time.time() - run_started
    status = "FAILED" if failures else "SUCCESS"
    summary = (
        "Pełna aktualizacja zakończona poprawnie."
        if not failures
        else "Błędy: " + " | ".join(failures)
    )
    _finish_run(connection, run_id, status, summary, duration)
    return {
        "run_id": run_id,
        "status": status,
        "duration": duration,
        "results": results,
        "failures": failures,
    }


def recent_runs(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT id,started_at,finished_at,status,mode,summary,duration_seconds
        FROM automation_runs
        ORDER BY id DESC
        LIMIT 100
        """
    ).fetchall()


def run_tasks(
    connection: sqlite3.Connection,
    run_id: int,
) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT task_name,started_at,finished_at,status,processed_count,
               message,error,duration_seconds
        FROM automation_tasks
        WHERE run_id=?
        ORDER BY id
        """,
        (run_id,),
    ).fetchall()


def quality_issues(
    connection: sqlite3.Connection,
    status: str = "OPEN",
) -> list[sqlite3.Row]:
    sql = """
        SELECT id,detected_at,severity,category,ticker,description,status,
               resolved_at
        FROM data_quality_issues
    """
    params = []
    if status != "ALL":
        sql += " WHERE status=?"
        params.append(status)
    sql += """
        ORDER BY
            CASE severity WHEN 'HIGH' THEN 1 WHEN 'MEDIUM' THEN 2 ELSE 3 END,
            detected_at DESC
    """
    return connection.execute(sql, params).fetchall()

# RC1.16.0c — public benchmark history is part of every canonical full-update.
# RC1.17.0e — public instrument history is synchronized after the canonical run.
def run_full_update(*args, **kwargs):
    result = _run_full_update_without_benchmarks(*args, **kwargs)
    connection = args[0] if args else kwargs.get("connection")

    benchmark_update = {
        "status": "skipped",
        "reason": "connection_not_resolved",
        "benchmarks": 0,
        "saved": 0,
        "errors": [],
    }
    historical_price_update = {
        "status": "skipped",
        "reason": "connection_not_resolved",
        "targets": 0,
        "synced": 0,
        "skipped_current": 0,
        "failed": 0,
        "errors": [],
    }

    if connection is not None:
        try:
            benchmark_update = update_benchmarks_incremental(connection)
        except Exception as exc:
            benchmark_update = {
                "status": "partial",
                "benchmarks": 0,
                "saved": 0,
                "errors": [str(exc)],
            }

        try:
            from app.services.historical_price_auto_sync import (
                update_instrument_histories_incremental,
            )
            historical_price_update = update_instrument_histories_incremental(
                connection
            )
        except Exception as exc:
            # Instrument history is enrichment. One provider/service failure must
            # not turn an otherwise successful canonical FULL run into FAILED.
            historical_price_update = {
                "status": "partial",
                "targets": 0,
                "synced": 0,
                "skipped_current": 0,
                "failed": 1,
                "errors": [{"error": str(exc)}],
            }

    report_publication_update = {
        "status": "skipped",
        "reason": "connection_not_resolved",
        "candidates": 0,
        "detected": 0,
        "items": [],
    }
    if connection is not None:
        try:
            from app.services.gpw_report_publication import detect_gpw_report_publications
            report_publication_update = detect_gpw_report_publications(connection)
        except Exception as exc:
            report_publication_update = {
                "status": "partial",
                "candidates": 0,
                "detected": 0,
                "items": [],
                "errors": [str(exc)],
            }

    financial_statements_incremental = {
        "status": "skipped",
        "reason": "connection_not_resolved",
        "eligible_targets": 0,
        "processed": 0,
        "successful": 0,
        "failed": 0,
        "saved_count": 0,
        "items": [],
    }
    if connection is not None:
        try:
            from app.backend.financial_statement_provider import (
                get_default_financial_statement_provider,
            )
            from app.backend.financial_statements import (
                refresh_financial_statements_incremental,
            )
            financial_statements_incremental = refresh_financial_statements_incremental(
                connection,
                provider=get_default_financial_statement_provider(),
                lookback_days=21,
                limit=50,
                skip_recent_hours=20,
            )
        except Exception as exc:
            financial_statements_incremental = {
                "status": "partial",
                "eligible_targets": 0,
                "processed": 0,
                "successful": 0,
                "failed": 1,
                "saved_count": 0,
                "items": [],
                "errors": [str(exc)],
            }

    official_report_metrics_update = {
        "status": "skipped",
        "reason": "connection_not_resolved",
        "processed": 0,
        "saved": 0,
        "items": [],
        "errors": [],
    }
    if connection is not None:
        try:
            from app.services.gpw_report_metrics import (
                refresh_gpw_official_report_metrics,
            )
            official_report_metrics_update = refresh_gpw_official_report_metrics(
                connection,
                lookback_days=21,
            )
        except Exception as exc:
            official_report_metrics_update = {
                "status": "partial",
                "processed": 0,
                "saved": 0,
                "items": [],
                "errors": [str(exc)],
            }

    if isinstance(result, dict):
        result = dict(result)
        result["report_publication_update"] = report_publication_update
        result["financial_statements_incremental"] = financial_statements_incremental
        result["official_report_metrics_update"] = official_report_metrics_update
        result["benchmark_update"] = benchmark_update
        result["historical_price_update"] = historical_price_update
    return result

