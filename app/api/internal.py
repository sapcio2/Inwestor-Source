from __future__ import annotations

import json

import hashlib
import secrets
from datetime import datetime, timezone

from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any
from app.backend.portfolio_performance import build_portfolio_performance
from app.backend.market_data import list_market_quotes
import sqlite3

from app.core.services.identity import IdentityService
from app.backend.xtb_import import import_report, preview_report
from app.backend.market_data import market_data_status, refresh_market_data
from app.backend.automation import (automation_status, automation_settings, automation_recent_runs, automation_run_details, automation_run_full_update)
from app.backend.company_card import company_card_history
from app.backend.market_intelligence import intelligence_status, list_fundamentals, refresh_all as refresh_all_intelligence, refresh_one as refresh_one_intelligence, list_universe, add_universe_item, update_universe_item, delete_universe_item, import_universe, available_groups, financial_health_snapshot
from app.backend.composite_rating_service import composite_rating_service
from app.backend.financial_statements import (financial_statements_status, list_financial_statements, financial_statement_import_status, financial_statement_sync_history, import_financial_statements_for_target, import_financial_statements_universe, import_financial_statements_coverage)
from app.backend.financial_statement_provider import get_default_financial_statement_provider
from app.backend.financial_ratios import latest_ratios, ratios_history, universe_ratios
from app.backend.financial_growth import growth_summary, growth_history, universe_growth
from app.backend.fair_value import create_proposal, create_batch, list_proposals, review_proposal, history as fair_value_history
from app.backend.dcf_valuation import DCFAssumptions, dcf_valuation
from app.backend.comparable_valuation import comparable_valuation
from app.backend.scanner import scanner_profiles, scanner_results, scanner_run
from app.core.event_bus import event_bus
from app.core.services.pending_order_service import PendingOrderService, PendingOrderNotFoundError
from app.core.services.watchlist_service import watchlist_service
from app.database.db import connect, init_schema
from app.intelligence.dashboard_intelligence import dashboard_intelligence
from app.backend.user_dashboard_scope import scope_dashboard_snapshot
from app.plugins.registry import plugin_registry
from app.portfolio.cash import cash_summary
from app.portfolio.positions import valued_positions
from app.database.migrations import _ensure_multi_user_data_ownership
from app.decision.capital_management import cash_reserve_pct, save_cash_reserve_pct, user_cash_reserve_pct, save_user_cash_reserve_pct
from app.backend.portfolio_financial_health import portfolio_financial_health
from app.services.alerts import list_alerts
from app.backend.buy_signal_history import reconcile_buy_signal_history, list_buy_signal_events, list_buy_signal_events_after_id
from app.backend.system_alert_history import reconcile_system_alert_history, list_system_alert_events_after_id
from app.services.gpw_report_publication import list_report_notification_events_after_id
from app.services.profile_manager import profile_statistics
from app.services.risk import analyze as analyze_risk


def _json_value(value: Any) -> Any:
    if is_dataclass(value):
        return _json_value(asdict(value))
    if isinstance(value, dict):
        return {
            str(key): _json_value(item)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple, set)):
        return [_json_value(item) for item in value]
    if isinstance(value, Path):
        return str(value)
    return value


from app.backend.composite_rating_ranking import rank_composite_rating_universe
from app.backend.composite_rating_universe import load_composite_rating_targets

from app.backend.composite_rating_prioritization import prioritize_composite_rating_universe

from app.backend.composite_action_queue import build_composite_action_queue

from app.backend.composite_decision_details import build_composite_decision_details
from app.backend.decision_snapshot_history import persist_and_compare_decision_snapshot
from app.backend.decision_history_timeline import build_decision_history_timeline
from app.backend.decision_recheck_history import record_decision_recheck


# RC1.8.1d — Decision Evidence Context Enrichment
def _rc181d_read(obj, key, default=None):
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _rc181d_walk(root, max_depth=7):
    seen = set()
    def visit(obj, depth):
        if obj is None or depth > max_depth:
            return
        marker = id(obj)
        if marker in seen:
            return
        seen.add(marker)
        if isinstance(obj, (str, bytes, int, float, bool)):
            return
        yield obj
        if isinstance(obj, dict):
            values = obj.values()
        elif isinstance(obj, (list, tuple, set)):
            values = obj
        else:
            data = getattr(obj, "__dict__", None)
            if not isinstance(data, dict):
                return
            values = data.values()
        for value in values:
            yield from visit(value, depth + 1)
    yield from visit(root, 0)


def _rc181d_breadth_payload(breadth):
    if breadth is None:
        return None
    state = _rc181d_read(breadth, "state", None)
    if state is None:
        return None
    return {
        "state": str(state or "UNKNOWN"),
        "confidence": _rc181d_read(breadth, "confidence", None),
        "summary": str(_rc181d_read(breadth, "summary", "") or ""),
        "advancing_pct": _rc181d_read(breadth, "advancing_pct", None),
        "above_ma_pct": _rc181d_read(breadth, "above_ma_pct", None),
    }


def _rc181d_market_context(snapshot):
    if snapshot is None:
        return None
    node = _rc181d_read(snapshot, "market_context", None)
    if node is None:
        for candidate in _rc181d_walk(snapshot):
            if (_rc181d_read(candidate, "market_phase", None) is not None
                    or _rc181d_read(candidate, "buying_environment", None) is not None):
                node = candidate
                break
    if node is None:
        return None
    result = {
        "state": str(_rc181d_read(
            node, "state",
            _rc181d_read(node, "market_phase",
                         _rc181d_read(node, "buying_environment", "UNKNOWN"))
        ) or "UNKNOWN"),
        "market_phase": str(_rc181d_read(node, "market_phase", "") or ""),
        "buying_environment": str(_rc181d_read(node, "buying_environment", "") or ""),
        "confidence": _rc181d_read(node, "confidence", None),
        "summary": str(_rc181d_read(node, "summary", "") or ""),
        "benchmark": str(_rc181d_read(node, "benchmark", "") or ""),
    }
    breadth = _rc181d_breadth_payload(_rc181d_read(node, "breadth", None))
    if breadth is not None:
        result["breadth"] = breadth
    return result


def _rc181d_portfolio_context(snapshot, market, ticker):
    if snapshot is None:
        return None
    market_key = str(market or "").strip().upper()
    ticker_key = str(ticker or "").strip().upper()
    for node in _rc181d_walk(snapshot):
        node_ticker = str(_rc181d_read(node, "ticker", "") or "").strip().upper()
        if node_ticker != ticker_key:
            continue
        node_market = str(_rc181d_read(node, "market", "") or "").strip().upper()
        if node_market and market_key and node_market != market_key:
            continue
        constraint = _rc181d_read(node, "portfolio_constraint", None)
        if constraint is None:
            continue
        return {
            "portfolio_constraint": str(constraint or "UNKNOWN").strip().upper(),
            "portfolio_constraint_reason": str(
                _rc181d_read(node, "portfolio_constraint_reason", "") or ""
            ),
        }
    return None


def _rc181d_evidence_context(api, market, ticker):
    try:
        snapshot = api.dashboard_snapshot(force_refresh=False)
    except Exception:
        return None, None
    try:
        market_context = _rc181d_market_context(snapshot)
    except Exception:
        market_context = None
    try:
        portfolio_context = _rc181e_portfolio_context(
            api,
            snapshot,
            market,
            ticker,
        )
    except Exception:
        portfolio_context = None
    return market_context, portfolio_context


# RC1.8.1e — Portfolio-Aware Decision Evidence
def _rc181e_number(value, default=None):
    try:
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default



def _rc181e_trade_position_quantity(connection, ticker):
    """Aggregate BUY minus SELL across every account in the trades table."""
    ticker_key = str(ticker or "").strip().upper()
    if not ticker_key or connection is None:
        return None

    try:
        columns = {
            str(row[1]).strip().lower(): str(row[1]).strip()
            for row in connection.execute(
                "PRAGMA table_info(trades)"
            ).fetchall()
        }
    except Exception:
        return None

    ticker_col = next(
        (
            columns[name]
            for name in ("ticker", "symbol", "instrument")
            if name in columns
        ),
        None,
    )
    qty_col = next(
        (
            columns[name]
            for name in ("quantity", "qty", "volume", "shares")
            if name in columns
        ),
        None,
    )
    side_col = next(
        (
            columns[name]
            for name in (
                "side",
                "action",
                "type",
                "transaction_type",
            )
            if name in columns
        ),
        None,
    )

    if not ticker_col or not qty_col or not side_col:
        return None

    sql = f"""
        SELECT SUM(
            CASE
                WHEN UPPER(COALESCE("{side_col}", '')) IN
                     ('BUY', 'KUP', 'OPEN BUY')
                    THEN COALESCE("{qty_col}", 0)
                WHEN UPPER(COALESCE("{side_col}", '')) IN
                     ('SELL', 'SPRZEDAJ', 'CLOSE SELL')
                    THEN -COALESCE("{qty_col}", 0)
                ELSE 0
            END
        )
        FROM trades
        WHERE UPPER(TRIM(COALESCE("{ticker_col}", ''))) = ?
    """

    try:
        row = connection.execute(
            sql,
            (ticker_key,),
        ).fetchone()
        if not row or row[0] is None:
            return None
        return float(row[0])
    except Exception:
        return None



def _rc181e_portfolio_context(api, snapshot, market, ticker):
    market_key = str(market or "").strip().upper()
    ticker_key = str(ticker or "").strip().upper()

    aggregated = _rc181f_aggregate_portfolio_position(api, market_key, ticker_key)

    try:
        service_summary = api.portfolio_service.get_summary()
    except Exception:
        service_summary = None

    available_cash = _rc181e_number(
        _rc181d_read(service_summary, "available_cash", None), None
    )
    portfolio_value = _rc181e_number(
        _rc181d_read(service_summary, "portfolio_value", None), None
    )

    if portfolio_value is None:
        try:
            api_summary = api.portfolio_summary()
        except Exception:
            api_summary = None

        summary_node = _rc181d_read(api_summary, "summary", None)
        portfolio_value = _rc181e_number(
            _rc181d_read(summary_node, "value_pln", None), None
        )
        if available_cash is None:
            available_cash = _rc181e_number(
                _rc181d_read(summary_node, "available_cash_pln", None), None
            )

    portfolio_health = _rc181d_read(snapshot, "portfolio_health", None)

    current_weight = None
    if aggregated is not None:
        current_weight = _rc181e_number(
            aggregated.get("position_weight_pct"), None
        )

    if (
        current_weight is None
        and aggregated is not None
        and portfolio_value is not None
        and portfolio_value > 0
    ):
        current_weight = float(aggregated["value_pln"]) / float(portfolio_value) * 100.0

    try:
        from app.intelligence.portfolio_health_engine import PortfolioHealthEngine
        max_weight = float(PortfolioHealthEngine.CONCENTRATED_POSITION_PCT)
        very_high_weight = float(PortfolioHealthEngine.VERY_CONCENTRATED_POSITION_PCT)
    except Exception:
        max_weight = 15.0
        very_high_weight = 25.0

    if aggregated is None:
        constraint = "OK"
        action = "ALLOW"
        reason = "Spółka nie jest obecnie w otwartych pozycjach portfela."
    elif current_weight is None:
        constraint = "UNKNOWN"
        action = "REVIEW"
        reason = (
            "Pozycja została wykryta i zagregowana, ale brak danych "
            "potrzebnych do wyliczenia łącznej wagi."
        )
    elif current_weight >= very_high_weight:
        constraint = "OVERWEIGHT"
        action = "NO_ADD"
        reason = (
            f"Łączny udział pozycji {current_weight:.1f}% przekracza poziom "
            f"bardzo wysokiej koncentracji {very_high_weight:.1f}%."
        )
    elif current_weight > max_weight:
        constraint = "OVERWEIGHT"
        action = "NO_ADD"
        reason = (
            f"Łączny udział pozycji {current_weight:.1f}% przekracza limit "
            f"koncentracji {max_weight:.1f}%."
        )
    else:
        constraint = "OK"
        action = "ALLOW"
        reason = (
            f"Łączny udział pozycji {current_weight:.1f}% mieści się w limicie "
            f"koncentracji {max_weight:.1f}%."
        )

    return {
        "portfolio_constraint": constraint,
        "portfolio_action": action,
        "portfolio_constraint_reason": reason,
        "current_weight_pct": current_weight,
        "max_weight_pct": max_weight,
        "has_position": aggregated is not None,
        "detected_quantity": float(aggregated["shares"]) if aggregated else 0.0,
        "position_value_pln": float(aggregated["value_pln"]) if aggregated else 0.0,
        "average_price": float(aggregated["average_price"]) if aggregated else 0.0,
        "position_detection_source": (
            "VALUED_POSITIONS_AGGREGATE"
            if aggregated and aggregated.get("source") == "VALUED_POSITIONS"
            else "PORTFOLIO_SERVICE_AGGREGATE"
            if aggregated else "NONE"
        ),
        "position_detection_status": "VALUED_POSITION" if aggregated else "NOT_OWNED",
        "position_weight_available": current_weight is not None,
        "account_count": int(aggregated["account_count"]) if aggregated else 0,
        "account_types": list(aggregated["account_types"]) if aggregated else [],
        "accounts": list(aggregated["accounts"]) if aggregated else [],
        "available_cash": available_cash,
        "portfolio_value": portfolio_value,
        "portfolio_risk_level": str(_rc181d_read(portfolio_health, "risk_level", "") or "") if portfolio_health is not None else "",
        "portfolio_risk_score": _rc181e_number(_rc181d_read(portfolio_health, "risk_score", None), None) if portfolio_health is not None else None,
        "cash_pct": _rc181e_number(_rc181d_read(portfolio_health, "cash_pct", None), None) if portfolio_health is not None else None,
        "largest_position_ticker": str(_rc181d_read(portfolio_health, "largest_position_ticker", "") or "") if portfolio_health is not None else "",
        "largest_position_pct": _rc181e_number(_rc181d_read(portfolio_health, "largest_position_pct", None), None) if portfolio_health is not None else None,
        "concentration_score": _rc181e_number(_rc181d_read(portfolio_health, "concentration_score", None), None) if portfolio_health is not None else None,
    }

def _rc181f_aggregate_portfolio_position(api, market, ticker):
    market_key = str(market or "").strip().upper()
    ticker_key = str(ticker or "").strip().upper()

    raw_positions = None
    source = ""

    connection = getattr(api, "connection", None)
    if connection is not None:
        try:
            raw_positions = valued_positions(api.connection)
            source = "VALUED_POSITIONS"
        except Exception:
            raw_positions = None

    if raw_positions is None:
        try:
            raw_positions = list(api.portfolio_service.get_positions())
            source = "PORTFOLIO_SERVICE"
        except Exception:
            raw_positions = []

    matches = []
    for row in raw_positions:
        row_ticker = str(_rc181d_read(row, "ticker", "") or "").strip().upper()
        row_market = str(_rc181d_read(row, "market", "") or "").strip().upper()
        if row_ticker != ticker_key:
            continue
        if market_key and row_market and row_market != market_key:
            continue
        matches.append(row)

    if not matches:
        return None

    shares = value_pln = cost_pln = unrealized_pln = weighted_current = 0.0
    position_weight = 0.0
    has_position_weight = False
    accounts = []

    for row in matches:
        row_shares = _rc181e_number(
            _rc181d_read(row, "shares", _rc181d_read(row, "quantity", 0.0)),
            0.0,
        ) or 0.0
        row_value = _rc181e_number(_rc181d_read(row, "value_pln", 0.0), 0.0) or 0.0
        row_avg = _rc181e_number(
            _rc181d_read(row, "avg_price", _rc181d_read(row, "average_price", 0.0)),
            0.0,
        ) or 0.0
        row_price = _rc181e_number(_rc181d_read(row, "current_price", 0.0), 0.0) or 0.0
        row_unrealized = _rc181e_number(_rc181d_read(row, "unrealized_pln", 0.0), 0.0) or 0.0
        row_weight = _rc181e_number(
            _rc181d_read(row, "position_weight",
                _rc181d_read(row, "position_weight_pct", None)),
            None,
        )
        if row_weight is not None:
            position_weight += row_weight
            has_position_weight = True

        shares += row_shares
        value_pln += row_value
        cost_pln += row_shares * row_avg
        weighted_current += row_shares * row_price
        unrealized_pln += row_unrealized

        accounts.append({
            "account_number": str(_rc181d_read(row, "account_number", "") or ""),
            "account_type": str(_rc181d_read(row, "account_type", "") or ""),
            "shares": row_shares,
            "value_pln": row_value,
        })

    return {
        "market": market_key,
        "ticker": ticker_key,
        "shares": shares,
        "value_pln": value_pln,
        "cost_pln": cost_pln,
        "unrealized_pln": unrealized_pln,
        "average_price": cost_pln / shares if shares > 0 else 0.0,
        "current_price": weighted_current / shares if shares > 0 else 0.0,
        "position_weight_pct": position_weight if has_position_weight else None,
        "accounts": accounts,
        "account_count": len(accounts),
        "account_types": sorted({
            str(item.get("account_type") or "").strip()
            for item in accounts
            if str(item.get("account_type") or "").strip()
        }),
        "source": source,
    }

from app.services.web_capital_plan import build_web_capital_plan

def _rc1180f_enrich_decision_items_with_composite_guard(api, snapshot):
    """Targeted read-only Composite priority enrichment after user scoping."""
    if not isinstance(snapshot, dict):
        return snapshot

    items = snapshot.get("decision_items")
    if not isinstance(items, list):
        items = snapshot.get("decisions")
    if not isinstance(items, list) or not items:
        return snapshot

    targets = []
    seen = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        market = str(item.get("market") or "").strip().upper()
        ticker = str(item.get("ticker") or "").strip().upper()
        if not ticker:
            continue
        key = (market, ticker)
        if key in seen:
            continue
        seen.add(key)
        targets.append({"market": market or "GPW", "ticker": ticker})

    if not targets:
        return snapshot

    try:
        payload = prioritize_composite_rating_universe(
            api.connection,
            targets,
            limit=max(1, len(targets)),
            min_coverage_pct=0.0,
        )
    except Exception:
        return snapshot

    priority_by_key = {
        (
            str(row.get("market") or "").strip().upper(),
            str(row.get("ticker") or "").strip().upper(),
        ): row
        for row in payload.get("items", [])
        if isinstance(row, dict)
    }

    for item in items:
        if not isinstance(item, dict):
            continue
        market = str(item.get("market") or "").strip().upper()
        ticker = str(item.get("ticker") or "").strip().upper()
        if not ticker:
            continue
        priority = priority_by_key.get((market or "GPW", ticker), {})
        composite_guard_action = str(priority.get("priority_action") or "").strip().upper()
        if composite_guard_action:
            item["priority_action"] = composite_guard_action
        if "hard_financial_risk" in priority:
            item["hard_financial_risk"] = bool(priority.get("hard_financial_risk"))
        elif "hard_financial_risk" in item:
            item["hard_financial_risk"] = bool(item.get("hard_financial_risk"))

    return snapshot


class InwestorAPI:
    def __init__(
        self,
        connection: sqlite3.Connection | None = None,
        *,
        initialize_schema: bool = True,
        initialize_ownership: bool = True,
    ) -> None:
        self.connection = connection or connect()
        if initialize_ownership and isinstance(self.connection, sqlite3.Connection):
            _ensure_multi_user_data_ownership(self.connection)
        if initialize_schema:
            init_schema(self.connection)
        self._owns_connection = connection is None
        self.orders = PendingOrderService(self.connection)
        self.identity = IdentityService(self.connection)

    @property
    def conn(self) -> sqlite3.Connection:
        """Backward-compatible alias for the canonical ``connection`` attribute.

        Older integrations and regression tests used ``api.conn`` while the
        current backend uses ``api.connection``.  Keeping one canonical
        connection object prevents the two names from drifting apart.
        """
        return self.connection

    @conn.setter
    def conn(self, value: sqlite3.Connection) -> None:
        self.connection = value

    def health(self) -> dict[str, Any]:
        self.connection.execute("SELECT 1").fetchone()
        row = self.connection.execute(
            "SELECT COALESCE(MAX(version),0) AS version "
            "FROM schema_migrations"
        ).fetchone()
        return {
            "database": "OK",
            "schema_version": int(row["version"] if row else 0),
            "plugins": len(plugin_registry.list_plugins()),
        }

    def portfolio_financial_health(self, *, user_id: int | None = None) -> dict[str, Any]:
        return portfolio_financial_health(self.connection, user_id=user_id)

    def cash_reserve_setting(
        self,
        *,
        user_id: int | None = None,
    ) -> dict[str, Any]:
        value = (
            user_cash_reserve_pct(self.connection, user_id)
            if user_id is not None
            else cash_reserve_pct(self.connection)
        )
        return {
            "min_cash_reserve_pct": value,
            "deployable_pct": round(100.0 - value, 2),
        }

    def cash_reserve_setting_update(
        self,
        *,
        min_cash_reserve_pct: float,
        user_id: int | None = None,
    ) -> dict[str, Any]:
        value = (
            save_user_cash_reserve_pct(
                self.connection,
                user_id,
                min_cash_reserve_pct,
            )
            if user_id is not None
            else save_cash_reserve_pct(
                self.connection,
                min_cash_reserve_pct,
            )
        )
        return {
            "min_cash_reserve_pct": value,
            "deployable_pct": round(100.0 - value, 2),
        }

    def portfolio_capital_plan(
        self,
        *,
        user_id: int | None = None,
    ) -> dict[str, Any]:
        if user_id is None:
            raise ValueError("capital plan requires current user")
        portfolio = self.portfolio_summary(user_id=int(user_id))
        return build_web_capital_plan(
            self.connection,
            user_id=int(user_id),
            portfolio=portfolio,
        )

    def home_assistant_data_grant_get(self, reader_user_id: int) -> dict[str, Any] | None:
        row = self.connection.execute(
            """
            SELECT
                g.reader_user_id,
                g.source_user_id,
                g.created_at,
                r.username AS reader_username,
                r.role AS reader_role,
                r.enabled AS reader_enabled,
                s.username AS source_username,
                s.enabled AS source_enabled
            FROM home_assistant_data_grants g
            JOIN auth_users r ON r.id = g.reader_user_id
            JOIN auth_users s ON s.id = g.source_user_id
            WHERE g.reader_user_id = ?
            """,
            (int(reader_user_id),),
        ).fetchone()
        if row is None:
            return None
        return dict(row)

    def home_assistant_data_grant_set(
        self,
        *,
        reader_user_id: int,
        source_user_id: int,
    ) -> dict[str, Any]:
        reader_id = int(reader_user_id)
        source_id = int(source_user_id)
        if reader_id == source_id:
            raise ValueError("Home Assistant reader i source user muszą być różni.")

        reader = self.connection.execute(
            "SELECT id,username,role,enabled FROM auth_users WHERE id=?",
            (reader_id,),
        ).fetchone()
        source = self.connection.execute(
            "SELECT id,username,role,enabled FROM auth_users WHERE id=?",
            (source_id,),
        ).fetchone()
        if reader is None:
            raise ValueError("Nie znaleziono użytkownika Home Assistant.")
        if source is None:
            raise ValueError("Nie znaleziono użytkownika źródłowego.")
        if str(reader["role"]) != "READONLY" or not bool(reader["enabled"]):
            raise ValueError("Reader Home Assistant musi być aktywnym użytkownikiem READONLY.")
        if not bool(source["enabled"]):
            raise ValueError("Użytkownik źródłowy musi być aktywny.")

        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.connection.execute(
            """
            INSERT INTO home_assistant_data_grants(reader_user_id,source_user_id,created_at)
            VALUES(?,?,?)
            ON CONFLICT(reader_user_id) DO UPDATE SET
                source_user_id=excluded.source_user_id,
                created_at=excluded.created_at
            """,
            (reader_id, source_id, now),
        )
        self.connection.commit()
        result = self.home_assistant_data_grant_get(reader_id)
        if result is None:
            raise RuntimeError("Nie udało się zapisać grantu Home Assistant.")
        return result

    def home_assistant_source_user_id(self, reader_user_id: int) -> int | None:
        grant = self.home_assistant_data_grant_get(int(reader_user_id))
        if grant is None:
            return None
        if not bool(grant["reader_enabled"]) or str(grant["reader_role"]) != "READONLY":
            return None
        if not bool(grant["source_enabled"]):
            return None
        return int(grant["source_user_id"])

    def buy_signal_reconcile(self, *, user_id: int | None = None) -> dict[str, Any]:
        return reconcile_buy_signal_history(self.connection, user_id=user_id)

    def buy_signal_events(self, *, user_id: int, limit: int = 100) -> list[dict[str, Any]]:
        return list_buy_signal_events(self.connection, user_id=int(user_id), limit=limit)

    def buy_signal_events_after_id(
        self,
        *,
        user_id: int,
        after_id: int = 0,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        return list_buy_signal_events_after_id(
            self.connection,
            user_id=int(user_id),
            after_id=int(after_id),
            limit=int(limit),
        )

    def reconcile_system_alert_history(self, *, user_id: int, assessment: dict) -> dict:
        return reconcile_system_alert_history(self.connection,user_id=int(user_id),assessment=assessment)

    def system_alert_events_after_id(self, *, user_id: int, after_id: int = 0, limit: int = 100) -> list[dict]:
        return list_system_alert_events_after_id(self.connection,user_id=int(user_id),after_id=after_id,limit=limit)

    def report_notification_events_after_id(self, *, user_id: int, after_id: int = 0, limit: int = 100) -> list[dict[str, Any]]:
        return list_report_notification_events_after_id(
            self.connection, user_id=int(user_id), after_id=int(after_id), limit=int(limit)
        )

    def dividend_notification_reconcile(self, *, user_id: int, notice_days: int = 7) -> dict[str, Any]:
        from app.services.dividend_notification_events import reconcile_dividend_notification_events
        return reconcile_dividend_notification_events(self.connection,user_id=int(user_id),notice_days=int(notice_days))

    def dividend_notification_events_after_id(self, *, user_id: int, after_id: int = 0, limit: int = 100) -> list[dict[str, Any]]:
        from app.services.dividend_notification_events import list_dividend_notification_events_after_id
        return list_dividend_notification_events_after_id(self.connection,user_id=int(user_id),after_id=int(after_id),limit=int(limit))

    def portfolio_summary(self, *, user_id: int | None = None) -> dict[str, Any]:
        raw_positions = valued_positions(self.connection, user_id=user_id)
        cash = cash_summary(self.connection, user_id=user_id)
        value_pln = sum(float(row["value_pln"]) for row in raw_positions)
        gain_pln = sum(float(row["unrealized_pln"]) for row in raw_positions)
        cost_pln = value_pln - gain_pln
        gain_pct = (gain_pln / cost_pln) * 100.0 if cost_pln > 0 else 0.0

        positions = []
        for row in raw_positions:
            row_value = float(row["value_pln"])
            row_gain = float(row["unrealized_pln"])
            positions.append({
                "account_number": str(row["account_number"]),
                "account_type": str(row["account_type"]),
                "ticker": str(row["ticker"]),
                "ticker_full": str(row["ticker_full"]),
                "name": str(row["name"]),
                "market": str(row["market"]),
                "currency": str(row["currency"]),
                "shares": float(row["shares"]),
                "average_price": float(row["avg_price"]),
                "current_price": float(row["current_price"]),
                "fx": float(row["fx"]),
                "cost_pln": row_value - row_gain,
                "value_pln": row_value,
                "unrealized_pln": row_gain,
                "return_pct": float(row["return_pct"]),
                "realized_result": float(row["realized_result"]),
                "position_weight_pct": (row_value / value_pln) * 100.0 if value_pln > 0 else 0.0,
                "sector": str(row["sector"]),
                "liquidity_risk": str(row["liquidity_risk"]),
                "quote_time": str(row["quote_time"]),
            })

        def allocation(key: str) -> list[dict[str, Any]]:
            grouped: dict[str, float] = {}
            for position in positions:
                name = str(position[key] or "Nieprzypisany")
                grouped[name] = grouped.get(name, 0.0) + float(position["value_pln"])
            items = [{
                "name": name,
                "value_pln": amount,
                "weight_pct": (amount / value_pln) * 100.0 if value_pln > 0 else 0.0,
            } for name, amount in grouped.items()]
            return sorted(items, key=lambda item: (-float(item["value_pln"]), str(item["name"])))

        account_numbers = set(cash.by_account) | set(cash.reserved_by_account) | set(cash.available_by_account)
        accounts = [{
            "account_number": number,
            "total": float(cash.by_account.get(number, 0.0)),
            "reserved": float(cash.reserved_by_account.get(number, 0.0)),
            "available": float(cash.available_by_account.get(number, 0.0)),
        } for number in sorted(account_numbers)]

        return {
            "summary": {
                "position_count": len(positions),
                "value_pln": value_pln,
                "gain_pln": gain_pln,
                "gain_pct": gain_pct,
                "total_cash_pln": float(cash.total),
                "reserved_cash_pln": float(cash.reserved),
                "available_cash_pln": float(cash.available),
                "net_worth_pln": value_pln + float(cash.total),
            },
            "cash": {
                "total": float(cash.total),
                "reserved": float(cash.reserved),
                "available": float(cash.available),
                "accounts": accounts,
            },
            "allocation": {
                "markets": allocation("market"),
                "sectors": allocation("sector"),
                "currencies": allocation("currency"),
                "account_types": allocation("account_type"),
            },
            "positions": positions,
        }

    # RC1.13.0a — Automation Backend Foundation

    def portfolio_performance(self, user_id: int | None = None) -> dict[str, Any]:
        if user_id is None:
            raise ValueError("portfolio performance requires current user")
        return build_portfolio_performance(
            self.connection,
            user_id=int(user_id),
        )

    def automation_status(self) -> dict[str, Any]:
        return automation_status(self.connection)

    def automation_settings(self) -> dict[str, Any]:
        return automation_settings(self.connection)

    def home_assistant_freshness(self) -> dict[str, Any]:
        """Latest completed FULL and market quote updates for Home Assistant."""
        full = self.connection.execute(
            """
            SELECT status,finished_at FROM automation_runs
            WHERE UPPER(status)='SUCCESS' AND UPPER(mode)='FULL'
              AND COALESCE(finished_at,'')<>''
            ORDER BY id DESC LIMIT 1
            """
        ).fetchone()

        def latest_quotes(scope: str | None = None):
            params: tuple[Any, ...] = ()

            def details_expression(table_name: str) -> str:
                try:
                    columns = {str(row[1]) for row in self.connection.execute(f"PRAGMA table_info({table_name})").fetchall()}
                except sqlite3.Error:
                    columns = set()
                return "failed_details" if "failed_details" in columns else "'[]' AS failed_details"
            scope_filter = ""
            if scope is not None:
                scope_filter = " AND UPPER(scope)=?"
                params = (str(scope).upper(),)

            canonical_exists = self.connection.execute(
                """
                SELECT 1 FROM sqlite_master
                WHERE type='table' AND name='market_refresh_runs'
                """
            ).fetchone()
            if canonical_exists is not None:
                row = self.connection.execute(
                    """
                    SELECT status,finished_at,scope,updated,targets,failed_count,
                           """ + details_expression("market_refresh_runs") + """
                    FROM market_refresh_runs
                    WHERE UPPER(status) IN ('SUCCESS','PARTIAL')
                      AND COALESCE(finished_at,'')<>''
                    """ + scope_filter + " ORDER BY id DESC LIMIT 1",
                    params,
                ).fetchone()
                if row is not None:
                    return row

            # Compatibility fallback for historical scheduler-only data
            # created before HA6e.1 introduced canonical real-refresh history.
            return self.connection.execute(
                """
                SELECT status,finished_at,scope,updated,targets,failed_count,
                       """ + details_expression("scheduled_quote_runs") + """
                FROM scheduled_quote_runs
                WHERE UPPER(status) IN ('SUCCESS','PARTIAL')
                  AND COALESCE(finished_at,'')<>''
                """ + scope_filter + " ORDER BY id DESC LIMIT 1",
                params,
            ).fetchone()

        def quote_source(row, *, default_scope: str = "") -> dict[str, Any]:
            return {
                "status": str(row[0]) if row is not None else "UNKNOWN",
                "finished_at": str(row[1]) if row is not None else "",
                "scope": str(row[2]) if row is not None else default_scope,
                "updated": int(row[3] or 0) if row is not None else 0,
                "targets": int(row[4] or 0) if row is not None else 0,
                "failed": int(row[5] or 0) if row is not None else 0,
                "failed_items": (
                    [str(item) for item in json.loads(str(row[6] or "[]"))]
                    if row is not None and len(row) > 6 else []
                ),
            }

        quotes = latest_quotes()
        gpw = latest_quotes("GPW")
        usa = latest_quotes("USA")
        return {
            "full_update": {
                "status": str(full[0]) if full is not None else "UNKNOWN",
                "finished_at": str(full[1]) if full is not None else "",
                "scope": "FULL", "updated": 0, "targets": 0, "failed": 0,
            },
            # Pole legacy pozostaje dla kompatybilnosci HA6c.
            "quotes": quote_source(quotes),
            "gpw": quote_source(gpw, default_scope="GPW"),
            "usa": quote_source(usa, default_scope="USA"),
        }

    def automation_recent_runs(self, *, limit: int = 20) -> dict[str, Any]:
        return automation_recent_runs(self.connection, limit=limit)

    def automation_run_details(self, *, run_id: int) -> dict[str, Any]:
        return automation_run_details(self.connection, run_id=run_id)

    def automation_run_full_update(self) -> dict[str, Any]:
        return automation_run_full_update(self.connection)

    def scanner_profiles(self, *, user_id: int | None = None) -> dict[str, Any]:
        return scanner_profiles(self.connection, user_id=user_id)

    def scanner_results(self, **filters: Any) -> dict[str, Any]:
        return scanner_results(self.connection, **filters)

    def scanner_run(self, *, profile: str, period: str = "1y", user_id: int | None = None) -> dict[str, Any]:
        result = scanner_run(self.connection, profile=profile, period=period, user_id=user_id)
        event_bus.publish("scanner.finished", **{k: v for k, v in result.items() if k != "items"})
        return result

    def comparable_valuation(
        self,
        *,
        market: str,
        ticker: str,
    ) -> dict[str, Any]:
        return comparable_valuation(
            self.connection,
            market=market,
            ticker=ticker,
        )

    def dcf_valuation(
        self,
        *,
        market: str,
        ticker: str,
        forecast_years: int = 10,
        forecast_growth_pct: float | None = None,
        wacc_pct: float = 10.0,
        terminal_growth_pct: float = 2.5,
        margin_of_safety_pct: float = 20.0,
    ) -> dict[str, Any]:
        assumptions = DCFAssumptions(
            forecast_years=forecast_years,
            forecast_growth_pct=forecast_growth_pct,
            wacc_pct=wacc_pct,
            terminal_growth_pct=terminal_growth_pct,
            margin_of_safety_pct=margin_of_safety_pct,
        )
        return dcf_valuation(
            self.connection,
            market=market,
            ticker=ticker,
            assumptions=assumptions,
        )

    def fair_value_proposals(self, *, status: str = "") -> dict[str, Any]:
        return list_proposals(self.connection, status=status)

    def fair_value_create(self, *, market: str, ticker: str) -> dict[str, Any]:
        result = create_proposal(self.connection, market=market, ticker=ticker)
        event_bus.publish("fair_value.proposed", proposal_id=result["id"], market=market, ticker=ticker)
        return result

    def fair_value_create_batch(self, *, mode: str = "MISSING") -> dict[str, Any]:
        result = create_batch(self.connection, mode=mode)
        event_bus.publish("fair_value.batch_finished", mode=mode, created_count=result["created_count"], failed_count=result["failed_count"])
        return result

    def fair_value_review(self, *, proposal_id: int, action: str, note: str = "") -> dict[str, Any]:
        result = review_proposal(self.connection, proposal_id, action=action, note=note)
        event_bus.publish("fair_value.reviewed", proposal_id=proposal_id, status=result["status"])
        return result

    def fair_value_history(self, *, market: str = "", ticker: str = "") -> dict[str, Any]:
        return fair_value_history(self.connection, market=market, ticker=ticker)

    def market_intelligence_status(self) -> dict[str, Any]:
        return intelligence_status(self.connection)

    def market_intelligence_fundamentals(self) -> dict[str, Any]:
        return list_fundamentals(self.connection)

    def market_intelligence_composite_rating(
        self,
        *,
        market: str,
        ticker: str,
    ) -> dict[str, Any]:
        return composite_rating_service(
            self.connection,
            market=market,
            ticker=ticker,
        )

    def market_intelligence_financial_health(
        self,
        *,
        market: str,
        ticker: str,
    ) -> dict[str, Any]:
        return financial_health_snapshot(
            self.connection,
            market=market,
            ticker=ticker,
        )


    def market_intelligence_refresh_one(self, *, market: str, ticker: str) -> dict[str, Any]:
        result = refresh_one_intelligence(self.connection, market=market, ticker=ticker)
        event_bus.publish("fundamentals.updated", market=market, ticker=ticker)
        return result

    def market_intelligence_refresh_all(self) -> dict[str, Any]:
        result = refresh_all_intelligence(self.connection)
        event_bus.publish("fundamentals.updated", updated=result["updated"], failed_count=result["failed_count"])
        return result

    def market_intelligence_universe(self) -> dict[str, Any]:
        return list_universe(self.connection)

    def market_intelligence_universe_add(self, **values: Any) -> dict[str, Any]:
        result=add_universe_item(self.connection, **values); event_bus.publish("market_intelligence.universe_updated", action="ADD", market=result["market"], ticker=result["ticker"]); return result

    def market_intelligence_universe_update(self, item_id: int, **values: Any) -> dict[str, Any]:
        result=update_universe_item(self.connection,item_id,**values); event_bus.publish("market_intelligence.universe_updated", action="UPDATE", item_id=item_id); return result

    def market_intelligence_universe_delete(self, item_id: int) -> dict[str, Any]:
        result=delete_universe_item(self.connection,item_id); event_bus.publish("market_intelligence.universe_updated", action="DELETE", item_id=item_id); return result

    def market_intelligence_universe_import(self, **values: Any) -> dict[str, Any]:
        result=import_universe(self.connection,**values); event_bus.publish("market_intelligence.universe_updated", action="IMPORT", source=result["source"], imported_count=result["imported_count"]); return result

    def market_intelligence_universe_groups(self) -> dict[str, Any]:
        return {"groups":available_groups(self.connection)}


    def financial_statements_status(self) -> dict[str, Any]:
        return financial_statements_status(self.connection)

    def financial_growth_summary(
        self,
        *,
        market: str,
        ticker: str,
        period_type: str = "ANNUAL",
    ) -> dict[str, Any]:
        return growth_summary(
            self.connection,
            market=market,
            ticker=ticker,
            period_type=period_type,
        )

    def financial_growth_history(
        self,
        *,
        market: str,
        ticker: str,
        metric: str = "revenue",
        period_type: str = "ANNUAL",
        limit: int = 20,
    ) -> dict[str, Any]:
        return growth_history(
            self.connection,
            market=market,
            ticker=ticker,
            metric=metric,
            period_type=period_type,
            limit=limit,
        )

    def financial_growth_universe(
        self,
        *,
        period_type: str = "ANNUAL",
    ) -> dict[str, Any]:
        return universe_growth(
            self.connection,
            period_type=period_type,
        )

    def financial_ratios_latest(
        self,
        *,
        market: str,
        ticker: str,
        period_type: str = "ANNUAL",
    ) -> dict[str, Any]:
        return latest_ratios(
            self.connection,
            market=market,
            ticker=ticker,
            period_type=period_type,
        )

    def financial_ratios_history(
        self,
        *,
        market: str,
        ticker: str,
        period_type: str = "",
        limit: int = 40,
    ) -> dict[str, Any]:
        return ratios_history(
            self.connection,
            market=market,
            ticker=ticker,
            period_type=period_type,
            limit=limit,
        )

    def financial_ratios_universe(
        self,
        *,
        period_type: str = "ANNUAL",
    ) -> dict[str, Any]:
        return universe_ratios(
            self.connection,
            period_type=period_type,
        )

    def financial_statements_import_status(self) -> dict[str, Any]:
        return financial_statement_import_status(self.connection)

    def financial_statements_sync_history(self, *, limit: int = 100) -> dict[str, Any]:
        return financial_statement_sync_history(self.connection, limit=limit)

    def financial_statements_import_one(
        self,
        *,
        market: str,
        ticker: str,
        provider: Any | None = None,
    ) -> dict[str, Any]:
        provider = provider or get_default_financial_statement_provider()
        row = self.connection.execute(
            """
            SELECT COALESCE(name,''), COALESCE(provider_ticker,''), COALESCE(currency,'')
            FROM market_intelligence_universe
            WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?)
            LIMIT 1
            """,
            (market, ticker),
        ).fetchone()
        name = provider_ticker = currency = ""
        if row is not None:
            name, provider_ticker, currency = row[0], row[1], row[2]
        return import_financial_statements_for_target(
            self.connection,
            provider=provider,
            market=market,
            ticker=ticker,
            name=name,
            provider_ticker=provider_ticker,
            currency=currency,
        )

    def financial_statements_import_universe(
        self,
        *,
        provider: Any | None = None,
    ) -> dict[str, Any]:
        provider = provider or get_default_financial_statement_provider()
        return import_financial_statements_universe(self.connection, provider=provider)

    def financial_statements_list(
        self,
        *,
        market: str = "",
        ticker: str = "",
        period_type: str = "",
        limit: int = 250,
    ) -> dict[str, Any]:
        return list_financial_statements(
            self.connection,
            market=market,
            ticker=ticker,
            period_type=period_type,
            limit=limit,
        )

    def company_card_history(self, *, market: str, ticker: str, period: str = "6m") -> dict[str, Any]:
        return company_card_history(self.connection, market=market, ticker=ticker, period=period)

    def market_data_status(self) -> dict[str, Any]:
        return market_data_status(self.connection)

    def market_data_quotes(self) -> dict[str, Any]:
        return list_market_quotes(self.connection)

    def market_data_refresh(self, *, scope: str = "ALL") -> dict[str, Any]:
        result = refresh_market_data(self.connection, scope=scope)
        event_bus.publish("quotes.updated", **result)
        return result

    def xtb_import_preview(self, *, filename: str, content: bytes) -> dict[str, Any]:
        return preview_report(filename, content)

    def xtb_import_file(
        self,
        *,
        filename: str,
        content: bytes,
        user_id: int | None = None,
    ) -> dict[str, Any]:
        result = import_report(
            self.connection,
            filename,
            content,
            user_id=user_id,
        )
        event_bus.publish("portfolio.imported", **result)
        return result

    @staticmethod
    def _watchlist_signal_from_levels(item: dict[str, Any]) -> str:
        current_price = float(item.get("current_price") or 0.0)
        if current_price <= 0:
            return str(item.get("signal") or "")
        buy1 = item.get("buy1")
        buy2 = item.get("buy2")
        buy3 = item.get("buy3")
        if buy3 is not None and current_price <= float(buy3):
            return "KUP 3"
        if buy2 is not None and current_price <= float(buy2):
            return "KUP 2"
        if buy1 is not None and current_price <= float(buy1):
            return "KUP 1"
        return "CZEKAJ"

    def _has_user_watchlist_settings(self) -> bool:
        row = self.connection.execute(
            """
            SELECT 1
            FROM sqlite_master
            WHERE type='table'
              AND name='user_watchlist_settings'
            LIMIT 1
            """
        ).fetchone()
        return row is not None

    def _user_watchlist_settings(self, user_id: int) -> dict[int, dict[str, Any]]:
        if not self._has_user_watchlist_settings():
            return {}
        rows = self.connection.execute(
            """
            SELECT *
            FROM user_watchlist_settings
            WHERE user_id=?
            """,
            (int(user_id),),
        ).fetchall()
        return {int(row["watchlist_id"]): dict(row) for row in rows}

    def watchlist_items(
        self,
        *,
        enabled_only: bool = True,
        user_id: int | None = None,
    ) -> list[dict[str, Any]]:
        scoped_schema_available = (
            user_id is not None
            and self._has_user_watchlist_settings()
        )
        base_items = [
            asdict(item)
            for item in watchlist_service.get_items(
                enabled_only=False if scoped_schema_available else enabled_only,
            )
        ]
        if user_id is None or not scoped_schema_available:
            return base_items

        settings = self._user_watchlist_settings(int(user_id))
        private_fields = (
            "enabled", "group_name", "buy1", "buy2", "buy3",
            "fair_value", "fair_value_source", "stop_loss",
            "take_profit", "target_weight", "notes",
        )
        result: list[dict[str, Any]] = []
        for base in base_items:
            row_id = int(base.get("id") or 0)
            private = settings.get(row_id)
            if private is None:
                continue
            item = dict(base)
            for key in private_fields:
                item[key] = private[key]
            item["enabled"] = bool(item.get("enabled"))
            if enabled_only and not item["enabled"]:
                continue

            current_price = float(item.get("current_price") or 0.0)
            fair_value = item.get("fair_value")
            if fair_value not in (None, 0, 0.0):
                fair_value = float(fair_value)
                item["fair_value"] = fair_value
                if current_price > 0:
                    item["margin_of_safety_pct"] = ((fair_value - current_price) / fair_value) * 100.0
                    item["upside_pct"] = ((fair_value - current_price) / current_price) * 100.0
            item["signal"] = self._watchlist_signal_from_levels(item)
            result.append(item)
        return result

    def watchlist_add_item(
        self,
        *,
        ticker: str,
        market: str,
        name: str = "",
        currency: str = "",
        user_id: int | None = None,
    ) -> dict[str, Any] | None:
        if user_id is None:
            raise ValueError("Brak użytkownika dla operacji Watchlisty.")
        if not self._has_user_watchlist_settings():
            raise RuntimeError("Baza nie zawiera tabeli user_watchlist_settings.")

        selected_ticker = str(ticker or "").strip().upper()
        selected_market = str(market or "").strip().upper()
        selected_name = str(name or "").strip() or selected_ticker
        selected_currency = str(currency or "").strip().upper()

        if not selected_ticker:
            raise ValueError("Ticker nie może być pusty.")
        if not selected_market:
            raise ValueError("Rynek nie może być pusty.")
        if not selected_currency:
            selected_currency = {
                "GPW": "PLN",
                "USA": "USD",
                "XETRA": "EUR",
            }.get(selected_market, "PLN")

        row = self.connection.execute(
            """
            SELECT *
            FROM watchlist
            WHERE UPPER(market)=? AND UPPER(ticker)=?
            LIMIT 1
            """,
            (selected_market, selected_ticker),
        ).fetchone()

        if row is None:
            self.connection.execute(
                """
                INSERT INTO watchlist(
                    ticker, name, market, currency, enabled, group_name
                ) VALUES(?,?,?,?,1,'')
                """,
                (selected_ticker, selected_name, selected_market, selected_currency),
            )
            row = self.connection.execute(
                """
                SELECT *
                FROM watchlist
                WHERE UPPER(market)=? AND UPPER(ticker)=?
                LIMIT 1
                """,
                (selected_market, selected_ticker),
            ).fetchone()

        if row is None:
            raise RuntimeError(
                f"Nie udało się utworzyć pozycji {selected_market}:{selected_ticker}."
            )

        watchlist_id = int(row["id"])
        self.connection.execute(
            """
            INSERT OR IGNORE INTO user_watchlist_settings(
                user_id, watchlist_id, enabled, group_name,
                buy1, buy2, buy3, fair_value, fair_value_source,
                stop_loss, take_profit, target_weight, notes
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                int(user_id),
                watchlist_id,
                1,
                "",
                None, None, None, None, "",
                None, None, None, "",
            ),
        )
        self.connection.execute(
            """
            UPDATE user_watchlist_settings
            SET enabled=1
            WHERE user_id=? AND watchlist_id=?
            """,
            (int(user_id), watchlist_id),
        )
        self.connection.commit()
        event_bus.publish(
            "watchlist.item_added",
            user_id=int(user_id),
            market=selected_market,
            ticker=selected_ticker,
        )
        return self.watchlist_item(
            market=selected_market,
            ticker=selected_ticker,
            user_id=int(user_id),
        )

    def watchlist_item(
        self,
        *,
        market: str,
        ticker: str,
        user_id: int | None = None,
    ) -> dict[str, Any] | None:
        selected_market = str(market).strip().upper()
        selected_ticker = str(ticker).strip().upper()
        for item in self.watchlist_items(enabled_only=False, user_id=user_id):
            if (
                str(item.get("market") or "").strip().upper() == selected_market
                and str(item.get("ticker") or "").strip().upper() == selected_ticker
            ):
                return item
        return None

    def watchlist_update_levels(
        self,
        *,
        market: str,
        ticker: str,
        values: dict[str, Any],
        user_id: int | None = None,
    ) -> dict[str, Any] | None:
        selected_market = str(market).strip().upper()
        selected_ticker = str(ticker).strip().upper()

        if user_id is not None and self._has_user_watchlist_settings():
            row = self.connection.execute(
                """
                SELECT w.id AS watchlist_id, s.*
                FROM watchlist w
                JOIN user_watchlist_settings s
                  ON s.watchlist_id=w.id
                 AND s.user_id=?
                WHERE UPPER(w.market)=? AND UPPER(w.ticker)=?
                LIMIT 1
                """,
                (int(user_id), selected_market, selected_ticker),
            ).fetchone()
            if row is None:
                return None
            watchlist_id = int(row["watchlist_id"])
            allowed = (
                "buy1", "buy2", "buy3", "stop_loss",
                "take_profit", "fair_value", "target_weight", "notes",
            )
            merged = {key: row[key] for key in allowed}
            for key, value in values.items():
                if key in allowed:
                    merged[key] = value

            numeric = ("buy1", "buy2", "buy3", "stop_loss", "take_profit", "fair_value", "target_weight")
            for key in numeric:
                value = merged[key]
                if value is not None and float(value) < 0:
                    raise ValueError(f"{key} nie może być ujemne.")
            levels = [merged["buy1"], merged["buy2"], merged["buy3"]]
            present = [float(value) for value in levels if value is not None]
            if len(present) > 1 and present != sorted(present, reverse=True):
                raise ValueError("Poziomy muszą spełniać Kup 1 >= Kup 2 >= Kup 3.")
            if merged["stop_loss"] is not None and merged["buy3"] is not None:
                if float(merged["stop_loss"]) >= float(merged["buy3"]):
                    raise ValueError("Stop Loss musi być niższy od Kup 3.")

            self.connection.execute(
                """
                UPDATE user_watchlist_settings
                SET buy1=?, buy2=?, buy3=?, stop_loss=?,
                    take_profit=?, fair_value=?, target_weight=?, notes=?
                WHERE user_id=? AND watchlist_id=?
                """,
                (
                    merged["buy1"], merged["buy2"], merged["buy3"],
                    merged["stop_loss"], merged["take_profit"],
                    merged["fair_value"], merged["target_weight"],
                    str(merged["notes"] or "").strip(),
                    int(user_id), watchlist_id,
                ),
            )
            self.connection.commit()
            event_bus.publish(
                "watchlist.updated",
                market=selected_market,
                ticker=selected_ticker,
                user_id=int(user_id),
            )
            return self.watchlist_item(
                market=selected_market,
                ticker=selected_ticker,
                user_id=int(user_id),
            )

        row = self.connection.execute(
            """
            SELECT *
            FROM watchlist
            WHERE UPPER(market)=? AND UPPER(ticker)=?
            LIMIT 1
            """,
            (selected_market, selected_ticker),
        ).fetchone()
        if row is None:
            return None

        allowed = (
            "buy1", "buy2", "buy3", "stop_loss",
            "take_profit", "fair_value", "target_weight", "notes",
        )
        merged = {key: row[key] for key in allowed}
        for key, value in values.items():
            if key in allowed:
                merged[key] = value

        numeric = ("buy1", "buy2", "buy3", "stop_loss", "take_profit", "fair_value", "target_weight")
        for key in numeric:
            value = merged[key]
            if value is not None and float(value) < 0:
                raise ValueError(f"{key} nie może być ujemne.")
        levels = [merged["buy1"], merged["buy2"], merged["buy3"]]
        present = [float(value) for value in levels if value is not None]
        if len(present) > 1 and present != sorted(present, reverse=True):
            raise ValueError("Poziomy muszą spełniać Kup 1 >= Kup 2 >= Kup 3.")
        if merged["stop_loss"] is not None and merged["buy3"] is not None:
            if float(merged["stop_loss"]) >= float(merged["buy3"]):
                raise ValueError("Stop Loss musi być niższy od Kup 3.")

        self.connection.execute(
            """
            UPDATE watchlist
            SET buy1=?, buy2=?, buy3=?, stop_loss=?,
                take_profit=?, fair_value=?, target_weight=?, notes=?
            WHERE UPPER(market)=? AND UPPER(ticker)=?
            """,
            (
                merged["buy1"], merged["buy2"], merged["buy3"],
                merged["stop_loss"], merged["take_profit"],
                merged["fair_value"], merged["target_weight"],
                str(merged["notes"] or "").strip(),
                selected_market, selected_ticker,
            ),
        )
        self.connection.commit()
        event_bus.publish(
            "watchlist.updated",
            market=selected_market,
            ticker=selected_ticker,
        )

        updated = self.connection.execute(
            """
            SELECT
                w.*,
                COALESCE(q.price, 0.0) AS current_price,
                COALESCE(q.quote_time, '') AS quote_time,
                v.fair_value AS valuation_fair_value,
                v.margin_of_safety_pct,
                v.upside_pct,
                v.confidence AS valuation_confidence,
                COALESCE(v.rating, '') AS valuation_rating,
                COALESCE(v.created_at, '') AS valuation_created_at,
                f.dividend_yield,
                COALESCE(d.ex_date, '') AS next_dividend_ex_date,
                COALESCE(d.payment_date, '') AS next_dividend_payment_date
            FROM watchlist w
            LEFT JOIN quotes q ON q.ticker = w.ticker
            LEFT JOIN fundamentals f ON f.ticker = w.ticker
            LEFT JOIN dividend_history_external d
                ON d.id = (
                    SELECT dd.id
                    FROM dividend_history_external dd
                    WHERE dd.ticker = w.ticker
                      AND date(dd.ex_date) >= date('now')
                    ORDER BY date(dd.ex_date) ASC, dd.id DESC
                    LIMIT 1
                )
            LEFT JOIN valuation_snapshots v
                ON v.id = (
                    SELECT vv.id
                    FROM valuation_snapshots vv
                    WHERE vv.ticker = w.ticker
                    ORDER BY vv.created_at DESC, vv.id DESC
                    LIMIT 1
                )
            WHERE UPPER(w.market) = ? AND UPPER(w.ticker) = ?
            LIMIT 1
            """,
            (selected_market, selected_ticker),
        ).fetchone()
        if updated is None:
            return None

        fair_value = updated["valuation_fair_value"]
        if fair_value is None:
            fair_value = updated["fair_value"]

        current_price = float(updated["current_price"] or 0.0)

        margin = updated["margin_of_safety_pct"]
        if (
            margin is None
            and fair_value not in (None, 0, 0.0)
            and current_price > 0
        ):
            margin = (
                (float(fair_value) - current_price)
                / float(fair_value)
            ) * 100.0

        upside = updated["upside_pct"]
        if (
            upside is None
            and current_price > 0
            and fair_value is not None
        ):
            upside = (
                (float(fair_value) - current_price)
                / current_price
            ) * 100.0

        buy1 = updated["buy1"]
        buy2 = updated["buy2"]
        buy3 = updated["buy3"]

        signal = ""
        if current_price > 0:
            if buy3 is not None and current_price <= float(buy3):
                signal = "KUP 3"
            elif buy2 is not None and current_price <= float(buy2):
                signal = "KUP 2"
            elif buy1 is not None and current_price <= float(buy1):
                signal = "KUP 1"

        return {
            "id": int(updated["id"]),
            "ticker": str(updated["ticker"] or ""),
            "name": str(updated["name"] or updated["ticker"] or ""),
            "market": str(updated["market"] or ""),
            "currency": str(updated["currency"] or ""),
            "group_name": str(updated["group_name"] or ""),
            "sector": str(updated["sector"] or ""),
            "index_name": str(updated["index_name"] or ""),
            "current_price": current_price,
            "quote_time": str(updated["quote_time"] or ""),
            "buy1": updated["buy1"],
            "buy2": updated["buy2"],
            "buy3": updated["buy3"],
            "fair_value": fair_value,
            "fair_value_source": str(updated["fair_value_source"] or ""),
            "margin_of_safety_pct": margin,
            "upside_pct": upside,
            "valuation_confidence": updated["valuation_confidence"],
            "valuation_rating": str(updated["valuation_rating"] or ""),
            "valuation_created_at": str(updated["valuation_created_at"] or ""),
            "dividend_yield": updated["dividend_yield"],
            "next_dividend_ex_date": str(updated["next_dividend_ex_date"] or ""),
            "next_dividend_payment_date": str(updated["next_dividend_payment_date"] or ""),
            "stop_loss": updated["stop_loss"],
            "take_profit": updated["take_profit"],
            "target_weight": updated["target_weight"],
            "notes": str(updated["notes"] or ""),
            "enabled": bool(updated["enabled"]),
            "signal": signal,
        }

    def watchlist_filters(
        self,
        *,
        user_id: int | None = None,
    ) -> dict[str, list[str]]:
        if user_id is None or not self._has_user_watchlist_settings():
            return {
                "markets": watchlist_service.get_markets(),
                "groups": watchlist_service.get_groups(),
                "sectors": watchlist_service.get_sectors(),
                "indexes": watchlist_service.get_indexes(),
            }

        items = self.watchlist_items(enabled_only=False, user_id=int(user_id))

        def distinct(key: str, *, upper: bool = False) -> list[str]:
            values = {
                (str(item.get(key) or "").strip().upper() if upper else str(item.get(key) or "").strip())
                for item in items
                if str(item.get(key) or "").strip()
            }
            return sorted(values, key=str.casefold)

        return {
            "markets": distinct("market", upper=True),
            "groups": distinct("group_name"),
            "sectors": distinct("sector"),
            "indexes": distinct("index_name", upper=True),
        }

    def watchlist_opportunities(
        self,
        *,
        limit: int = 10,
        user_id: int | None = None,
    ) -> list[dict[str, Any]]:
        if user_id is None or not self._has_user_watchlist_settings():
            return [
                asdict(item)
                for item in watchlist_service.get_best_opportunities(limit=limit)
            ]

        items = self.watchlist_items(enabled_only=True, user_id=int(user_id))
        valued = [item for item in items if item.get("margin_of_safety_pct") is not None]
        valued.sort(
            key=lambda item: (
                -float(item.get("margin_of_safety_pct") or 0.0),
                -float(item.get("valuation_confidence") or -1),
                str(item.get("ticker") or ""),
            )
        )
        return valued[:max(0, int(limit))]

    def watchlist_import_group(
        self,
        *,
        user_id: int,
        group_name: str,
    ) -> dict[str, Any]:
        selected_group = str(group_name or "").strip()
        if not selected_group:
            raise ValueError("Nazwa grupy nie może być pusta.")
        if not self._has_user_watchlist_settings():
            raise RuntimeError("Baza nie zawiera tabeli user_watchlist_settings.")

        import_result = watchlist_service.import_group(selected_group)

        rows = self.connection.execute(
            '''
            SELECT
                id, enabled, COALESCE(group_name,'') AS group_name,
                buy1, buy2, buy3, fair_value,
                COALESCE(fair_value_source,'') AS fair_value_source,
                stop_loss, take_profit, target_weight,
                COALESCE(notes,'') AS notes
            FROM watchlist
            WHERE LOWER(TRIM(COALESCE(group_name,''))) = LOWER(TRIM(?))
            ORDER BY id
            ''',
            (selected_group,),
        ).fetchall()

        if not rows:
            imported_tickers = []
            for attr in ("tickers", "items", "members"):
                value = getattr(import_result, attr, None)
                if value:
                    for item in value:
                        ticker = getattr(item, "ticker", item)
                        if ticker:
                            imported_tickers.append(str(ticker).strip().upper())
            if imported_tickers:
                placeholders = ",".join("?" for _ in imported_tickers)
                rows = self.connection.execute(
                    f'''
                    SELECT
                        id, enabled, COALESCE(group_name,'') AS group_name,
                        buy1, buy2, buy3, fair_value,
                        COALESCE(fair_value_source,'') AS fair_value_source,
                        stop_loss, take_profit, target_weight,
                        COALESCE(notes,'') AS notes
                    FROM watchlist
                    WHERE UPPER(ticker) IN ({placeholders})
                    ORDER BY id
                    ''',
                    imported_tickers,
                ).fetchall()

        before = self.connection.execute(
            "SELECT COUNT(*) FROM user_watchlist_settings WHERE user_id=?",
            (int(user_id),),
        ).fetchone()[0]

        for row in rows:
            self.connection.execute(
                '''
                INSERT OR IGNORE INTO user_watchlist_settings(
                    user_id, watchlist_id, enabled, group_name,
                    buy1, buy2, buy3, fair_value, fair_value_source,
                    stop_loss, take_profit, target_weight, notes
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
                ''',
                (
                    int(user_id),
                    int(row["id"]),
                    int(bool(row["enabled"])),
                    selected_group,
                    None,
                    None,
                    None,
                    None,
                    "",
                    None,
                    None,
                    None,
                    "",
                ),
            )
        self.connection.commit()

        after = self.connection.execute(
            "SELECT COUNT(*) FROM user_watchlist_settings WHERE user_id=?",
            (int(user_id),),
        ).fetchone()[0]
        added = max(0, int(after) - int(before))
        event_bus.publish(
            "watchlist.group_imported",
            user_id=int(user_id),
            group_name=selected_group,
            added=added,
        )
        return {
            "group_name": selected_group,
            "catalogue_items": len(rows),
            "added": added,
            "total": int(after),
        }

    def transaction_dividends(
        self,
        *,
        user_id: int | None = None,
        limit: int = 500,
    ) -> dict[str, Any]:
        safe_limit = max(1, min(1000, int(limit or 500)))
        conditions = ["c.operation_type IN ('Dividend','Withholding tax')"]
        params: list[Any] = []

        if user_id is not None:
            conditions.append(
                "EXISTS (SELECT 1 FROM cash_operation_owners o "
                "WHERE o.cash_operation_id=c.id AND o.user_id=?)"
            )
            params.append(int(user_id))

        sql = (
            "SELECT c.id,c.operation_time,c.operation_type,c.ticker,"
            "c.instrument,c.amount,c.currency,c.account_number,"
            "c.account_type,c.comment,c.source_file "
            "FROM cash_operations c WHERE "
            + " AND ".join(conditions)
            + " ORDER BY c.operation_time DESC,c.id DESC LIMIT ?"
        )
        params.append(max(safe_limit * 3, safe_limit))
        rows = [
            dict(row)
            for row in self.connection.execute(sql, params).fetchall()
        ]

        def key(row: dict[str, Any]) -> tuple[str, str, str, str]:
            return (
                str(row.get("ticker") or "").strip().upper(),
                str(row.get("account_number") or "").strip(),
                str(row.get("account_type") or "").strip().upper(),
                str(row.get("currency") or "PLN").strip().upper(),
            )

        def epoch(value: Any) -> float | None:
            raw = str(value or "").strip()
            if not raw:
                return None
            try:
                from datetime import datetime as _datetime
                return _datetime.fromisoformat(
                    raw.replace("Z", "+00:00")
                ).timestamp()
            except Exception:
                return None

        taxes_by_key: dict[
            tuple[str, str, str, str],
            list[dict[str, Any]],
        ] = {}
        dividends: list[dict[str, Any]] = []

        for row in rows:
            if str(row.get("operation_type") or "") == "Withholding tax":
                taxes_by_key.setdefault(key(row), []).append(row)
            elif str(row.get("operation_type") or "") == "Dividend":
                dividends.append(row)

        used_tax_ids: set[int] = set()
        items: list[dict[str, Any]] = []
        totals: dict[str, dict[str, float]] = {}

        for dividend in dividends[:safe_limit]:
            gross = float(dividend.get("amount") or 0.0)
            dividend_epoch = epoch(dividend.get("operation_time"))
            candidates = taxes_by_key.get(key(dividend), [])
            best: dict[str, Any] | None = None
            best_distance: float | None = None

            for tax_row in candidates:
                tax_id = int(tax_row.get("id") or 0)
                if tax_id in used_tax_ids:
                    continue
                tax_epoch = epoch(tax_row.get("operation_time"))
                if dividend_epoch is None or tax_epoch is None:
                    distance = 0.0
                else:
                    distance = abs(dividend_epoch - tax_epoch)
                if distance > 300.0:
                    continue
                if best is None or best_distance is None or distance < best_distance:
                    best = tax_row
                    best_distance = distance

            tax = 0.0
            tax_id: int | None = None
            if best is not None:
                tax_id = int(best.get("id") or 0)
                used_tax_ids.add(tax_id)
                tax = float(best.get("amount") or 0.0)

            currency = str(
                dividend.get("currency") or "PLN"
            ).strip().upper()
            net = gross + tax
            bucket = totals.setdefault(
                currency,
                {"gross": 0.0, "tax": 0.0, "net": 0.0},
            )
            bucket["gross"] += gross
            bucket["tax"] += tax
            bucket["net"] += net

            items.append({
                "id": int(dividend.get("id") or 0),
                "tax_operation_id": tax_id,
                "operation_time": str(dividend.get("operation_time") or ""),
                "ticker": str(dividend.get("ticker") or ""),
                "instrument": str(dividend.get("instrument") or ""),
                "account_number": str(dividend.get("account_number") or ""),
                "account_type": str(dividend.get("account_type") or ""),
                "gross": gross,
                "tax": tax,
                "net": net,
                "currency": currency,
                "comment": str(dividend.get("comment") or ""),
                "source_file": str(dividend.get("source_file") or ""),
            })

        grouped: dict[
            tuple[str, str, str, str, str],
            dict[str, Any],
        ] = {}

        for item in items:
            day = str(item.get("operation_time") or "")[:10]
            group_key = (
                day,
                str(item.get("account_number") or ""),
                str(item.get("account_type") or "").upper(),
                str(item.get("ticker") or "").upper(),
                str(item.get("currency") or "PLN").upper(),
            )
            current = grouped.get(group_key)
            if current is None:
                grouped[group_key] = {
                    **item,
                    "operation_time": day,
                    "gross": float(item.get("gross") or 0.0),
                    "tax": float(item.get("tax") or 0.0),
                    "net": float(item.get("net") or 0.0),
                    "payment_count": 1,
                }
                continue

            current["gross"] += float(item.get("gross") or 0.0)
            current["tax"] += float(item.get("tax") or 0.0)
            current["net"] += float(item.get("net") or 0.0)
            current["payment_count"] = int(
                current.get("payment_count") or 1
            ) + 1

        grouped_items = sorted(
            grouped.values(),
            key=lambda row: (
                str(row.get("operation_time") or ""),
                int(row.get("id") or 0),
            ),
            reverse=True,
        )

        grouped_totals: dict[str, dict[str, float]] = {}
        for item in grouped_items:
            currency = str(item.get("currency") or "PLN").upper()
            bucket = grouped_totals.setdefault(
                currency,
                {"gross": 0.0, "tax": 0.0, "net": 0.0},
            )
            bucket["gross"] += float(item.get("gross") or 0.0)
            bucket["tax"] += float(item.get("tax") or 0.0)
            bucket["net"] += float(item.get("net") or 0.0)

        return {
            "total": len(grouped_items),
            "items": grouped_items,
            "totals_by_currency": grouped_totals,
        }

    def transaction_list(
        self,
        *,
        user_id: int | None = None,
        account_number: str | None = None,
        ticker: str | None = None,
        side: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        limit: int = 200,
        offset: int = 0,
    ) -> dict[str, Any]:
        conditions: list[str] = []
        parameters: list[Any] = []

        if user_id is not None:
            conditions.append(
                "EXISTS (SELECT 1 FROM trade_owners o "
                "WHERE o.trade_id = t.id AND o.user_id = ?)"
            )
            parameters.append(int(user_id))

        if account_number:
            conditions.append("UPPER(t.account_number) = UPPER(?)")
            parameters.append(str(account_number).strip())
        if ticker:
            conditions.append("UPPER(t.ticker) = UPPER(?)")
            parameters.append(str(ticker).strip())
        if side:
            conditions.append("UPPER(t.side) = UPPER(?)")
            parameters.append(str(side).strip())
        if date_from:
            conditions.append("t.trade_time >= ?")
            parameters.append(str(date_from).strip())
        if date_to:
            conditions.append("t.trade_time <= ?")
            parameters.append(str(date_to).strip())

        where_sql = (
            " WHERE " + " AND ".join(conditions)
            if conditions
            else ""
        )

        summary_row = self.connection.execute(
            f"""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN UPPER(t.side) = 'BUY' THEN 1 ELSE 0 END) AS buy_count,
                SUM(CASE WHEN UPPER(t.side) = 'SELL' THEN 1 ELSE 0 END) AS sell_count,
                COALESCE(SUM(ABS(t.quantity)), 0) AS quantity_total,
                COALESCE(SUM(ABS(t.amount)), 0) AS turnover_total,
                COALESCE(SUM(ABS(t.fee)), 0) AS fees_total
            FROM trades t
            {where_sql}
            """,
            parameters,
        ).fetchone()

        rows = self.connection.execute(
            f"""
            SELECT
                t.id,
                t.xtb_id,
                t.trade_time,
                UPPER(t.side) AS side,
                t.ticker,
                COALESCE(i.ticker_full, t.ticker) AS ticker_full,
                COALESCE(i.name, t.ticker) AS name,
                COALESCE(i.market, '') AS market,
                COALESCE(i.currency, '') AS currency,
                t.quantity,
                t.price,
                t.amount,
                t.fee,
                t.account_number,
                t.account_type,
                t.source_file,
                t.comment
            FROM trades t
            LEFT JOIN instruments i ON i.ticker = t.ticker
            {where_sql}
            ORDER BY t.trade_time DESC, t.id DESC
            LIMIT ? OFFSET ?
            """,
            [*parameters, int(limit), int(offset)],
        ).fetchall()

        return {
            "total": int(summary_row["total"] or 0),
            "limit": int(limit),
            "offset": int(offset),
            "summary": {
                "buy_count": int(summary_row["buy_count"] or 0),
                "sell_count": int(summary_row["sell_count"] or 0),
                "quantity_total": float(summary_row["quantity_total"] or 0.0),
                "turnover_total": float(summary_row["turnover_total"] or 0.0),
                "fees_total": float(summary_row["fees_total"] or 0.0),
            },
            "items": [
                {
                    "id": int(row["id"]),
                    "xtb_id": str(row["xtb_id"]),
                    "trade_time": str(row["trade_time"]),
                    "side": str(row["side"]),
                    "ticker": str(row["ticker"]),
                    "ticker_full": str(row["ticker_full"]),
                    "name": str(row["name"]),
                    "market": str(row["market"]),
                    "currency": str(row["currency"]),
                    "quantity": float(row["quantity"]),
                    "price": float(row["price"]),
                    "amount": float(row["amount"]),
                    "fee": float(row["fee"]),
                    "account_number": str(row["account_number"]),
                    "account_type": str(row["account_type"]),
                    "source_file": str(row["source_file"]),
                    "comment": str(row["comment"]),
                }
                for row in rows
            ],
        }

    def dashboard_snapshot(
        self,
        *,
        force_refresh: bool = False,
        user_id: int | None = None,
    ) -> dict[str, Any]:
        data = dashboard_intelligence.build(
            force_refresh=force_refresh,
        )
        snapshot = {
            "is_complete": data.is_complete,
            "errors": list(data.errors),
            "summary": _json_value(data.summary),
            "positions": _json_value(data.positions),
            "ranking": _json_value(data.ranking),
            "purchase_plan": _json_value(data.purchase_plan),
            "recommendation": _json_value(data.recommendation),
            "action_recommendation": _json_value(
                data.action_recommendation
            ),
            "decision_items": _json_value(data.decision_items),
            "portfolio_health": _json_value(data.portfolio_health),
            "ai_advisor": _json_value(data.ai_advisor),
            "market_context": _json_value(data.market_context),
            "decisions": _json_value(data.decisions),
            "events": _json_value(data.events),
            "status": _json_value(data.status),
        }
        if user_id is None:
            return snapshot

        scoped = scope_dashboard_snapshot(
            snapshot,
            portfolio=self.portfolio_summary(user_id=user_id),
            financial_health=self.portfolio_financial_health(user_id=user_id),
            cash_reserve_pct=(user_cash_reserve_pct(self.connection, user_id) if user_id is not None else cash_reserve_pct(self.connection)),
        )

        # The legacy global watchlist/calendar belongs to the administrator.
        # Ordinary users keep event filtering and must not inherit admin events.
        try:
            admin_row = self.connection.execute(
                "SELECT role FROM auth_users WHERE id=?",
                (int(user_id),),
            ).fetchone()
            role = str(
                admin_row["role"] if isinstance(admin_row, sqlite3.Row) else admin_row[0]
            ).upper() if admin_row else ""
        except (sqlite3.Error, TypeError, KeyError, IndexError):
            role = ""

        if role == "ADMIN":
            scoped["events"] = snapshot.get("events") or []

        scoped = _rc1180f_enrich_decision_items_with_composite_guard(self, scoped)
        return scoped

    def active_alerts(self, *, user_id: int | None = None) -> list[dict[str, Any]]:
        return [
            dict(row)
            for row in list_alerts(
                self.connection,
                status="AKTYWNE",
                category="WSZYSTKIE",
                priority_max=5,
                user_id=user_id,
            )
        ]

    def risk_summary(self) -> dict[str, Any]:
        return analyze_risk(self.connection)

    def profile_summary(self) -> dict[str, Any]:
        return profile_statistics()

    def _assert_order_owner(
        self,
        order_id: int,
        user_id: int | None,
    ) -> None:
        if user_id is None:
            return
        row = self.connection.execute(
            "SELECT 1 FROM pending_order_owners "
            "WHERE pending_order_id=? AND user_id=?",
            (int(order_id), int(user_id)),
        ).fetchone()
        if not row:
            raise PendingOrderNotFoundError(
                f"Nie znaleziono zlecenia {int(order_id)}."
            )

    def order_list(
        self,
        *,
        user_id: int | None = None,
        **filters: Any,
    ) -> dict[str, Any]:
        return self.orders.list_orders(user_id=user_id, **filters)

    def order_get(
        self,
        order_id: int,
        *,
        user_id: int | None = None,
    ) -> dict[str, Any]:
        self._assert_order_owner(order_id, user_id)
        return self.orders.get_order(order_id).to_dict()

    def order_create(
        self,
        *,
        user_id: int | None = None,
        **values: Any,
    ) -> dict[str, Any]:
        order = self.orders.create_order(**values)
        if user_id is not None:
            self.connection.execute(
                "INSERT OR IGNORE INTO pending_order_owners"
                "(pending_order_id,user_id) VALUES(?,?)",
                (int(order.id), int(user_id)),
            )
            self.connection.commit()
        return order.to_dict()

    def order_update(
        self,
        order_id: int,
        *,
        user_id: int | None = None,
        **values: Any,
    ) -> dict[str, Any]:
        self._assert_order_owner(order_id, user_id)
        return self.orders.update_order(order_id, **values).to_dict()

    def order_execute(
        self,
        order_id: int,
        *,
        user_id: int | None = None,
    ) -> dict[str, Any]:
        self._assert_order_owner(order_id, user_id)
        return self.orders.execute_order(order_id).to_dict()

    def order_cancel(
        self,
        order_id: int,
        *,
        user_id: int | None = None,
    ) -> dict[str, Any]:
        self._assert_order_owner(order_id, user_id)
        return self.orders.cancel_order(order_id).to_dict()

    def order_delete(
        self,
        order_id: int,
        *,
        user_id: int | None = None,
    ) -> dict[str, Any]:
        self._assert_order_owner(order_id, user_id)
        result = self.orders.delete_order(order_id)
        if user_id is not None:
            self.connection.execute(
                "DELETE FROM pending_order_owners WHERE pending_order_id=?",
                (int(order_id),),
            )
            self.connection.commit()
        return result.to_dict() if hasattr(result, "to_dict") else result


    def auth_users_list(self) -> list[dict[str, Any]]:
        rows = self.connection.execute(
            """
            SELECT id,username,display_name,role,enabled,
                   must_change_password,created_at,updated_at,last_login_at
            FROM auth_users
            ORDER BY id
            """
        ).fetchall()
        return [dict(row) for row in rows]

    def auth_user_get(self, user_id: int) -> dict[str, Any]:
        return self.identity.get_user(user_id).to_dict()

    def auth_user_create(self, **values: Any) -> dict[str, Any]:
        return self.identity.create_user(**values).to_dict()

    def auth_user_update(self, user_id: int, **values: Any) -> dict[str, Any]:
        return self.identity.update_user(user_id, **values).to_dict()

    def auth_user_set_enabled(self, user_id: int, enabled: bool) -> dict[str, Any]:
        return self.identity.set_enabled(user_id, enabled).to_dict()

    def auth_user_reset_password(self, user_id: int, *, new_password: str) -> dict[str, Any]:
        return self.identity.reset_password(user_id, new_password=new_password).to_dict()

    def auth_user_delete(self, user_id: int) -> dict[str, Any]:
        return self.identity.delete_user(user_id).to_dict()

    def auth_change_own_password(self, user_id: int, *, current_password: str,
                                 new_password: str) -> dict[str, Any]:
        return self.identity.change_own_password(
            user_id, current_password=current_password, new_password=new_password
        ).to_dict()

    def auth_login(self, *, username: str, password: str, duration_hours: int,
                   client_name: str = "", remote_address: str = "", user_agent: str = "") -> dict[str, Any]:
        user = self.identity.authenticate(username=username, password=password)
        created = self.identity.create_session(
            user.id,
            duration_hours=duration_hours,
            client_name=client_name,
            remote_address=remote_address,
            user_agent=user_agent,
        )
        return {"token": created.token, "session": created.session.to_dict(), "user": created.user.to_dict()}

    def auth_resolve(self, token: str) -> dict[str, Any]:
        session, user = self.identity.resolve_session(token)
        return {"session": session.to_dict(), "user": user.to_dict()}

    @staticmethod
    def _auth_api_token_hash(token: str) -> str:
        return hashlib.sha256(str(token).encode("utf-8")).hexdigest()

    def auth_api_token_create(self, user_id: int, *, name: str = "Home Assistant") -> dict[str, Any]:
        user = self.identity.get_user(int(user_id))
        if not bool(user.enabled):
            raise ValueError("Konto użytkownika jest wyłączone.")
        clean_name = str(name or "").strip() or "API token"
        raw_token = "inv_" + secrets.token_urlsafe(32)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        cur = self.connection.execute(
            """INSERT INTO auth_api_tokens(user_id,name,token_hash,created_at,last_used_at,expires_at,revoked_at) VALUES(?,?,?,?,?,'','')""",
            (int(user_id), clean_name, self._auth_api_token_hash(raw_token), now, ""),
        )
        self.connection.commit()
        return {"token": raw_token, "item": self.auth_api_token_get(user_id, cur.lastrowid)}

    def auth_api_token_get(self, user_id: int, token_id: int) -> dict[str, Any]:
        row = self.connection.execute(
            """SELECT id,user_id,name,created_at,last_used_at,expires_at,revoked_at FROM auth_api_tokens WHERE id=? AND user_id=?""",
            (int(token_id), int(user_id)),
        ).fetchone()
        if row is None:
            raise ValueError("Nie znaleziono tokenu API.")
        item=dict(row); item["revoked"]=bool(item.get("revoked_at")); return item

    def auth_api_tokens(self, user_id: int) -> list[dict[str, Any]]:
        rows=self.connection.execute(
            """SELECT id,user_id,name,created_at,last_used_at,expires_at,revoked_at FROM auth_api_tokens WHERE user_id=? ORDER BY id DESC""",
            (int(user_id),),
        ).fetchall()
        items=[]
        for row in rows:
            item=dict(row); item["revoked"]=bool(item.get("revoked_at")); items.append(item)
        return items

    def auth_api_token_revoke(self, user_id: int, token_id: int) -> dict[str, Any]:
        self.auth_api_token_get(user_id, token_id)
        now=datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.connection.execute(
            "UPDATE auth_api_tokens SET revoked_at=CASE WHEN revoked_at='' THEN ? ELSE revoked_at END WHERE id=? AND user_id=?",
            (now,int(token_id),int(user_id)),
        )
        self.connection.commit(); return self.auth_api_token_get(user_id,token_id)

    def auth_resolve_api_token(self, token: str) -> dict[str, Any]:
        from app.core.services.identity import InvalidCredentialsError
        row=self.connection.execute(
            """SELECT t.id AS token_id,t.user_id,t.name,t.revoked_at,u.enabled AS user_enabled FROM auth_api_tokens t JOIN auth_users u ON u.id=t.user_id WHERE t.token_hash=?""",
            (self._auth_api_token_hash(token),),
        ).fetchone()
        if row is None or row["revoked_at"] or not bool(row["user_enabled"]):
            raise InvalidCredentialsError("Token API jest nieprawidłowy lub został unieważniony.")
        now=datetime.now(timezone.utc).isoformat(timespec="seconds")
        try:
            self.connection.execute(
                "UPDATE auth_api_tokens SET last_used_at=? WHERE id=?",
                (now,int(row["token_id"])),
            )
            self.connection.commit()
        except Exception as exc:
            if exc.__class__.__name__ != "OperationalError" or "database is locked" not in str(exc).lower():
                raise
            try:
                self.connection.rollback()
            except Exception:
                pass
        return {"session":{"id":0,"api_token":True,"token_id":int(row["token_id"]),"client_name":str(row["name"] or "API token")},"user":self.identity.get_user(int(row["user_id"])).to_dict()}


    def auth_logout(self, token: str) -> dict[str, Any]:
        return self.identity.revoke_token(token).to_dict()

    def auth_sessions(
        self,
        user_id: int,
    ) -> list[dict[str, Any]]:
        return [
            session.to_dict()
            for session in self.identity.list_sessions(user_id)
        ]

    def auth_revoke_session(
        self,
        user_id: int,
        session_id: int,
    ) -> dict[str, Any]:
        return self.identity.revoke_session(
            user_id,
            session_id,
        ).to_dict()

    def auth_logout_all(
        self,
        user_id: int,
        *,
        except_session_id: int | None = None,
    ) -> int:
        return self.identity.revoke_user_sessions(
            user_id,
            except_session_id=except_session_id,
        )

    def auth_rotate(self, token: str) -> dict[str, Any]:
        created = self.identity.rotate_session(token)
        return {
            "token": created.token,
            "session": created.session.to_dict(),
            "user": created.user.to_dict(),
        }


    def close(self) -> None:
        if self._owns_connection:
            self.connection.close()

    def composite_rating_ranking(
        self,
        *,
        market: str | None = None,
        limit: int = 100,
        min_coverage_pct: float = 0.0,
    ):
        targets = load_composite_rating_targets(self.connection, market=market)
        return rank_composite_rating_universe(
            self.connection,
            targets,
            limit=limit,
            min_coverage_pct=min_coverage_pct,
        )

    def composite_rating_priorities(self, *, market: str | None = None, limit: int = 100, min_coverage_pct: float = 0.0):
        targets = load_composite_rating_targets(self.connection, market=market)
        return prioritize_composite_rating_universe(self.connection, targets, limit=limit, min_coverage_pct=min_coverage_pct)

    def composite_rating_action_queue(
        self,
        *,
        market: str = "",
        limit: int = 15,
        min_coverage_pct: float = 75.0,
        include_avoid: bool = False,
    ) -> dict[str, Any]:
        priority_payload = self.composite_rating_priorities(
            market=market or None,
            limit=max(limit * 4, 50),
            min_coverage_pct=min_coverage_pct,
        )
        return build_composite_action_queue(
            priority_payload,
            limit=limit,
            include_avoid=include_avoid,
        )

    def composite_rating_decision_details(self, *, market: str, ticker: str, user_id: int | None = None) -> dict[str, Any]:
        composite = self.market_intelligence_composite_rating(market=market, ticker=ticker)
        priority_payload = self.composite_rating_priorities(
            market=market,
            limit=500,
            min_coverage_pct=0.0,
        )
        priority = next(
            (
                item for item in priority_payload.get("items", [])
                if str(item.get("market") or "").upper() == str(market).upper()
                and str(item.get("ticker") or "").upper() == str(ticker).upper()
            ),
            {},
        )
        queue_map = {
            "TOP_PICK": "ANALYZE_NOW",
            "WATCH": "REVIEW",
            "WAIT": "MONITOR",
            "AVOID": "SKIP",
        }
        priority_action = str(priority.get("priority_action") or "AVOID")
        market_context, portfolio_context = _rc181d_evidence_context(self, market, ticker)
        details = build_composite_decision_details(
            composite,
            priority_action=priority_action,
            priority_reason=str(priority.get("priority_reason") or ""),
            queue_action=queue_map.get(priority_action, "SKIP"),
            market_context=market_context,
            portfolio_context=portfolio_context,
        )
        snapshot = {
            key: details.get(key)
            for key in (
                "decision_snapshot_version", "decision_snapshot_fingerprint",
                "priority_action", "decision_confidence_score", "evidence_quality",
                "decision_confidence_valuation_alignment", "final_decision_quality_status",
                "decision_monitoring_status", "decision_monitoring_urgency",
                "decision_ready", "hard_financial_risk",
            )
        }
        # Snapshot builder uses shorter persistence keys for selected fields.
        snapshot["valuation_alignment"] = snapshot.pop("decision_confidence_valuation_alignment", "NEUTRAL")
        snapshot["final_quality_status"] = snapshot.pop("final_decision_quality_status", "CAUTION")
        snapshot["monitoring_status"] = snapshot.pop("decision_monitoring_status", "MONITOR")
        snapshot["monitoring_urgency"] = snapshot.pop("decision_monitoring_urgency", "NORMAL")
        history = persist_and_compare_decision_snapshot(
            self.connection, market=market, ticker=ticker, snapshot=snapshot
        )
        if user_id is not None:
            fp=str(snapshot.get("decision_snapshot_fingerprint") or "").strip()
            row=self.connection.execute("SELECT id FROM decision_snapshot_history WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?) AND fingerprint=? ORDER BY id DESC LIMIT 1",(market,ticker,fp)).fetchone()
            if row is not None:
                self.connection.execute("INSERT OR IGNORE INTO decision_snapshot_history_owners(snapshot_id,user_id) VALUES(?,?)",(int(row["id"]),int(user_id)))
                self.connection.commit()
        details.update(history)
        return details

    def composite_rating_decision_history(self, *, market: str, ticker: str, limit: int = 20, user_id: int | None = None) -> dict[str, Any]:
        return build_decision_history_timeline(self.connection, market=market, ticker=ticker, limit=limit, user_id=user_id)

    def composite_rating_decision_recheck_record(self, *, market: str, ticker: str, payload: dict[str, Any], user_id: int | None = None) -> dict[str, Any]:
        result=record_decision_recheck(
            self.connection, market=market, ticker=ticker,
            action_code=str(payload.get("action_code") or "REFRESH"),
            action_label=str(payload.get("action_label") or "Odśwież dane"),
            before=payload.get("before") or {}, after=payload.get("after") or {},
            changed=bool(payload.get("changed", False)), changes=list(payload.get("changes") or []),
        )
        if user_id is not None and result.get("id") is not None:
            self.connection.execute("INSERT OR IGNORE INTO decision_recheck_history_owners(recheck_id,user_id) VALUES(?,?)",(int(result["id"]),int(user_id)))
            self.connection.commit()
        return result

    def market_intelligence_composite_rating_ranking(
        self,
        *,
        market: str = "",
        limit: int = 100,
        min_coverage_pct: float = 0.0,
    ):
        return self.composite_rating_ranking(
            market=market or None,
            limit=limit,
            min_coverage_pct=min_coverage_pct,
        )

    def financial_statements_import_coverage(
        self,
        *,
        market: str = "",
        limit: int = 25,
        min_annual_reports: int = 2,
        skip_recent_hours: int = 24,
        provider: Any | None = None,
    ) -> dict[str, Any]:
        provider = provider or get_default_financial_statement_provider()
        return import_financial_statements_coverage(
            self.connection,
            provider=provider,
            market=market,
            limit=limit,
            min_annual_reports=min_annual_reports,
            skip_recent_hours=skip_recent_hours,
        )
