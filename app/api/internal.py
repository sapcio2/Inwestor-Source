from __future__ import annotations

from dataclasses import asdict
from typing import Any
import sqlite3

from app.database.db import connect, init_schema
from app.portfolio.positions import valued_positions
from app.services.alerts import list_alerts
from app.services.profile_manager import profile_statistics
from app.services.risk import analyze as analyze_risk
from app.plugins.registry import plugin_registry
from app.core.services.watchlist_service import (
    watchlist_service,
)


class InwestorAPI:
    """Stable service facade for GUI, tests and future web/mobile clients."""

    def __init__(
        self,
        connection: sqlite3.Connection | None = None,
    ) -> None:
        self.connection = connection or connect()
        init_schema(self.connection)
        self._owns_connection = (
            connection is None
        )

    def health(self) -> dict[str, Any]:
        self.connection.execute(
            "SELECT 1"
        ).fetchone()
        row = self.connection.execute(
            "SELECT COALESCE(MAX(version),0) AS version "
            "FROM schema_migrations"
        ).fetchone()
        return {
            "database": "OK",
            "schema_version": int(
                row["version"]
                if row
                else 0
            ),
            "plugins": len(
                plugin_registry.list_plugins()
            ),
        }

    def portfolio_summary(
        self,
    ) -> dict[str, Any]:
        positions = valued_positions(
            self.connection
        )
        value = sum(
            float(row["value_pln"])
            for row in positions
        )
        gain = sum(
            float(row["unrealized_pln"])
            for row in positions
        )
        return {
            "position_count": len(positions),
            "value_pln": value,
            "gain_pln": gain,
            "positions": [
                dict(row)
                for row in positions
            ],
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
        normalized_market = str(
            market
        ).strip().upper()
        normalized_ticker = str(
            ticker
        ).strip().upper()

        for item in watchlist_service.get_items(
            enabled_only=False,
        ):
            if (
                item.market.strip().upper()
                == normalized_market
                and item.ticker.strip().upper()
                == normalized_ticker
            ):
                return asdict(item)

        return None

    def watchlist_filters(
        self,
    ) -> dict[str, list[str]]:
        return {
            "markets": (
                watchlist_service.get_markets()
            ),
            "groups": (
                watchlist_service.get_groups()
            ),
            "sectors": (
                watchlist_service.get_sectors()
            ),
            "indexes": (
                watchlist_service.get_indexes()
            ),
        }

    def watchlist_opportunities(
        self,
        *,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        return [
            asdict(item)
            for item
            in watchlist_service.get_best_opportunities(
                limit=limit,
            )
        ]

    def active_alerts(
        self,
    ) -> list[dict[str, Any]]:
        return [
            dict(row)
            for row in list_alerts(
                self.connection,
                status="AKTYWNE",
                category="WSZYSTKIE",
                priority_max=5,
            )
        ]

    def risk_summary(
        self,
    ) -> dict[str, Any]:
        return analyze_risk(
            self.connection
        )

    def profile_summary(
        self,
    ) -> dict[str, Any]:
        return profile_statistics()

    def close(self) -> None:
        if self._owns_connection:
            self.connection.close()
