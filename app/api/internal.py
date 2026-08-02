from __future__ import annotations

from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any
import sqlite3

from app.core.services.pending_order_service import PendingOrderService
from app.core.services.watchlist_service import watchlist_service
from app.database.db import connect, init_schema
from app.intelligence.dashboard_intelligence import dashboard_intelligence
from app.plugins.registry import plugin_registry
from app.portfolio.positions import valued_positions
from app.services.alerts import list_alerts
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


class InwestorAPI:
    def __init__(
        self,
        connection: sqlite3.Connection | None = None,
    ) -> None:
        self.connection = connection or connect()
        init_schema(self.connection)
        self._owns_connection = connection is None
        self.orders = PendingOrderService(self.connection)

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

    def portfolio_summary(self) -> dict[str, Any]:
        positions = valued_positions(self.connection)
        return {
            "position_count": len(positions),
            "value_pln": sum(
                float(row["value_pln"])
                for row in positions
            ),
            "gain_pln": sum(
                float(row["unrealized_pln"])
                for row in positions
            ),
            "positions": [dict(row) for row in positions],
        }

    def watchlist_items(
        self,
        *,
        enabled_only: bool = True,
    ) -> list[dict[str, Any]]:
        return [
            asdict(item)
            for item in watchlist_service.get_items(
                enabled_only=enabled_only,
            )
        ]

    def watchlist_item(
        self,
        *,
        market: str,
        ticker: str,
    ) -> dict[str, Any] | None:
        selected_market = str(market).strip().upper()
        selected_ticker = str(ticker).strip().upper()

        for item in watchlist_service.get_items(
            enabled_only=False,
        ):
            if (
                item.market.strip().upper() == selected_market
                and item.ticker.strip().upper() == selected_ticker
            ):
                return asdict(item)
        return None

    def watchlist_filters(self) -> dict[str, list[str]]:
        return {
            "markets": watchlist_service.get_markets(),
            "groups": watchlist_service.get_groups(),
            "sectors": watchlist_service.get_sectors(),
            "indexes": watchlist_service.get_indexes(),
        }

    def watchlist_opportunities(
        self,
        *,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        return [
            asdict(item)
            for item in watchlist_service.get_best_opportunities(
                limit=limit,
            )
        ]

    def dashboard_snapshot(
        self,
        *,
        force_refresh: bool = False,
    ) -> dict[str, Any]:
        data = dashboard_intelligence.build(
            force_refresh=force_refresh,
        )
        return {
            "is_complete": data.is_complete,
            "errors": list(data.errors),
            "summary": _json_value(data.summary),
            "positions": _json_value(data.positions),
            "ranking": _json_value(data.ranking),
            "purchase_plan": _json_value(data.purchase_plan),
            "recommendation": _json_value(data.recommendation),
            "decisions": _json_value(data.decisions),
            "events": _json_value(data.events),
            "status": _json_value(data.status),
        }

    def active_alerts(self) -> list[dict[str, Any]]:
        return [
            dict(row)
            for row in list_alerts(
                self.connection,
                status="AKTYWNE",
                category="WSZYSTKIE",
                priority_max=5,
            )
        ]

    def risk_summary(self) -> dict[str, Any]:
        return analyze_risk(self.connection)

    def profile_summary(self) -> dict[str, Any]:
        return profile_statistics()

    def order_list(self, **filters: Any) -> dict[str, Any]:
        return self.orders.list_orders(**filters)

    def order_get(self, order_id: int) -> dict[str, Any]:
        return self.orders.get_order(order_id).to_dict()

    def order_create(self, **values: Any) -> dict[str, Any]:
        return self.orders.create_order(**values).to_dict()

    def order_update(
        self,
        order_id: int,
        **values: Any,
    ) -> dict[str, Any]:
        return self.orders.update_order(
            order_id,
            **values,
        ).to_dict()

    def order_execute(self, order_id: int) -> dict[str, Any]:
        return self.orders.execute_order(order_id).to_dict()

    def order_cancel(self, order_id: int) -> dict[str, Any]:
        return self.orders.cancel_order(order_id).to_dict()

    def order_delete(self, order_id: int) -> dict[str, Any]:
        return self.orders.delete_order(order_id).to_dict()

    def close(self) -> None:
        if self._owns_connection:
            self.connection.close()
