"""
Real Market Data Adapter
========================

Adapter translating benchmark history from app.market.quotes
into inputs accepted by MarketContextEngine.
"""

from __future__ import annotations

from typing import Any, Callable

from app.market.quotes import benchmark_snapshot, wig20_breadth_snapshot


class MarketContextDataAdapter:
    """Loads real benchmark statistics with a safe foundation fallback."""

    def __init__(
        self,
        *,
        snapshot_loader: Callable[..., Any] = benchmark_snapshot,
        breadth_loader: Callable[..., Any] = wig20_breadth_snapshot,
        benchmark: str = "WIG20",
        symbol: str = "WIG20.WA",
        stooq_symbol: str = "wig20",
        proxy_symbol: str = "ETFBW20TR.WA",
    ) -> None:
        self.snapshot_loader = snapshot_loader
        self.breadth_loader = breadth_loader
        self.benchmark = str(benchmark or "WIG20").strip().upper()
        self.symbol = str(symbol or "WIG20.WA").strip()
        self.stooq_symbol = str(
            stooq_symbol or "wig20"
        ).strip().lower()
        self.proxy_symbol = str(
            proxy_symbol or "ETFBW20TR.WA"
        ).strip().upper()

    def load(self) -> dict[str, Any]:
        try:
            snapshot = self.snapshot_loader(
                self.symbol,
                benchmark=self.benchmark,
                stooq_symbol=self.stooq_symbol,
                proxy_symbol=self.proxy_symbol,
            )
        except Exception:
            return self._foundation()

        if not snapshot:
            return self._foundation()

        try:
            breadth = self.breadth_loader()
        except Exception:
            breadth = None

        breadth = breadth or {}

        return {
            "benchmark": str(
                snapshot.get("benchmark") or self.benchmark
            ).strip().upper(),
            "change_1d_pct": snapshot.get("change_1d_pct"),
            "change_20d_pct": snapshot.get("change_20d_pct"),
            "volatility_pct": snapshot.get("volatility_pct"),
            "source": str(
                snapshot.get("source") or "YAHOO_FINANCE"
            ).strip().upper(),
            "advances": breadth.get("advances"),
            "declines": breadth.get("declines"),
            "unchanged": breadth.get("unchanged"),
            "above_ma_pct": breadth.get("above_ma_pct"),
            "breadth_source": str(
                breadth.get("breadth_source") or "FOUNDATION"
            ).strip().upper(),
        }

    def _foundation(self) -> dict[str, Any]:
        return {
            "benchmark": self.benchmark,
            "change_1d_pct": None,
            "change_20d_pct": None,
            "volatility_pct": None,
            "source": "FOUNDATION",
            "advances": None,
            "declines": None,
            "unchanged": None,
            "above_ma_pct": None,
            "breadth_source": "FOUNDATION",
        }


market_context_data_adapter = MarketContextDataAdapter()
